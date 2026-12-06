#!/usr/bin/env python3
"""rover-console — онлайн-мониторинг и пульт управления ровером.

Принимает телеметрию узлов по MQTT, хранит историю в SQLite,
раздаёт live-данные в браузер по WebSocket, публикует команды
телеуправления и конфигурации обратно в MQTT. Сканы лидара хранит
только последние (в SQLite — скаляры), считает активность датчиков
и шлёт сканы в браузер по WebSocket.

Секреты: переменная окружения ROVER_MQTT_PASS (systemd EnvironmentFile
/opt/rover-console/.env на VDS). В репозиторий — никогда.

Деплой на VDS: /opt/rover-console (venv + systemd rover-console.service),
nginx проксирует /console/ → 127.0.0.1:8080.
См. протокол: docs/protocol.md
"""
import asyncio
import concurrent.futures
import json
import os
import sqlite3
import threading
import time
import urllib.request
from collections import deque
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "data" / "rover.db"
STATIC = BASE / "static"
MQTT_HOST = os.environ.get("ROVER_MQTT_HOST", "10.77.0.1")
MQTT_PORT = 1883
MQTT_USER = "console"
MQTT_PASS = os.environ.get("ROVER_MQTT_PASS", "")
RETENTION_DAYS = 7
ONLINE_TIMEOUT = 15.0

TOPIC_TELEMETRY = "rover/+/telemetry/+"
TOPIC_CONFIG = "rover/+/config"
TOPIC_STATUS = "rover/+/status"

# --- одноплатники: живой мониторинг через WG (агент node-status:9101) ---
HOST_PORT = 9101
HOSTS = [
    {"name": "tinker", "ip": "10.77.0.11", "role": "Tinker Board 2 · лидары, ROS 2"},
    {"name": "node1", "ip": "10.77.0.13", "role": "Orange Pi 3 LTS · узел 1"},
    {"name": "node2", "ip": "10.77.0.14", "role": "Orange Pi 3 LTS · узел 2"},
    {"name": "node3", "ip": "10.77.0.15", "role": "Orange Pi 3 LTS · узел 3"},
    {"name": "node4", "ip": "10.77.0.16", "role": "Orange Pi 3 LTS · узел 4"},
    {"name": "node5", "ip": "10.77.0.17", "role": "Orange Pi 3 LTS · узел 5"},
]
host_state = {
    h["name"]: {**h, "online": False, "checked_at": 0.0, "error": "нет данных"}
    for h in HOSTS
}

# --- state ---
db_lock = threading.Lock()
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL")
db.execute(
    """CREATE TABLE IF NOT EXISTS metrics(
       node TEXT, metric TEXT, ts REAL, value REAL)"""
)
db.execute("CREATE INDEX IF NOT EXISTS idx_metrics ON metrics(node, metric, ts)")
db.commit()

nodes: dict = {}          # name -> {online, last_seen, metrics:{}, config}
ws_clients: set = set()
loop: asyncio.AbstractEventLoop | None = None
SCAN_RATE_WINDOW = 30.0   # окно подсчёта частоты сообщений, сек


def node_state(name):
    return nodes.setdefault(
        name, {"online": False, "last_seen": 0.0,
               "metrics": {}, "config": None,
               "scan": None,            # последний скан лидара №1 (совместимость)
               "scans": {},             # лидар -> последний скан {r,start,step,...}
               "scan_sent": {},         # лидар -> время последней отправки в WS
               "map": None,             # последняя SLAM-карта {data, info}
               "logs": deque(maxlen=300),   # журнал узла: {ts, line, count}
               "last_log": None,            # (line, ts) для дедупликации
               "pose": None,                # поза ровера {x, y, yaw} из /odom
               "msgs": {},              # source -> deque timestamps
               "last_map_sent": 0.0,
               "last_pose_sent": 0.0})


def msg_rate(st, source):
    q = st["msgs"].get(source)
    if not q:
        return 0.0
    now = time.time()
    while q and q[0] < now - SCAN_RATE_WINDOW:
        q.popleft()
    return round(len(q) / SCAN_RATE_WINDOW, 2)


# --- мониторинг одноплатников ---
def poll_host(host):
    """Опрашивает node-status агент узла по WG. Ошибка = offline."""
    started = time.time()
    try:
        with urllib.request.urlopen(
                f"http://{host['ip']}:{HOST_PORT}/status", timeout=3) as resp:
            data = json.load(resp)
        return {**host, **data, "online": True,
                "latency_ms": round((time.time() - started) * 1000, 1),
                "checked_at": time.time(), "error": None}
    except Exception as exc:
        return {**host, "online": False, "checked_at": time.time(),
                "error": type(exc).__name__}


def host_poller():
    """Фоновый опрос раз в 10 с: live-состояние + история в SQLite."""
    while True:
        try:
            with concurrent.futures.ThreadPoolExecutor(
                    max_workers=len(HOSTS)) as pool:
                results = list(pool.map(poll_host, HOSTS))
            now = time.time()
            for item in results:
                host_state[item["name"]] = item
                if not item["online"]:
                    continue
                for metric in ("cpu_temp_c", "load1", "mem_used_pct",
                               "disk_used_pct", "uptime_s"):
                    value = item.get(metric)
                    if isinstance(value, (int, float)):
                        with db_lock:
                            db.execute("INSERT INTO metrics VALUES(?,?,?,?)",
                                       (item["name"], metric, now,
                                        float(value)))
                if loop:
                    loop.call_soon_threadsafe(broadcast,
                                              {"type": "host", **item})
            with db_lock:
                db.commit()
        except Exception:
            pass
        time.sleep(10)


# --- mqtt ---
def on_connect(client, _u, _f, rc):
    client.subscribe([(TOPIC_TELEMETRY, 0), (TOPIC_CONFIG, 0),
                      (TOPIC_STATUS, 0)])


def on_message(client, _u, msg):
    parts = msg.topic.split("/")
    if len(parts) != 4:
        return
    _, node, kind, name = parts
    st = node_state(node)
    now = time.time()

    if kind == "telemetry":
        try:
            payload = json.loads(msg.payload)
        except ValueError:
            return
        # учёт активности по источникам (system / lidar / ...)
        q = st["msgs"].setdefault(name, deque())
        q.append(now)
        if name.startswith("lidar") and isinstance(payload.get("r"), list):
            # полный скан: храним последний по каждому лидару
            # (lidar -> telemetry/lidar, lidar2 -> telemetry/lidar2),
            # в SQLite не пишем — только счётчики.
            scan = {"r": payload["r"],
                    "start": float(payload.get("start", 0.0)),
                    "step": float(payload.get("step", 1.0)),
                    "rpm": payload.get("rpm"),
                    "t": now}
            st["scans"][name] = scan
            if name == "lidar":
                st["scan"] = scan
            st["last_seen"] = now
            st["online"] = True
            last = st["scan_sent"].get(name, 0.0)
            if loop and now - last > 0.12:  # ~8 сканов/с макс на лидар
                st["scan_sent"][name] = now
                loop.call_soon_threadsafe(broadcast, {
                    "type": "scan", "node": node, "source": name, **scan})
            # скаляры скана (rpm, rate_hz, потери) — как обычные метрики
            for metric, value in payload.items():
                if metric in ("ts", "r", "start", "step") \
                        or not isinstance(value, (int, float)):
                    continue
                st["metrics"][metric] = value
            return
        if name == "odom":
            x = float(payload.get("x") or 0.0)
            y = float(payload.get("y") or 0.0)
            yaw = float(payload.get("yaw") or 0.0)
            st["pose"] = {"x": x, "y": y, "yaw": yaw, "t": now}
            st["online"] = True
            if loop and now - st["last_pose_sent"] > 0.2:
                st["last_pose_sent"] = now
                loop.call_soon_threadsafe(broadcast, {
                    "type": "pose", "node": node, "x": x, "y": y, "yaw": yaw})
            return
        if name == "map":
            st["map"] = {"occupied": payload.get("occupied") or [],
                         "data": payload.get("data") or [],
                         "info": payload.get("info") or {}}
            st["online"] = True
            # карта тяжёлая — не чаще ~1 Гц
            if loop and now - st["last_map_sent"] > 1.0:
                st["last_map_sent"] = now
                loop.call_soon_threadsafe(broadcast, {
                    "type": "map", "node": node,
                    "occupied": st["map"]["occupied"],
                    "data": st["map"]["data"], "info": st["map"]["info"]})
            return
        if name == "nav":
            st["online"] = True
            st["nav"] = payload
            if loop:
                loop.call_soon_threadsafe(broadcast, {
                    "type": "nav", "node": node, **payload})
            return
        if name == "log":
            line = str(payload.get("line") or "")
            prev = st["last_log"]
            if prev and prev[0] == line and now - prev[1] < 5.0:
                # повтор того же сообщения — только счётчик, без нового шума
                prev[1] = now
                st["logs"][-1]["count"] = st["logs"][-1].get("count", 1) + 1
                return
            st["last_log"] = [line, now]
            entry = {"ts": now, "line": line, "count": 1}
            st["logs"].append(entry)
            if loop:
                loop.call_soon_threadsafe(broadcast, {
                    "type": "log", "node": node, "line": line, "ts": now})
            return
        for metric, value in payload.items():
            if metric == "ts" or not isinstance(value, (int, float)):
                continue
            # статистика доп. лидаров — со своим префиксом, чтобы не
            # затирать метрики лидара №1 (packets_ok, rpm, ...)
            key = (f"{name}_{metric}"
                   if name.startswith("lidar") and name != "lidar" else metric)
            st["metrics"][key] = value
            st["last_seen"] = now
            st["online"] = True
            with db_lock:
                db.execute("INSERT INTO metrics VALUES(?,?,?,?)",
                           (node, key, now, float(value)))
            if loop:
                loop.call_soon_threadsafe(broadcast, {
                    "type": "metric", "node": node,
                    "metric": key, "value": value, "ts": now})
    elif kind == "config":
        try:
            st["config"] = json.loads(msg.payload or b"{}")
        except ValueError:
            st["config"] = None
    elif kind == "status":
        st["online"] = msg.payload == b"online"
        st["last_seen"] = now


def broadcast(msg: dict):
    dead = []
    for ws in ws_clients:
        try:
            asyncio.ensure_future(ws.send_json(msg))
        except Exception:
            dead.append(ws)
    for ws in dead:
        ws_clients.discard(ws)


mqttc = mqtt.Client()
mqttc.username_pw_set(MQTT_USER, MQTT_PASS)
mqttc.on_connect = on_connect
mqttc.on_message = on_message
mqttc.connect(MQTT_HOST, MQTT_PORT)
mqttc.loop_start()


# --- web ---
app = FastAPI(title="rover-console")


@app.on_event("startup")
async def startup():
    global loop
    loop = asyncio.get_running_loop()
    with db_lock:
        db.execute("DELETE FROM metrics WHERE ts < ?",
                   (time.time() - RETENTION_DAYS * 86400,))
        db.commit()
    threading.Thread(target=host_poller, daemon=True).start()


@app.get("/api/hosts")
def api_hosts():
    return JSONResponse([host_state[h["name"]] for h in HOSTS])


@app.get("/api/nodes")
def api_nodes():
    now = time.time()
    out = []
    for name, st in nodes.items():
        online = st["online"] and now - st["last_seen"] < ONLINE_TIMEOUT
        scan = st["scan"]
        lidars = {}
        for src in sorted((k for k in st["msgs"] if k.startswith("lidar")),
                          key=lambda s: (s != "lidar", s)):
            s = st["scans"].get(src)
            lidars[src] = {"hz": msg_rate(st, src),
                           "points": len(s["r"]) if s else 0,
                           "age": round(now - s["t"], 1) if s else None}
        out.append({"name": name, "online": online,
                    "last_seen": st["last_seen"],
                    "sys_hz": msg_rate(st, "system"),
                    "lidar_hz": msg_rate(st, "lidar"),
                    "scan_points": len(scan["r"]) if scan else 0,
                    "scan_age": round(now - scan["t"], 1) if scan else None,
                    "lidars": lidars,
                    **st["metrics"]})
    return JSONResponse(out)


@app.get("/api/history")
def api_history(node: str, metric: str, minutes: int = 30):
    since = time.time() - min(minutes, 24 * 60) * 60
    with db_lock:
        rows = db.execute(
            "SELECT ts, value FROM metrics WHERE node=? AND metric=? AND ts>? ORDER BY ts",
            (node, metric, since)).fetchall()
    return JSONResponse({"node": node, "metric": metric,
                         "ts": [r[0] for r in rows],
                         "value": [r[1] for r in rows]})


@app.get("/api/logs")
def api_logs(node: str, limit: int = 200):
    st = nodes.get(node)
    rows = list(st["logs"])[-min(max(limit, 1), 300):] if st else []
    return JSONResponse({"node": node, "lines": rows})


@app.get("/api/config/{node}")
def api_get_config(node: str):
    st = nodes.get(node)
    return JSONResponse({"config": st["config"] if st else None})


@app.post("/api/config/{node}")
async def api_set_config(node: str, body: dict):
    mqttc.publish(f"rover/{node}/config/set",
                  json.dumps(body), retain=True)
    return JSONResponse({"ok": True, "node": node})


@app.post("/api/nav/{node}/goal")
async def api_nav_goal(node: str, body: dict):
    """Цель для Nav2 через rover_bridge (MQTT rover/<node>/nav/goal)."""
    try:
        x = float(body["x"])
        y = float(body["y"])
        yaw = float(body.get("yaw") or 0.0)
    except (KeyError, TypeError, ValueError):
        return JSONResponse({"ok": False, "error": "нужны числовые x, y"}, status_code=400)
    mqttc.publish(f"rover/{node}/nav/goal",
                  json.dumps({"x": x, "y": y, "yaw": yaw, "ts": time.time()}))
    return JSONResponse({"ok": True, "node": node, "goal": {"x": x, "y": y, "yaw": yaw}})


@app.post("/api/nav/{node}/cancel")
async def api_nav_cancel(node: str):
    mqttc.publish(f"rover/{node}/nav/cancel", json.dumps({"ts": time.time()}))
    return JSONResponse({"ok": True, "node": node})


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    ws_clients.add(websocket)
    try:
        while True:
            msg = await websocket.receive_json()
            if msg.get("type") == "teleop":
                node = msg.get("node", "tinker")
                mqttc.publish(f"rover/{node}/cmd/teleop", json.dumps(
                    {"vx": float(msg.get("vx", 0)),
                     "wz": float(msg.get("wz", 0)), "ts": time.time()}))
    except WebSocketDisconnect:
        pass
    finally:
        ws_clients.discard(websocket)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
