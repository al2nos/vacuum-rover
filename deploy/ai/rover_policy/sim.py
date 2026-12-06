"""Лёгкий 2D-симулятор ровера: лидар, круговые препятствия, учитель.

Нужен, чтобы получить обучающие данные без железа и без Gazebo:
учитель (потенциальные поля + выбор безопасного сектора) едет к цели,
а нейросеть учится повторять его решения по одному скану лидара.

Геометрия: арена 8x8 м, стены по ±4 м, препятствия — круги.
Скан: 120 лучей (шаг 3°), 0° = вперёд, против часовой.
"""
from __future__ import annotations

import math

import numpy as np

from .model import predict_norm

RAYS = 120
MAX_RANGE = 4.0
DT = 0.1
V_MAX = 0.6      # м/с
W_MAX = 1.5      # рад/с
ROBOT_R = 0.18   # м
HALF = 4.0
SAFE = 0.35      # безопасный зазор при выборе направления, м
GOAL_R = 0.35    # радиус достижения цели, м

# псевдокамера (фаза 2): фронтальный кадр из геометрии сцены.
# Реальная камера позже заменит рендер: camera_capture сводит кадр к тем же
# FRAME_SHAPE (block-mean), поэтому весы совместимы без пересборки сети.
FRAME_W = 32
FRAME_H = 24
FOV = math.radians(120)  # горизонтальный угол обзора "камеры"

RAY_ANGLES = np.linspace(0.0, 2.0 * math.pi, RAYS, endpoint=False)


def wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def cast(pose, obstacles):
    """Дистанции до препятствий/стен, метры. obstacles: (N,3) x,y,r."""
    ox, oy, yaw = pose
    ang = yaw + RAY_ANGLES
    d = np.stack([np.cos(ang), np.sin(ang)], axis=1)  # (R,2)

    t = np.full(RAYS, MAX_RANGE)

    if len(obstacles):
        c = np.asarray(obstacles, dtype=float)
        oc = c[:, :2] - np.array([ox, oy])          # (N,2)
        tca = d @ oc.T                              # (R,N)
        d2 = np.sum(oc * oc, axis=1)[None, :] - tca * tca
        disc = (c[:, 2] ** 2)[None, :] - d2
        hit = (tca > 0) & (disc > 0)
        tt = np.where(hit, tca - np.sqrt(np.maximum(disc, 0.0)), np.inf)
        t = np.minimum(t, tt.min(axis=1))

    dx, dy = d[:, 0], d[:, 1]
    ex, ey = np.abs(dx) > 1e-9, np.abs(dy) > 1e-9
    tx = np.where(ex, (np.where(dx > 0, HALF, -HALF) - ox) / np.where(ex, dx, 1.0), np.inf)
    ty = np.where(ey, (np.where(dy > 0, HALF, -HALF) - oy) / np.where(ey, dy, 1.0), np.inf)
    t = np.minimum(t, np.minimum(tx, ty))
    return np.clip(t, 0.0, MAX_RANGE)


def make_scene(rng):
    """Случайная сцена: старт, цель, 6–10 кругов."""
    for _ in range(100):
        start = np.array([rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 3.2)])
        goal = np.array([rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 3.2)])
        if np.linalg.norm(goal - start) < 2.5:
            continue
        n = int(rng.integers(6, 11))
        obs = []
        ok = True
        for _ in range(n):
            p = np.array([rng.uniform(-3.5, 3.5), rng.uniform(-3.5, 3.5)])
            r = float(rng.uniform(0.2, 0.55))
            if np.linalg.norm(p - start) < r + 0.6 or np.linalg.norm(p - goal) < r + 0.5:
                ok = False
                break
            if any(np.linalg.norm(p - q[:2]) < r + q[2] + 0.25 for q in obs):
                ok = False
                break
            obs.append([p[0], p[1], r])
        if ok:
            yaw = float(rng.uniform(-math.pi, math.pi))
            return np.array([start[0], start[1], yaw]), goal, np.array(obs)
    # вырожденный, но валидный случай
    return np.array([-3.0, -3.0, 0.0]), np.array([3.0, 3.0]), np.array([[0.0, 0.0, 0.4]])


def build_obs(bins, bearing, dist, prev_v=0.0, prev_w=0.0, frame=None):
    """frame: (FRAME_H, FRAME_W) float 0..1 — кадр «камеры» (фаза 2).

    Порядок входа: скан(120) + [кадр(768)] + цель(3) + prev(2).
    Кадр стоит перед целевыми признаками — детерминированный слот,
    совпадает с порядком в policy_infer.build_obs.
    """
    r = np.clip(bins, 0.0, MAX_RANGE) / MAX_RANGE
    parts = [r]
    if frame is not None:
        parts.append(np.asarray(frame, dtype=np.float64).ravel())
    parts.append(np.array([
        math.sin(bearing), math.cos(bearing), min(dist, 8.0) / 8.0,
        prev_v / V_MAX, prev_w / W_MAX,
    ]))
    return np.concatenate(parts).astype(np.float64)


def encode_action(v, w):
    return np.array([2.0 * v / V_MAX - 1.0, w / W_MAX], dtype=np.float64)


def decode_action(y):
    v = (float(y[0]) + 1.0) * 0.5 * V_MAX
    w = float(y[1]) * W_MAX
    return max(0.0, min(V_MAX, v)), max(-W_MAX, min(W_MAX, w))


def _goal_in_pose(pose, goal):
    dx, dy = goal[0] - pose[0], goal[1] - pose[1]
    return math.atan2(dy, dx) - pose[2], math.hypot(dx, dy)


def teacher(pose, goal, bins):
    """Реактивный учитель: ехать к цели по свободному сектору."""
    bearing, dist = _goal_in_pose(pose, goal)
    bearing = wrap(bearing)

    # коридорная безопасность: луч считается свободным, только если свободны соседи
    m = bins.copy()
    for k in (1, 2):
        m = np.minimum(m, np.roll(bins, k))
        m = np.minimum(m, np.roll(bins, -k))
    safe = m > SAFE

    if not safe.any():
        i = int(np.argmax(bins))
        turn = wrap(RAY_ANGLES[i])
        return 0.0, math.copysign(W_MAX, turn if turn != 0 else 1.0)

    # угол луча i в системе ровера = RAY_ANGLES[i] (0..2pi); приводим к (-pi,pi]
    angles = np.array([wrap(a) for a in RAY_ANGLES])
    err = np.abs(np.array([wrap(a - bearing) for a in angles]))
    # цена: отклонение от цели + небольшая плата за поворот от «прямо»
    cost = np.where(safe, err + 0.25 * np.abs(angles), np.inf)
    best = float(angles[int(np.argmin(cost))])
    # если прямой сектор свободен — не виляем
    if safe[0] and abs(bearing) < 0.35:
        best = bearing

    w = float(np.clip(2.0 * best, -W_MAX, W_MAX))
    front = float(np.min(m[np.abs(angles) < 0.45]))
    v = V_MAX * float(np.clip((front - 0.3) / 0.8, 0.0, 1.0)) * (0.25 + 0.75 * max(0.0, math.cos(best)))
    return v, w


def render_frame(pose, obstacles, rng=None):
    """Псевдокадр «камеры» (FRAME_H x FRAME_W, float 0..1).

    Каждый столбец — направление в FOV; яркость ~ близость препятствия
    в этом направлении, вертикальный градиент имитирует перспективу.
    Заменяется реальным кадром camera_capture (фаза 2), разметка та же.
    """
    ox, oy, yaw = pose[0], pose[1], pose[2]
    cols = np.linspace(-FOV / 2.0, FOV / 2.0, FRAME_W) + yaw
    d = np.stack([np.cos(cols), np.sin(cols)], axis=1)  # (W,2)

    depth = np.full(FRAME_W, MAX_RANGE)
    if len(obstacles):
        c = np.asarray(obstacles, dtype=float)
        oc = c[:, :2] - np.array([ox, oy])
        tca = d @ oc.T
        d2 = np.sum(oc * oc, axis=1)[None, :] - tca * tca
        disc = (c[:, 2] ** 2)[None, :] - d2
        hit = (tca > 0) & (disc > 0)
        tt = np.where(hit, tca - np.sqrt(np.maximum(disc, 0.0)), np.inf)
        depth = np.minimum(depth, tt.min(axis=1))

    # стены: аналогично cast, но только в пределах кадра
    dx, dy = d[:, 0], d[:, 1]
    ex, ey = np.abs(dx) > 1e-9, np.abs(dy) > 1e-9
    tx = np.where(ex, (np.where(dx > 0, HALF, -HALF) - ox) / np.where(ex, dx, 1.0), np.inf)
    ty = np.where(ey, (np.where(dy > 0, HALF, -HALF) - oy) / np.where(ey, dy, 1.0), np.inf)
    depth = np.minimum(depth, np.minimum(tx, ty))
    depth = np.clip(depth, 0.0, MAX_RANGE)

    # яркость: ближе -> темнее (как тень объекта), плюс шум «датчика»
    lum = (depth / MAX_RANGE)[None, :]  # (1, W)
    grad = np.linspace(0.85, 1.0, FRAME_H)[:, None]  # лёгкая перспектива по вертикали
    frame = np.clip(lum * grad, 0.0, 1.0)
    if rng is not None:
        frame = frame + rng.normal(0.0, 0.02, frame.shape)
    return np.clip(frame, 0.0, 1.0)


def step(pose, v, w):
    x, y, yaw = pose
    yaw = wrap(yaw + w * DT)
    x += v * math.cos(yaw) * DT
    y += v * math.sin(yaw) * DT
    return np.array([x, y, yaw])


def rollout(rng, policy="teacher", params=None, max_steps=220, noise=0.25,
            collect=True, label_teacher=False, camera=False):
    """Один эпизод. Возвращает (samples|None, success, collision, steps).

    label_teacher=True — при езде ученика метки берутся у учителя (DAgger).
    camera=True — в obs добавляется псевдокадр (фаза 2).
    """
    pose, goal, obs_geo = make_scene(rng)
    samples, prev_v, prev_w = [], 0.0, 0.0
    collision = False
    for _ in range(max_steps):
        bins = cast(pose, obs_geo)
        bearing, dist = _goal_in_pose(pose, goal)
        frame = render_frame(pose, obs_geo, rng=rng) if camera else None
        ob = build_obs(bins, bearing, dist, prev_v, prev_w, frame=frame)
        if policy == "teacher" or params is None:
            v, w = teacher(pose, goal, bins)
            tv, tw = v, w
        else:
            v, w = decode_action(predict_norm(params, ob[None, :])[0])
            tv, tw = (teacher(pose, goal, bins) if label_teacher else (v, w))

        if collect:
            samples.append((ob, encode_action(tv, tw)))

        if policy == "teacher" and noise > 0:
            if rng.random() < noise:
                w = float(np.clip(w + rng.normal(0, 0.3), -W_MAX, W_MAX))
                v = float(np.clip(v * rng.uniform(0.45, 1.0), 0, V_MAX))

        pose = step(pose, v, w)
        prev_v, prev_w = v, w

        if np.min(bins) < ROBOT_R * 0.9:
            collision = True
            break
        if np.linalg.norm(pose[:2] - goal) < GOAL_R:
            return samples, True, False, len(samples)

    return samples, False, collision, len(samples)


def generate(rng, episodes=120, max_steps=220, camera=False):
    """Данные от учителя (с шумом исследования)."""
    X, Y = [], []
    succ = col = 0
    for _ in range(episodes):
        samples, ok, c, _n = rollout(rng, policy="teacher", max_steps=max_steps, camera=camera)
        X.extend(s[0] for s in samples)
        Y.extend(s[1] for s in samples)
        succ += int(ok)
        col += int(c)
    return np.array(X), np.array(Y), {"episodes": episodes, "success": succ, "collision": col}


def generate_dagger(rng, params, episodes=40, max_steps=220, camera=False):
    """DAgger: ученик едет сам, метки ставит учитель на посещённых состояниях."""
    X, Y = [], []
    succ = col = 0
    for _ in range(episodes):
        samples, ok, c, _n = rollout(rng, policy="student", params=params,
                                     max_steps=max_steps, collect=True,
                                     label_teacher=True, camera=camera)
        X.extend(s[0] for s in samples)
        Y.extend(s[1] for s in samples)
        succ += int(ok)
        col += int(c)
    return np.array(X), np.array(Y), {"episodes": episodes, "success": succ, "collision": col}


def evaluate(rng, params, episodes=200, max_steps=300, camera=False):
    succ = col = 0
    for _ in range(episodes):
        _s, ok, c, _n = rollout(rng, policy="student", params=params,
                                max_steps=max_steps, noise=0.0, collect=False,
                                camera=camera)
        succ += int(ok)
        col += int(c)
    return {"episodes": episodes, "success": succ, "collision": col,
            "success_rate": round(succ / episodes, 3)}


def evaluate_teacher(rng, episodes=200, max_steps=300, camera=False):
    succ = col = 0
    for _ in range(episodes):
        _s, ok, c, _n = rollout(rng, policy="teacher", max_steps=max_steps,
                                noise=0.0, collect=False, camera=camera)
        succ += int(ok)
        col += int(c)
    return {"episodes": episodes, "success": succ, "collision": col,
            "success_rate": round(succ / episodes, 3)}
