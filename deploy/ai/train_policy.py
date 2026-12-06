"""Обучение политики ровера в симуляторе.

    python train_policy.py --episodes 150 --epochs 60 --out policy.npz

Учитель (potential-field) едет к цели, ученик (MLP) учится по его действиям.
Метрика качества — не loss, а доля успешных заездов ученика в симуляторе.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rover_policy import model, sim  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=150)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--hidden", type=int, default=128)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="policy.npz")
    ap.add_argument("--eval-episodes", type=int, default=200)
    ap.add_argument("--dagger", type=int, default=2)
    ap.add_argument("--dagger-episodes", type=int, default=40)
    ap.add_argument("--camera", action="store_true",
                    help="камерная ветка (фаза 2): в obs добавляется псевдокадр")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    t0 = time.time()

    print(f"[data] генерация: {args.episodes} эпизодов...")
    X, Y, gen = sim.generate(rng, episodes=args.episodes, camera=args.camera)
    print(f"[data] {len(X)} переходов, учитель: success {gen['success']}/{gen['episodes']}, "
          f"collision {gen['collision']}  ({time.time() - t0:.1f} с)")

    sizes = [X.shape[1], args.hidden, args.hidden, 2]
    params = model.init_params(sizes, seed=args.seed)
    print(f"[model] {sizes}, параметров: {sum(w.size + b.size for w, b in params)}")

    params, rep = model.fit(params, X, Y, epochs=args.epochs, batch=args.batch,
                            lr=args.lr, seed=args.seed)
    print(f"[fit] best val {rep['best_val']:.5f} на эпохе {rep['best_epoch']}")

    for r in range(1, args.dagger + 1):
        print(f"[dagger {r}] ученик едет сам, метки — учитель...")
        Xd, Yd, dg = sim.generate_dagger(rng, params, episodes=args.dagger_episodes,
                                         camera=args.camera)
        print(f"[dagger {r}] +{len(Xd)} переходов (success {dg['success']}/{dg['episodes']})")
        X = np.concatenate([X, Xd])
        Y = np.concatenate([Y, Yd])
        params, rep = model.fit(params, X, Y, epochs=max(20, args.epochs // 2),
                                batch=args.batch, lr=args.lr * 0.7, seed=args.seed + r)
        print(f"[dagger {r}] best val {rep['best_val']:.5f} на эпохе {rep['best_epoch']}")

    print(f"[eval] ученик, {args.eval_episodes} заездов...")
    ev = sim.evaluate(rng, params, episodes=args.eval_episodes, camera=args.camera)
    ev_teacher = sim.evaluate_teacher(rng, episodes=args.eval_episodes, camera=args.camera)
    print(f"[eval] ученик:  {ev}")
    print(f"[eval] учитель: {ev_teacher}")

    meta = {
        "kind": "rover-policy-mlp",
        "input_dim": int(X.shape[1]),
        "hidden": [args.hidden, args.hidden],
        "rays": sim.RAYS,
        "max_range": sim.MAX_RANGE,
        "v_max": sim.V_MAX,
        "w_max": sim.W_MAX,
        "robot_radius": sim.ROBOT_R,
        "goal_radius": sim.GOAL_R,
        "camera": bool(args.camera),
        "frame_shape": [sim.FRAME_H, sim.FRAME_W] if args.camera else None,
        "trained": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "data": {"episodes": args.episodes, "transitions": int(len(X))},
        "eval": ev,
        "teacher_eval": ev_teacher,
    }
    model.save_policy(args.out, params, meta)
    npz_path = args.out if args.out.endswith(".npz") else args.out + ".npz"
    print(f"[save] {npz_path} (+ .json)  {os.path.getsize(npz_path) / 1024:.1f} КБ")
    print(json.dumps({"student": ev, "teacher": ev_teacher}, ensure_ascii=False))


if __name__ == "__main__":
    main()
