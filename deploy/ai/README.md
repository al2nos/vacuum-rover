# Rover Policy Net — обучаемая нейросеть ровера

Политика принимает решение (lin/ang скорость) по потоку данных датчиков
(скан лидара от `lidar_delta`) и выдаёт управление (`cmd/teleop`).
Модель — маленькая MLP, обучаемая на симуляторе, инференс на CPU платы.

## Архитектура

- **Сеть**: MLP `[lidar(120) + goal(3) + prev(2)] → 128 → 128 → 2`, выход
  tanh → (v, w) нормализованные → физические [м/с, рад/с].
- **Учитель**: потенциальные поля + выбор свободного сектора (sim.py).
- **Данные**: симулятор + DAgger (ученик ёмит сам, метки — учитель).
- **Размер**: ~33k параметров (~258 КБ .npz) — считается за ~1–3 мс на CPU
  (RK3399 A72, numpy).

## Быстрый запуск обучения

```bash
cd /srv/vacuum-rover/deploy/ai
python train_policy.py --episodes 160 --epochs 80 --dagger 2 \
        --dagger-episodes 50 --eval-episodes 200 --out /opt/rover-policy/policy.npz
python policy_infer.py --policy /opt/rover-policy/policy.npz \
        --scan /run/rover/scan.json --goal-angle 0 --goal-dist 8 --json
```

## Обучение на реальных данных

1. Включить `ai_enabled=true` на узле (конфиг `rover/<node>/config/set`).
2. Провести телеуправление (консоль → `cmd/teleop`), синхронно записывая
   скан, кадр камеры и `vx/wz` (pipeline записи — этап дообучения, ниже).
3. Собрать датасет, дообучить политику тем же кодом (`train_policy.py`,
   DAgger-раунд).

## Инференс на борту (Tinker)

- Файлы: `/opt/rover-policy/policy.npz`, `/opt/rover-policy/policy.json`.
- Подключение: `systemd unit rover-policy.service` (зависит от
  `rover-agent.service`; `EnvironmentFile=-/etc/rover/agent.env`).
- Запуск узла: `/opt/rover-agent/rover_policy_node.py` (sys.path →
  `/opt/rover-policy`, модуль `policy_infer`).
- Управление: `rover/<node>/config/set {"ai_enabled": true|false}`.
- Телеметрия: `rover/<node>/telemetry/ai`.

## Безопасность

- скан свежий (< 2 s) — иначе стоп;
- `min_clearance < ROVER_STOP_CLEARANCE (0.25 m)` — стоп;
- выход всегда ограничен `V_MAX/W_MAX` из мета.

## Фазы развития

1. [x] Лидарная политика в симуляторе (phase 1: без камеры).
2. [ ] Реальные данные телеуправления → дообучение (imitation learning).
3. [ ] Камера (Xiaomi 360 2K / USB): ветка изображения в политику (phase 2).
4. [ ] DAgger на борту: действия автономного + корректировки человека.
5. [ ] Интеграция с base controller: `/cmd_vel` + приоритеты (автономка > MQTT).
