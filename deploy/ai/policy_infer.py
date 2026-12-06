#!/usr/bin/env python3
"""Инференс обученной политики ровера: .npz + .json -> действие.

Используется двумя сценариями:
  1. Offline (на ПК/на борту для теста): python policy_infer.py --policy X.npz --scan scan.json
  2. Node (на Tinker): deploy/node-agent/rover_policy_node.py → подключается
     сюда через sys.path (ROVER_AI_LIB, по умолчанию /opt/rover-policy).

Наблюдение (вектор obs), порядок = input_dim из меты модели:
    [0..N_lidar)   нормализованный скан (каждая луч = дальность/4 м, 0 -> MAX_RANGE)
    [N_lidar+0]    sin(цель, буря)      цель — направление/дистанция (горизонт)
    [N_lidar+1]    cos(цель)
    [N_lidar+2]    min(goal_dist, 8)/8
    [N_lidar+3]    prev_v / V_MAX        предыдущее действие (сглаживание)
    [N_lidar+4]    prev_w / W_MAX

Выход: tanh -> (t_v, t_w); v = (t_v+1)/2 * V_MAX, w = t_w * W_MAX.
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

RAYS = 120
MAX_RANGE = 4.0
V_MAX = 0.6
W_MAX = 1.5


def load(policy):
    base, ext = os.path.splitext(policy)
    if ext != ".npz":
        policy = policy + ".npz"
        base = policy[:-4]
    data = np.load(policy)
    n = len([k for k in data.files if k.startswith("W")])
    params = [(data[f"W{i}"], data[f"b{i}"]) for i in range(1, n + 1)]
    with open(base + ".json", "r", encoding="utf-8") as f:
        meta = json.load(f)
    return params, meta


def forward(params, x):
    h = np.asarray(x, dtype=np.float64)
    for i, (w, b) in enumerate(params):
        z = h @ w + b
        h = np.maximum(z, 0.0) if i < len(params) - 1 else z
    return h


def predict(params, x):
    """x: (..., in) -> (..., 2) [tv, tw] в (-1, 1]."""
    return np.tanh(forward(params, x))


def prep_frame(frame, shape):
    """Кадр -> (h, w) float 0..1 под мету модели, resize без cv2.

    Ближайший сосед через целочисленную индексацию: точности для
    24x32 ветки достаточно, а numpy-зависимости не расширяются.
    """
    h, w = int(shape[0]), int(shape[1])
    a = np.asarray(frame, dtype=np.float64)
    if a.ndim == 1:
        a = a[None, :]
    # grayscale из RGB, если пришло 3 канала
    if a.ndim == 3 and a.shape[-1] == 3:
        a = a @ np.array([0.299, 0.587, 0.114])
    if a.max() > 1.5:  # 0..255 -> 0..1
        a = a / 255.0
    # resize nearest-neighbour к (h, w)
    hi = (np.arange(h) * a.shape[0] / h).astype(int)
    wi = (np.arange(w) * a.shape[1] / w).astype(int)
    return a[np.ix_(hi, wi)]


def _prep_frame(frame, meta):
    return prep_frame(frame, meta.get("frame_shape", (24, 32))).ravel()


def infer_action(params, meta, bins, goal_angle, goal_dist, prev_v=0.0, prev_w=0.0, frame=None):
    """bins: массив длинны RAYS или len(meta['rays']) — дистанции в МЕТРАХ.
    frame: (h, w) ndarray кадра (gray, 0..255) — только если meta['camera'].
    """
    r = np.asarray(bins, dtype=np.float64)
    vmax = float(meta.get("v_max", V_MAX))
    wmax = float(meta.get("w_max", W_MAX))
    mr = float(meta.get("max_range", MAX_RANGE))
    sin_g = math.sin(goal_angle)
    cos_g = math.cos(goal_angle)
    dist_n = min(goal_dist, 8.0) / 8.0
    prev_v_n = prev_v / vmax
    prev_w_n = prev_w / wmax
    if meta.get("camera"):
        if frame is None:
            raise ValueError("meta['camera']=true — нужен кадр (frame)")
        x = np.concatenate([
            np.clip(r, 0.0, mr) / mr,
            _prep_frame(frame, meta),
            [sin_g, cos_g, dist_n, prev_v_n, prev_w_n],
        ])
    else:
        x = np.concatenate([
            np.clip(r, 0.0, mr) / mr,
            [sin_g, cos_g, dist_n, prev_v_n, prev_w_n],
        ])
    expected = int(meta.get("input_dim", 0))
    if expected and x.shape[0] != expected:
        raise ValueError(f"obs {x.shape[0]} != input_dim {expected} из мета")
    y = predict(params, x[None, :])[0]
    tv, tw = float(y[0]), float(y[1])
    v = (tv + 1.0) * 0.5 * vmax
    w = tw * wmax
    n = len(r)
    angles = (np.arange(n) + 0.5) * (360.0 / n) - 180.0
    front = r[np.abs(angles) <= 0.35]
    info = {
        "v": v, "w": w,
        "min_clearance": float(np.min(front)) if len(front) else float(np.min(r)),
        "goal_angle": goal_angle, "goal_dist": goal_dist,
    }
    return float(np.clip(v, 0.0, vmax)), float(np.clip(w, -wmax, wmax)), info


def scan_to_bins(scan, rays=RAYS):
    """{start, step, r:[мм]} -> дистанции в метрах, len = rays."""
    r_mm = [int(v) for v in scan.get("r") or []]
    start = float(scan.get("start") or 0.0)
    step = float(scan.get("step") or 1.0)
    if not r_mm:
        return np.full(rays, MAX_RANGE)
    n = len(r_mm)
    width = 360.0 / rays
    bins = np.full(rays, MAX_RANGE)
    for j in range(rays):
        a0 = start + j * width
        vals = []
        for dist_mm, ang in zip(r_mm, (start + k * step for k in range(n))):
            rel = (ang - a0) % 360.0
            if rel < width - 1e-9 or rel > 360.0 - 1e-9:
                d = MAX_RANGE if dist_mm <= 0 else dist_mm / 1000.0
                vals.append(d)
        bins[j] = min(vals) if vals else MAX_RANGE
    return bins


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="/opt/rover-policy/policy.npz")
    ap.add_argument("--scan", default="/run/rover/scan.json")
    ap.add_argument("--goal-angle", type=float, default=0.0)
    ap.add_argument("--goal-dist", type=float, default=8.0)
    ap.add_argument("--prev-v", type=float, default=0.0)
    ap.add_argument("--prev-w", type=float, default=0.0)
    ap.add_argument("--frame", default=None, help="путь к кадру (PNG) для mode с камерой; иначе None")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    params, meta = load(args.policy)
    with open(os.path.splitext(args.policy)[0] + ".json", "r", encoding="utf-8") as f:
        meta = json.load(f)

    with open(args.scan, "r", encoding="utf-8") as f:
        scan = json.load(f)
    bins = scan_to_bins(scan, meta.get("rays", RAYS))
    frame = None
    if meta.get("camera") and args.frame:
        import cv2 as _cv2
        frame = _cv2.imread(args.frame, _cv2.IMREAD_GRAYSCALE)
    v, w, info = infer_action(params, meta, bins, args.goal_angle, args.goal_dist,
                             prev_v=args.prev_v, prev_w=args.prev_w, frame=frame)
    out = {"v": round(v, 4), "w": round(w, 4), "min_clearance": info["min_clearance"],
           "source": "policy", "policy": meta.get("kind", "rover-policy-mlp"),
           "input_dim": int(len(bins) + 5 + (int(np.asarray(frame).size) if frame is not None else 0))}
    if args.json:
        print(json.dumps(out))
    else:
        print(f"v={v:.3f} m/s  w={w:+.3f} rad/s  min_clearance={info['min_clearance']:.3f} m")


if __name__ == "__main__":
    main()
