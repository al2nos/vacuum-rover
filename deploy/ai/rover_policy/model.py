"""Крошечная MLP-политика ровера: numpy-инференс и обучение без тяжёлых зависимостей.

Вход  — вектор наблюдения (нормированный скан лидара + цель [+ кадр камеры]).
Выход — (v, w): линейная и угловая скорость, обе в [-1, 1] (tanh),
        затем масштабируются в физические единицы по metadata.

Почему numpy, а не torch/onnxruntime: на Tinker стоит Python 3.14, и
единственные гарантированно доступные пакеты — numpy + OpenCV. Для сети
в ~30k параметров numpy-инференс занимает единицы миллисекунд, а обучение
идёт на ПК тем же кодом (без установки фреймворков).

Формат весов — .npz (W1,b1,...,Wn,bn) + .json с метаданными.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np


def init_params(sizes, seed=0):
    """He-инициализация для ReLU-стека. sizes = [in, h1, ..., out]."""
    rng = np.random.default_rng(seed)
    params = []
    for i in range(len(sizes) - 1):
        w = rng.standard_normal((sizes[i], sizes[i + 1])) * math.sqrt(2.0 / sizes[i])
        b = np.zeros(sizes[i + 1], dtype=np.float64)
        params.append((w.astype(np.float64), b))
    return params


def forward(params, x, cache=False):
    """x: (batch, in). Возвращает (batch, out) — сырые логиты (tanh снаружи)."""
    h = np.asarray(x, dtype=np.float64)
    acts = [h]
    for i, (w, b) in enumerate(params):
        z = h @ w + b
        h = np.maximum(z, 0.0) if i < len(params) - 1 else z
        acts.append(h)
    return (h, acts) if cache else h


def predict_norm(params, x):
    """Нормированный выход политики: (v, w) в [-1, 1]."""
    return np.tanh(forward(params, x))


def save_policy(path, params, meta):
    arrays = {}
    for i, (w, b) in enumerate(params):
        arrays[f"W{i + 1}"] = w
        arrays[f"b{i + 1}"] = b
    np.savez(path, **arrays)
    with open(os.path.splitext(path)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def load_policy(path):
    """Возвращает (params, meta). path — .npz или basename без расширения."""
    base, ext = os.path.splitext(path)
    if ext != ".npz":
        path = path + ".npz"
        base = path[:-4]
    data = np.load(path)
    n = len([k for k in data.files if k.startswith("W")])
    params = [(data[f"W{i}"], data[f"b{i}"]) for i in range(1, n + 1)]
    with open(base + ".json", "r", encoding="utf-8") as f:
        meta = json.load(f)
    return params, meta


class Adam:
    """Adam для списка (W, b)."""

    def __init__(self, params, lr=1e-3, b1=0.9, b2=0.999, eps=1e-8):
        self.lr = lr
        self.b1, self.b2, self.eps = b1, b2, eps
        self.t = 0
        self.m = [(np.zeros_like(w), np.zeros_like(b)) for w, b in params]
        self.v = [(np.zeros_like(w), np.zeros_like(b)) for w, b in params]

    def step(self, params, grads):
        self.t += 1
        c1 = 1.0 - self.b1 ** self.t
        c2 = 1.0 - self.b2 ** self.t
        for i, ((w, b), (gw, gb)) in enumerate(zip(params, grads)):
            for j, (p, g) in enumerate(((w, gw), (b, gb))):
                m, v = self.m[i][j], self.v[i][j]
                m *= self.b1
                m += (1 - self.b1) * g
                v *= self.b2
                v += (1 - self.b2) * (g * g)
                p -= self.lr * (m / c1) / (np.sqrt(v / c2) + self.eps)


def mse_grads(params, x, target):
    """Прямой+обратный проход для выхода tanh и MSE. Возвращает (loss, grads)."""
    y, acts = forward(params, x, cache=True)
    out = np.tanh(y)
    n = x.shape[0]
    loss = float(np.mean((out - target) ** 2))
    d = 2.0 * (out - target) / n * (1.0 - out * out)  # dL/dz последнего слоя
    grads = [None] * len(params)
    for i in range(len(params) - 1, -1, -1):
        w, _b = params[i]
        grads[i] = (acts[i].T @ d, d.sum(axis=0))
        if i > 0:
            d = (d @ w.T) * (acts[i] > 0)
    return loss, grads


def fit(params, X, Y, epochs=40, batch=256, lr=1e-3, val=0.1, seed=0, log=print):
    """Обучение с early-stop по val-loss. Возвращает (params, history)."""
    rng = np.random.default_rng(seed)
    n = len(X)
    idx = rng.permutation(n)
    nval = max(1, int(n * val))
    vi, ti = idx[:nval], idx[nval:]
    opt = Adam(params, lr=lr)
    best = (1e9, None, -1)
    hist = []
    for ep in range(1, epochs + 1):
        rng.shuffle(ti)
        tot = 0.0
        for s in range(0, len(ti), batch):
            bi = ti[s:s + batch]
            loss, grads = mse_grads(params, X[bi], Y[bi])
            opt.step(params, grads)
            tot += loss * len(bi)
        tr = tot / max(1, len(ti))
        vl = float(np.mean((predict_norm(params, X[vi]) - Y[vi]) ** 2))
        hist.append({"epoch": ep, "train": round(tr, 5), "val": round(vl, 5)})
        if vl < best[0]:
            best = (vl, [(w.copy(), b.copy()) for w, b in params], ep)
        if ep == 1 or ep % 10 == 0:
            log(f"  epoch {ep:3d}  train {tr:.5f}  val {vl:.5f}")
    return best[1], {"best_val": best[0], "best_epoch": best[2], "history": hist}
