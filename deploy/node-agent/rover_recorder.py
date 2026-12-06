#!/usr/bin/env python3
"""rover_recorder — запись датасета для дообучения политики (imitation).

Подписывается на MQTT и складывает пары «наблюдение → действие» в jsonl:

  управление человеком:  rover/<node>/cmd/teleop  -> {vx, wz}   + последний скан
  автономные действия:   rover/<node>/telemetry/ai -> {v, w}    + последний скан

Скан берётся из последнего сообщения telemetry/<lidar> (публикует agent.py).
Кадр камеры (фаза 2) появится полем "frame" (24x32, 0..255) — этот же формат
принимают train_policy / policy_infer.

Выход: /var/lib/rover/dataset-YYYYMMDD.jsonl, одна JSON-строка на запись:
  {"ts": ..., "src": "human"|"ai", "cmd": {"vx","wz"}, "scan": {...}}

Не пишем ничего, если скана нет — пары без наблюдения бесполезны.
"""
import json
import os
import time

try:  # paho-mqtt 2.x: старый API колбэков
    client_cls = None
    import paho.mqtt.client as mqtt
except ImportError:
    raise SystemExit("нет paho-mqtt: apt install python3-paho-mqtt")

NODE = os.environ.get("ROVER_NODE", "tinker")
BROKER = os.environ.get("ROVER_BROKER", "10.77.0.1")
OUT_DIR = os.environ.get("ROVER_DATASET_DIR", "/var/lib/rover")

last_scan = None
out = None


def out_path():
    return os.path.join(OUT_DIR, f"dataset-{time.strftime('%Y%m%d')}.jsonl")


def write(rec):
    global out
    if out is None:
        os.makedirs(OUT_DIR, exist_ok=True)
        out = open(out_path(), "a", encoding="utf-8")
    out.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
    out.flush()


def on_message(_c, _u, msg):
    global last_scan
    try:
        payload = json.loads(msg.payload)
    except ValueError:
        return

    if msg.topic.endswith("/telemetry/lidar") or msg.topic.endswith("/telemetry/lidar2"):
        last_scan = payload
        return

    if msg.topic.endswith("/cmd/teleop"):
        rec = {"ts": time.time(), "src": "human",
               "cmd": {"vx": payload.get("vx"), "wz": payload.get("wz")}}
        if last_scan:
            rec["scan"] = last_scan
            write(rec)
            print(f"[rec] human vx={payload.get('vx')} wz={payload.get('wz')}")
        return

    if msg.topic.endswith("/telemetry/ai"):
        rec = {"ts": time.time(), "src": "ai",
               "cmd": {"vx": payload.get("v"), "wz": payload.get("w")},
               "blocked": payload.get("blocked")}
        if last_scan:
            rec["scan"] = last_scan
            write(rec)
        return


def main():
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    except (AttributeError, TypeError):
        client = mqtt.Client()
    client.username_pw_set(os.environ.get("ROVER_MQTT_USER", NODE),
                           os.environ.get("ROVER_MQTT_PASS", ""))
    client.on_message = on_message
    client.connect(BROKER, 1883)
    client.subscribe(f"rover/{NODE}/#")
    print(f"[rec] recorder on {BROKER} node={NODE} -> {out_path()}")
    client.loop_forever()


if __name__ == "__main__":
    main()
