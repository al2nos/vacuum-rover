# Протокол обмена данными (MQTT)

Транспорт — MQTT 3.1.1. Брокер: mosquitto на VDS `10.77.0.1:1883`
(доступ только из VPN 10.77.0.0/24, логин/пароль на узле).
Для браузера брокер слушает WebSocket `127.0.0.1:9001` (через nginx).

## Топики

| Топик | Направление | QoS | Retain | Содержимое (JSON) |
|---|---|---|---|---|
| `rover/<node>/telemetry/system` | узел → все | 0 | нет | `{"cpu": %, "mem": %, "temp": °C, "uptime": ч, "ts": epoch}` |
| `rover/<node>/telemetry/lidar` | узел → все | 0 | нет | статистика: `{"speed_hz": , "rpm": , "packets_ok": , "packets_bad": , "frames_meas": , "scan_age": }` |
| `rover/<node>/telemetry/lidar` | узел → все | 0 | нет | **скан:** `{"start": °, "step": °, "rpm": , "r": [мм,…]}` — см. ниже |
| `rover/<node>/telemetry/lidar2` | узел → все | 0 | нет | второй лидар: тот же формат (статистика и скан), отдельный топик |
| `rover/<node>/telemetry/ai` | узел → все | 0 | нет | решение автономной политики: `{"v": м/с, "w": рад/с, "min_clearance": м, "blocked": bool, "source": "policy", "ts": epoch}` |
| `rover/<node>/telemetry/map` | узел → все | 0 | нет | SLAM-карта: `{"occupied": [индексы], "info": {width, height, resolution, origin}}` — см. ниже |
| `rover/<node>/telemetry/odom` | узел → все | 0 | нет | поза: `{"x": м, "y": м, "z": м, "yaw": рад}` |
| `rover/<node>/telemetry/log` | узел → все | 0 | нет | строка ROS-журнала: `{"line": "…", "name": "узел"}` |
| `rover/<node>/status` | узел (LWT) | 0 | **да** | `online` / `offline` (last will) |
| `rover/<node>/cmd/teleop` | пульт → узел | 0 | нет | `{"vx": м/с, "wz": рад/с, "ts": epoch, "source": "teleop|policy"}` |
| `rover/<node>/config` | узел → все | 0 | **да** | текущий конфиг узла (любой JSON) |
| `rover/<node>/config/set` | пульт → узел | 0 | **да** | новый конфиг; узел применяет и публикует в `config` |

`<node>` = имя узла: `tinker`, `opi3`, `zero2w`…

## Сканы лидара (карта)

Оба подтипа сообщения идут в один топик `telemetry/lidar` и
различаются наличием поля `r`. Скаляры (`rpm`, `rate_hz`, потери) —
раз в секунду; скан — с частотой вращения (~6–8 Гц).

```json
{
  "start": 0.0,      // угол первого луча, градусы (0 = вперёд)
  "step": 1.0,       // шаг между лучами, градусы
  "rpm": 352,        // скорость вращения (необязательно)
  "r": [1250, 0, 4300, …]   // 360 дистанций в миллиметрах; 0 = нет отражения
}
```

- Система координат скана: 0° — направление вперёд ровера, угол
  растёт против часовой стрелки (вид сверху). Декодеры kaiaai/LDS
  отдают именно так.
- Полный оборот = 360 лучей при `step: 1.0`. Delta-2C PRO отдаёт
  360 точек/оборот с разрешением 0.25 мм — значения в `r` округляем
  до миллиметров.
- Консоль сканы **не пишет в SQLite**: хранит последний, считает
  частоту (scans/s) и шлёт в браузер по WebSocket (`{"type":"scan",…}`,
  троттлинг ~8/с). В SQLite остаются только скалярные метрики.

## SLAM-карта, поза и журнал (мост ROS ↔ MQTT)

Мост `rover_bridge` на Тинкере публикует:

- `/map` (nav_msgs/OccupancyGrid) → `telemetry/map`. Передаются **только
  занятые ячейки** (`occupied` — индексы `row*width+col`), чтобы не гнать
  в MQTT полный массив (сотни КБ). Формат:

  ```json
  {
    "occupied": [111, 112, 113, …],
    "info": {"width": 52, "height": 54, "resolution": 0.05,
             "origin": {"x": -0.61, "y": -0.77, "z": 0.0}}
  }
  ```

  Мир: `x = origin.x + (col + 0.5)*resolution`, `y = origin.y + (row + 0.5)*resolution`.
- `/odom` (nav_msgs/Odometry) → `telemetry/odom` (10–20 Гц; консоль
  троттлит до 5 Гц). Сейчас поза — identity: энкодеров колёс ещё нет,
  TF `odom → base_link` публикует `rover_tf` (заглушка до base controller).
- `/rosout` (rcl_interfaces/Log) → `telemetry/log`.

Консоль дедуплицирует одинаковые строки журнала (5 с) и хранит последние
300 строк на узел с историей (`GET /api/logs`).

## Мост «декодер → консоль» на узле

Агент узла (`deploy/node-agent/agent.py`) пробрасывает сканы от
локального декодера `deploy/node-agent/lidar_delta.py`: декодер пишет JSON
со сканом в файл `$ROVER_SCAN_FILE` (по умолчанию `/run/rover/scan.json`),
агент при изменении файла публикует его в `telemetry/lidar` (опрос 20 Гц,
публикация до ~8/с). Скалярная статистика пишется декодером в
`$ROVER_LIDAR_STATS` (`speed_hz`, `rpm`, `packets_ok`, `packets_bad`,
`frames_meas`, `frames_speed`, `scan_age`) и публикуется раз в секунду.
Телеметрия системы и телеуправление работают независимо от лидара.

Второй лидар подключается тем же декодером с другим набором env: отдельный
systemd-юнит `rover-lidar2.service` (`ROVER_LIDAR_DEV=/dev/ttyS4`,
`ROVER_SCAN_FILE=/run/rover/scan2.json`,
`ROVER_LIDAR_STATS=/run/rover/lidar2_stats.json`). Агент узнаёт о нём из
`ROVER_LIDAR_EXTRA="lidar2:/run/rover/scan2.json:/run/rover/lidar2_stats.json"`
и публикует в `telemetry/lidar2` (тот же формат). В ROS 2 работает
`rover_lidar2_ros.service`: `/run/rover/scan2.json` → `/scan2`,
`frame_id=lidar2`.

## Границы с ROS 2 / Nav2 (этап 3)

Этот протокол — канал устройств и мониторинга, он не заменяется ROS 2.
Распределение каналов жёсткое:

- **MQTT (этот документ)** — телеметрия, сканы, статус, телеоп-резерв,
  конфиги. Всё, что должно работать на любом железе и за NAT.
- **ROS 2 Lyrical** — бортовой автономный стек на Tinker Board 2:
  LaserScan, tf, slam_toolbox, Nav2, `/cmd_vel`. Внешнего доступа
  не имеет, кроме rosbridge.
- **rosbridge** — WebSocket-JSON поверх ROS 2 на Тинкере (порт 9090);
  nginx на VDS проксирует `/rosbridge/` → `ws://10.77.0.11:9090`.
  Через него браузер может получать полные ROS-топики (`/map`, `/plan`)
  и отправлять цели Nav2 (`/navigate_to_pose`).
- **Мост `rover_bridge`** — компактный срез ROS для пульта по MQTT:
  только занятые ячейки карты, поза, строки журнала. Полные карты/пути/
  costmap через MQTT по-прежнему не гоняются.

Base controller на ровере слушает `/cmd_vel` (ROS) и `cmd/teleop` (MQTT,
через мост) с приоритетом автономки и общим watchdog 0.5 с.

## Нейросеть (rover-policy)

Узел `rover-policy` (Tinker) закрывает конвейер «датчик → решение → управление»:

- вход — скан из `$ROVER_SCAN_FILE` (`lidar_delta` → `scan.json`) + цель
  (`ROVER_GOAL_ANGLE` / `ROVER_GOAL_DIST`) + предыдущее действие;
- инференс numpy-MLP (`deploy/ai/policy_infer.py`, модель `policy.npz`);
- safety: скан свежий (<2 s), `min_clearance < ROVER_STOP_CLEARANCE` → стоп;
- выход — `cmd/teleop` с `"source": "policy"`;
- телеметрия — `telemetry/ai` (для пульт-графиков и журнала).

Включение: `rover/<node>/config/set {"ai_enabled": true}`. По умолчанию —
выключено (fail-safe). Инференс ≈ 5–10 Гц, задержка < 20 мс — в пределах
приемлемого для вакуумного ровера.

## Соглашения

- Телеметрия системы: **1 Гц**. Телеметрия лидара: 1 Гц (агрегаты) +
  сканы с частотой вращения.
- Все временные метки — Unix epoch (секунды, float).
- `ts` в телеметрии — время замера на узле; брокер не подменяет.
- LWT: при подключении узел публикует retained `online` и регистрирует
  will `offline` — пульт так определяет живость узла.
- Конфиг — единственный retained-канал управления: узел при старте
  читает `config/set`, применяет, публикует результат в `config`.
- Телеуправление: `vx` — линейная скорость (м/с, + вперёд),
  `wz` — угловая (рад/с, + против часовой). Таймаут безопасности на
  узле: 0.5 с без пакетов → стоп.

## Пульт

Веб-пульт: `https://3dlb.ru/console/` (логин/пароль сайта).
Сервис `rover-console` на VDS: FastAPI + SQLite + WebSocket,
подписка на все топики `rover/#`. API:

- `GET /api/nodes` — узлы, живость, метрики, активность
  (`sys_hz`, `lidar_hz`, `scan_points`, `scan_age`, `lidars`)
- `GET /api/history?node=&metric=&minutes=` — история из SQLite
- `GET /api/logs?node=&limit=` — последние строки журнала узла (до 300)
- `GET/POST /api/config/<node>` — чтение/запись конфигурации
- `WS /ws` — live-поток: `metric`, `scan`, `map` (occupied-ячейки),
  `pose` (x, y, yaw), `log`; приём команд телеуправления

Экран пульта: карточки узлов · графики по каждому датчику (30 мин +
live) · **карта** (live-сканы лидара + SLAM-занятые ячейки, вид сверху) ·
**активность датчиков** (msg/s по источникам, возраст скана) ·
**состояние ровера** (поза из `/odom`) · джойстик телеуправления ·
редактор конфигурации · **журнал** (ROS-логи с историей и счётчиком
повторов).

## Доступы (хранятся на VDS, НЕ в репозитории)

- `/etc/mosquitto/passwd` — пользователи брокера (root:mosquitto, 640)
- узлы: `tinker`, `opi3`, … ; сервисы: `console`, `agent`
- Пароль консоли: `/opt/rover-console/.env` (`ROVER_MQTT_PASS`)
- Пароли выдаёт владелец или генерирует агент с доступом к VDS;
  в репозиторий — не коммитить. После смены пароля в passwd —
  `systemctl restart mosquitto`.
