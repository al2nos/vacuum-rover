#!/usr/bin/env python3
"""node-status — крошечный HTTP-агент состояния узла для сайта 3dlb.ru.

Отдаёт JSON на /status (и /). Слушает только WG-адрес узла.
Зависимостей нет — стандартная библиотека Python 3.
"""
import json
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BIND = os.environ.get("NODE_STATUS_BIND", "0.0.0.0")
PORT = int(os.environ.get("NODE_STATUS_PORT", "9101"))


def read(path, default=None):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return default


def num(value, cast=float):
    try:
        return cast(value)
    except Exception:
        return None


def status():
    now = time.time()
    up = num((read("/proc/uptime", "0") or "0").split()[0])
    la = [num(x, float) for x in (read("/proc/loadavg", "0 0 0") or "0 0 0").split()[:3]]
    mem = {}
    for line in (read("/proc/meminfo", "") or "").splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            mem[key] = num(val.strip().split()[0], float) or 0
    total = mem.get("MemTotal", 0)
    avail = mem.get("MemAvailable", 0)
    st = os.statvfs("/")
    disk_total = st.f_blocks * st.f_frsize
    disk_free = st.f_bavail * st.f_frsize
    temp = None
    for path in ("/sys/class/thermal/thermal_zone0/temp",
                 "/sys/class/hwmon/hwmon0/temp1_input"):
        raw = num(read(path))
        if raw:
            temp = round(raw / 1000.0, 1)
            break
    model = (read("/proc/device-tree/model", "") or "").replace("\x00", "").strip() or None
    return {
        "hostname": socket.gethostname(),
        "board": model,
        "kernel": os.uname().release,
        "wg_ip": BIND if BIND != "0.0.0.0" else None,
        "uptime_s": int(up or 0),
        "load1": la[0],
        "load5": la[1],
        "load15": la[2],
        "cpu_temp_c": temp,
        "mem_total_mb": round(total / 1024),
        "mem_used_mb": round((total - avail) / 1024),
        "mem_used_pct": round(100 * (total - avail) / total, 1) if total else None,
        "disk_total_gb": round(disk_total / 2**30, 1),
        "disk_used_gb": round((disk_total - disk_free) / 2**30, 1),
        "disk_used_pct": round(100 * (disk_total - disk_free) / disk_total, 1) if disk_total else None,
        "ts": now,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/status"):
            self.send_error(404)
            return
        body = json.dumps(status(), ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    while True:
        try:
            server = ThreadingHTTPServer((BIND, PORT), Handler)
            server.serve_forever()
        except OSError:
            time.sleep(5)
