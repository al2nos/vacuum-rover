#!/usr/bin/env python3
"""rover-policy — нейросетевой узел ровера: lidar -> политика -> /cmd/teleop.

Линия данных: $ROVER_SCAN_FILE (lidar_delta) -> scan.json -> policy_infer
-> действие (v, w) -> safety -> rover/<node>/cmd/teleop -> base controller.

Безопасность (всегда включена, независимо от ai_enabled):
  - скан свежий (mtime < 2 с) — иначе стоп;
  - мин. дальность вперёд < ROVER_STOP_CLEARANCE (0.25 м) — стоп;
  - действие ограничено V_MAX/W_MAX из меты модели.

ai_enabled=false (по умолчанию через env ROVER_POLICY_ENABLED или конфигом
rover/<node>/config) — узел не публикует команды; автономный режим включается
вручную владельцем через пульт/VDS. По умолчанию узел ЗАКРЫТ (fail-safe).

Телеметрия: rover/<node>/telemetry/ai — {"v","w","min_clearance","blocked",
"source":"policy","ts"}.

Камера (phase 2): env ROVER_CAMERA=1 + meta.policy["camera"]=true — далее.
"""
from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.environ.get("ROVER_AI_LIB", "/opt/rover-policy"))

import numpy as np  # noqa: E402

from policy_infer import infer_action, load, scan_to_bins, RAYS, MAX_RANGE  # noqa: E402
from camera_capture import get_camera  # noqa: E402

import paho.mqtt.client as mqtt  # noqa: E402

NODE = os.environ.get("ROVER_NODE", "tinker")
BROKER = os.environ.get("ROVER_BROKER", "10.77.0.1")
USER = os.environ.get("ROVER_MQTT_USER", NODE)
PASS = os.environ.get("ROVER_MQTT_PASS", "")
SCAN_FILE = os.environ.get("ROVER_SCAN_FILE", "/run/rover/scan.json")
POLICY = os.environ.get("ROVER_POLICY", "/opt/rover-policy/policy.npz")
AI_ENABLED = os.environ.get("ROVER_POLICY_ENABLED", "false").lower() in ("1", "true", "yes", "on")
GOAL_ANGLE = float(os.environ.get("ROVER_GOAL_ANGLE", 0.0))
GOAL_DIST = float(os.environ.get("ROVER_GOAL_DIST", 8.0))
STOP_CLEARANCE = float(os.environ.get("ROVER_STOP_CLEARANCE", 0.25))
SCAN_MAX_AGE = float(os.environ.get("ROVER_SCAN_MAX_AGE", "2.0"))
CAMERA = os.environ.get("ROVER_CAMERA", "0").lower() in ("1", "true", "yes", "on")
CAM_DEV = int(os.environ.get("ROVER_CAMERA_DEV", "0"))
PUB_HZ = 5.0
telemetry = {"v": 0.0, "w": 0.0, "min_clearance": MAX_RANGE, "blocked": False,
             "source": "policy", "ts": time.time()}

config = {}
_cam = None
CAM_FRAME_OK = False


def _get_cam():
    global _cam
    if _cam is None or _cam.cap is None or not _cam.cap.isOpened():
        _cam = get_camera(dev=CAM_DEV, w=1280, h=720)
    return _cam


def _mtime():
    try:
        return os.path.getmtime(SCAN_FILE)
    except OSError:
        return 0.0


def compute():
    """Возвращает (v, w, info, alive). alive=False — стоп (нет свежего скана)."""
    global telemetry, CAM_FRAME_OK
    try:
        with open(SCAN_FILE, "r", encoding="utf-8") as f:
            scan = json.load(f)
        age = time.time() - os.path.getmtime(SCAN_FILE)
    except (OSError, ValueError):
        age = float("inf")
    alive = age < SCAN_MAX_AGE
    params, meta = load(POLICY)
    bins = scan_to_bins(scan, meta.get("rays", RAYS)) if alive else np.full(RAYS, MAX_RANGE)
    frame = None
    if alive and meta.get("camera") and CAMERA:
        try:
            frame = _get_cam().grab()
        except Exception:
            frame = None
    CAM_FRAME_OK = bool(frame is not None)
    if not alive:
        return 0.0, 0.0, {**telemetry, "min_clearance": MAX_RANGE, "blocked": True}, False
    v, w, info = infer_action(params, meta, bins, GOAL_ANGLE, GOAL_DIST,
                              prev_v=telemetry.get("v", 0.0) * 0.6, prev_w=telemetry.get("w", 0.0),
                              frame=frame)
    blocked = info["min_clearance"] < STOP_CLEARANCE
    if blocked:
        v, w = 0.0, 0.0
    return v, w, info, True


def teleop_loop():
    global telemetry, config
    last_t = time.time()
    last_pub = 0.0
    while True:
        v, w, info, alive = compute()
        if AI_ENABLED and alive:
            now = time.time()
            if now - last_pub >= 1.0 / PUB_HZ:
                last_pub = now
                payload = {"vx": round(v, 3), "wz": round(w, 3), "ts": time.time(),
                           "source": "policy", "policy": "rover-policy-mlp"}
                client.publish(f"rover/{NODE}/cmd/teleop", json.dumps(payload))
        telemetry = {**telemetry, "v": v, "w": w, "min_clearance": info["min_clearance"],
                     "blocked": (not alive) or (info["min_clearance"] < STOP_CLEARANCE),
                     "source": "policy", "ts": time.time(), "frame_ok": CAM_FRAME_OK}
        if time.time() - last_t >= 1.0:
            client.publish(f"rover/{NODE}/telemetry/ai", json.dumps(telemetry))
            last_t = time.time()
        time.sleep(0.2)


def on_connect(_c, _u, _f, rc):
    client.publish(f"rover/{NODE}/status", "online", retain=True)
    client.subscribe(f"rover/{NODE}/config/set")


def on_message(_c, _u, msg):
    global config, AI_ENABLED
    try:
        payload = json.loads(msg.payload)
    except ValueError:
        return
    if msg.topic.endswith("/config/set"):
        config.update(payload)
        AI_ENABLED = bool(config.get("ai_enabled", AI_ENABLED))
        print(f"[policy] config applied: ai_enabled={AI_ENABLED}", flush=True)


try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
except (AttributeError, TypeError):
    client = mqtt.Client()
client.username_pw_set(USER, PASS)
client.will_set(f"rover/{NODE}/status", "offline", retain=True)
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, 1883)
client.loop_start()

import threading  # noqa: E402
threading.Thread(target=teleop_loop, daemon=True).start()

while True:
    time.sleep(3600)
