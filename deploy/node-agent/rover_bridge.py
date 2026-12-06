#!/usr/bin/env python3
"""rover_bridge — ROS <-> MQTT мост для пульта управления.

ROS -> MQTT (телеметрия для консоли/сайта):
  /map        -> rover/<node>/telemetry/map   {occupied:[idx], info:{...}}
  /odom       -> rover/<node>/telemetry/odom  {x,y,z,yaw}
  /rosout     -> rover/<node>/telemetry/log   {line, name}
  result Nav2 -> rover/<node>/telemetry/nav   {state, goal, ...}

MQTT -> ROS (управление):
  rover/<node>/cmd/teleop -> /cmd_vel (Twist)
  rover/<node>/nav/goal   {x, y, yaw?} -> Nav2 /navigate_to_pose (цель, м)
  rover/<node>/nav/cancel -> отмена текущей цели Nav2

См. docs/protocol.md
"""
import json
import math
import os

import paho.mqtt.client as mqtt
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import Log
from rclpy.action import ActionClient
from rclpy.node import Node
from nav2_msgs.action import NavigateToPose

MQTT_HOST = os.environ.get("ROVER_MQTT_HOST", "10.77.0.1")
MQTT_PORT = int(os.environ.get("ROVER_MQTT_PORT", 1883))
NODE = os.environ.get("ROVER_NODE", "tinker")
USER = os.environ.get("ROVER_MQTT_USER", NODE)
PASS = os.environ.get("ROVER_MQTT_PASS", "")


class RoverBridge(Node):
    def __init__(self):
        super().__init__("rover_bridge")
        self.map_sub = self.create_subscription(OccupancyGrid, "/map", self.map_cb, 10)
        self.odom_sub = self.create_subscription(Odometry, "/odom", self.odom_cb, 10)
        self.log_sub = self.create_subscription(Log, "/rosout", self.log_cb, 10)
        self.cmd_sub = self.create_subscription(Twist, "/cmd_vel", self.cmd_cb, 10)

        # Nav2: цели из пульта (MQTT -> ROS). Заявки буферизуются и
        # исполняются в ROS-потоке таймером — MQTT-колбэки живут в
        # другом потоке, action client трогать оттуда нельзя.
        self.nav_client = ActionClient(self, NavigateToPose, "/navigate_to_pose")
        self.pending_goal = None      # {x, y, yaw}
        self.pending_cancel = False
        self.goal_handles = []        # активные goal_handle (для cancel)
        self.create_timer(0.2, self.nav_tick)

        self.mqttc = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
        self.mqttc.username_pw_set(USER, PASS)

        def on_connect(client, userdata, flags, rc):
            self.get_logger().info(f"mqtt connected, rc={rc}")
            client.subscribe([
                (f"rover/{NODE}/cmd/teleop", 0),
                (f"rover/{NODE}/nav/goal", 0),
                (f"rover/{NODE}/nav/cancel", 0),
            ])

        def on_message(client, userdata, msg):
            try:
                payload = json.loads(msg.payload) if msg.payload else {}
            except ValueError:
                return
            if msg.topic == f"rover/{NODE}/cmd/teleop":
                t = Twist()
                t.linear.x = float(payload.get("vx") or 0.0)
                t.angular.z = float(payload.get("wz") or 0.0)
                self.get_logger().info(f"[bridge] cmd_vel vx={t.linear.x} wz={t.angular.z}")
                self.cmd_sub.publish(t)
            elif msg.topic == f"rover/{NODE}/nav/goal":
                try:
                    x = float(payload.get("x"))
                    y = float(payload.get("y"))
                except (TypeError, ValueError):
                    self.get_logger().warn(f"[bridge] nav/goal: bad payload {payload}")
                    return
                yaw = float(payload.get("yaw") or 0.0)
                self.get_logger().info(f"[bridge] nav/goal x={x:.2f} y={y:.2f} yaw={yaw:.2f}")
                self.pending_goal = {"x": x, "y": y, "yaw": yaw}
                self.nav_publish({"state": "sent", "goal": {"x": x, "y": y, "yaw": yaw}})
            elif msg.topic == f"rover/{NODE}/nav/cancel":
                self.get_logger().info("[bridge] nav/cancel")
                self.pending_cancel = True

        self.mqttc.on_connect = on_connect
        self.mqttc.on_message = on_message
        self.mqttc.connect(MQTT_HOST, MQTT_PORT)
        self.mqttc.loop_start()

    # --- MQTT -> ROS: Nav2 цели (исполняется в ROS-потоке) ---
    def nav_publish(self, payload):
        try:
            self.mqttc.publish(f"rover/{NODE}/telemetry/nav", json.dumps(payload))
        except Exception as e:
            self.get_logger().warn(f"[bridge] nav publish err: {e}")

    def nav_tick(self):
        if self.pending_cancel:
            self.pending_cancel = False
            for gh in list(self.goal_handles):
                try:
                    gh.cancel_goal_async()
                except Exception:
                    pass
            if not self.goal_handles:
                self.nav_publish({"state": "no_active_goal"})
            self.goal_handles = []

        if self.pending_goal is None:
            return
        goal = self.pending_goal
        self.pending_goal = None
        if not self.nav_client.wait_for_server(timeout_sec=0.5):
            self.get_logger().warn("[bridge] nav2 action server недоступен")
            self.nav_publish({"state": "unavailable",
                              "goal": goal, "detail": "nav2 не отвечает"})
            return
        g = NavigateToPose.Goal()
        g.pose.header.frame_id = "map"
        g.pose.header.stamp = self.get_clock().now().to_msg()
        g.pose.pose.position.x = float(goal["x"])
        g.pose.pose.position.y = float(goal["y"])
        g.pose.pose.orientation.z = math.sin(goal["yaw"] / 2.0)
        g.pose.pose.orientation.w = math.cos(goal["yaw"] / 2.0)
        future = self.nav_client.send_goal_async(g)
        future.add_done_callback(self._goal_response)

    def _goal_response(self, future):
        try:
            gh = future.result()
        except Exception as e:
            self.nav_publish({"state": "failed", "detail": str(e)})
            return
        if not gh.accepted:
            self.nav_publish({"state": "rejected"})
            return
        self.goal_handles.append(gh)
        self.nav_publish({"state": "accepted"})
        res = gh.get_result_async()
        res.add_done_callback(self._goal_result)

    def _goal_result(self, future):
        try:
            result = future.result().result
            state = "succeeded" if result.status == 4 else \
                    "canceled" if result.status == 5 else \
                    "aborted" if result.status == 6 else f"status_{result.status}"
        except Exception as e:
            state, result = "failed", None
            self.get_logger().warn(f"[bridge] nav result err: {e}")
        self.nav_publish({"state": state})

    # --- ROS -> MQTT ---
    def map_cb(self, msg):
        try:
            # передаём только занятые ячейки: полный grid (сотни КБ JSON) не нужен пульту
            occupied = [i for i, v in enumerate(msg.data) if v >= 50]
            payload = {
                "occupied": occupied,
                "info": {
                    "width": int(msg.info.width),
                    "height": int(msg.info.height),
                    "resolution": float(msg.info.resolution),
                    "origin": {
                        "x": float(msg.info.origin.position.x),
                        "y": float(msg.info.origin.position.y),
                        "z": float(msg.info.origin.position.z),
                    },
                },
            }
            self.mqttc.publish(f"rover/{NODE}/telemetry/map", json.dumps(payload))
        except Exception as e:
            self.get_logger().warn(f"[bridge] map err: {e}")

    def odom_cb(self, msg):
        try:
            q = msg.pose.pose.orientation
            yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                             1.0 - 2.0 * (q.y * q.y + q.z * q.z))
            self.mqttc.publish(
                f"rover/{NODE}/telemetry/odom",
                json.dumps({
                    "x": float(msg.pose.pose.position.x),
                    "y": float(msg.pose.pose.position.y),
                    "z": float(msg.pose.pose.position.z),
                    "yaw": float(yaw),
                }),
            )
        except Exception as e:
            self.get_logger().warn(f"[bridge] odom err: {e}")

    def log_cb(self, msg):
        try:
            self.mqttc.publish(
                f"rover/{NODE}/telemetry/log",
                json.dumps({"line": str(msg.msg), "name": str(msg.name)}),
            )
        except Exception as e:
            self.get_logger().warn(f"[bridge] log err: {e}")

    def cmd_cb(self, msg):
        self.get_logger().info(f"[bridge] cmd_vel vx={msg.linear.x} wz={msg.angular.z}")


def main(args=None):
    rclpy.init(args=args)
    node = RoverBridge()
    node.get_logger().info(
        f"rover_bridge started: mqtt={MQTT_HOST}:{MQTT_PORT} node={NODE}"
    )
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
