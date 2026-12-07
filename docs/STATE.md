# STATE.md — текущее состояние проекта

Последнее обновление: 2026-12-06 (пять Orange Pi: eMMC, очистка, WireGuard, мониторинг на сайте, Wi-Fi — один резервный AP; k3s-кластер на 6 платах)

## Модель работы

Агенты взаимозаменяемы: любой агент выполняет любую роль (Navigator /
Mechanic / Driver / Scout — функциональные шапки, см. AGENTS.md).
Смена агента в середине задачи — по протоколу эстафеты (Handoff в issue).

База знаний в двух местах: канон — `docs/` в GitHub (main), зеркало —
сайт https://3dlb.ru (/kb/, /stages/). После правки docs/ — синхронизировать
сайт (`deploy/build_site.py`), пометка `site-sync: pending` если нет доступа.

## Статус: ЭТАП 0 — подъём первого лидара (Delta-2C PRO)

Приоритет установлен владельцем: один лидар до полного успеха,
затем второй. Шасси и замеры колёс — после этапа 0/1.
Полный план этапа: `docs/roadmap.md` (Этап 0).

**Этап 0 закрыт (2026-11-25, вечер):** первый лидар выдаёт живой скан,
он виден на https://3dlb.ru/console/ (узел `tinker`, ~6 сообщ/с,
360 точек, scan_age ≈ 0.1 с). Осталось: повторить после перезагрузки
Тинкера, второй модуль — этап 1.

## Сессия 2026-11-25 (вечер) — живой лидар на сайте

Роль: Driver. Ветка: `task/tinker-lidar-mqtt`.

Сделано:

- **Распиновка (подтверждена по UM Tinker Board 2 и работе):** pin 8 =
  UART0_TX (gpio81), pin 10 = UART0_RX (gpio80); лидар TX → pin 10,
  GND → pin 6, +5 В (VCC) → pin 2.
- **UART0 включён** пользовательским оверлеем `uart0-lidar`
  (`/boot/overlay-user/uart0-lidar.dtbo`): `/dev/ttyS0`, 16550A,
  `ff180000.serial`, irq 40.
- **Найден и обойдён баг приёма:** после вмешательства в пины через
  gpiolib (`gpiomon`/sysfs) UART0 остаётся в режиме GPIO — `rx` не растёт,
  `LSR.DR` не поднимается. Лечение: `unbind`/`bind` драйвера
  `dw-apb-uart` (зашито в `ExecStartPre` юнита `rover-lidar`).
  Причина: подозрение на то, что debugfs `pinmux-pins` показывает
  «желаемый», а не фактический мультиплексор.
- **Второй корень проблемы — отсутствие общего GND** между БП лидара и
  Тинкером (был подтверждён владельцем и устранён).
- **Протокол:** наш модуль отдаёт `ver = 0x01` (семейство Delta-2A, не
  0x13). При моторе 5 В — 8.05 Гц и только `0xAE` (скорость). При моторе
  **3.3 В — 5.0 Гц и `0xAD` с точками**. Команды запуска по serial нет,
  модуль автономный. Детали — `docs/lidars.md`.
- **Написан декодер** `deploy/node-agent/lidar_delta.py` (0x01 и 0x11/0x13,
  сборка оборота в 360 лучей, атомарная запись `/run/rover/scan.json`).
  Проверен на живой записи: десятки тысяч кадров, 0 ошибок CRC.
- **Агент** `deploy/node-agent/agent.py` доработан: сканы публикуются
  потоком (опрос файла 20 Гц, публикация до ~8/с), скалярная статистика
  лидара — 1 Гц. Добавлены юниты `rover-lidar.service`,
  `rover-agent.service` (в репозитории, не только на железе).
- **Развёрнуто на Тинкере:** `/opt/rover-agent` (+ venv: paho-mqtt,
  psutil), `/etc/rover/agent.env` (600), оба юнита enabled+active.
  MQTT-пользователь `tinker` заведён/ротирован на VDS.
- **Проверка end-to-end:** `/api/nodes` на VDS: `tinker` online,
  `lidar_hz` ≈ 6, `scan_points` 360, `scan_age` 0.1, `rpm` 300,
  `packets_bad` 0.

**`site-sync: done` (2026-11-25, вечер).**

### Сессия 2026-11-25 (позднее) — фиксы пульт / консоль

- Агент не поднимался корректно после ручного запуска (`nohup`): без env
  из `/etc/rover/agent.env` MQTT-пароль пустой → отклонение
  `disconnected, not authorised`. Лечение: `sudo systemctl start
  rover-agent.service`.
- После старта агента консоль показывает `tinker True 6.07 0.1 360`.
- Масштаб карты лидара добавлен (`#mapRange`, 2–10 м → `RANGE_MM`).
- Графики: исправлен overflow (`.chartbox { position: relative; overflow: hidden }`).
- **Итог:** лидара живого скана на сайте **нет** — консоль отдаёт live.

`site-sync: done` (2026-11-25, вечер, позднее).

`site-sync: done` (2026-11-26 — этап 3: 13 файлов выложены в
`/var/www/rover/`, все страницы и `/console/` — HTTP 200).

`site-sync: done` (2026-11-27 — второй лидар: обновлены protocol/roadmap/
STATE, пульт с двумя сканами; 13 файлов, все страницы и `/console/` —
HTTP 200). Бортовые юниты `rover-lidar2`/`rover_lidar2_ros` установлены,
`enabled`+`active`; ждём потока от подключённого лидара.

Известное:

- После перезагрузки Тинкера приём мог не подниматься сам — проверено,
  что `ExecStartPre` с rebind лечит; **проверить полный reboot** ещё раз.
- В консоли остаётся офлайн-узел `graphtest` (эмулятор) — чистится
  перезапуском `rover-console` (не критично).

## Сессия 2026-11-25 (день) — сайт-генератор


Роль: Navigator. Issue: #1 (сайт-зеркало). Ветка: `task/site-generator`.

Сделано:

- Аудит сайта 3dlb.ru: лендинг и `/dashboard/` были ручными (вне
  репозитория) → дрейф от `docs/`; футер врал про «приватный репозиторий»;
  шапки страниц различались; STATE.md на сайт не публиковался; HSTS не
  отдаётся (редирект HTTP→HTTPS в конфиге есть — первая проверка через
  fetch дала ложный отрицательный результат, снято чтением
  `/etc/nginx/sites-enabled/rover.conf`).
- `deploy/site.json` — данные лендинга и дашборда (статус этапа, карточки,
  узлы сети, список статей KB) теперь в репозитории, меняются через PR.
- `deploy/build_site.py` переписан: генерирует `index.html`,
  `dashboard/index.html`, `kb/*.html`, `kb/index.html` (включая
  `state.html` из `docs/STATE.md`), `stages/index.html` с баннером статуса,
  `robots.txt` (Disallow: /). Единая шапка (Проект / Этапы / База знаний /
  Дашборд / Пульт) и футер со ссылкой на GitHub и AGENTS.md.
- `deploy/README.md`: сборка, выкладка на VDS, сниппет nginx
  (HTTP→HTTPS, HSTS, WebSocket для /console/).
- Проверено локально: `python deploy/build_site.py docs dist` — 13 файлов,
  pandoc 3.14, exit 0. Таблица протокола в `/kb/protocol.html` рендерится
  корректно (ложная тревога прошлого аудита снята).

`site-sync: done` (2026-11-25) — 13 файлов выложены в `/var/www/rover/`,
бэкап прежней версии: `/root/rover-www-backup-2026-11-25.tar.gz`. Выложено
из ветки `task/site-generator` (PR #3 на момент выкладки не смерджен).
Проверено по HTTPS: лендинг, дашборд, KB (8 статей), этапы, robots.txt —
200; навигация и футер новые.

Известное:

- В rover-console с тестовой сессии висит офлайн-узел `graphtest`
  (последний скан ~13 ч назад, 2026-11-24 08:29 UTC) — это остаток
  эмулятора, не железо; чистится перезапуском `rover-console`.
- HSTS на VDS не отдаётся: редирект HTTP→HTTPS уже настроен, нужен
  `add_header Strict-Transport-Security` (`TODO(needs-vds)`).
- Пароль сайта и root VDS снова попадали в чат (2026-11-25) — ротировать.
- SSH-доступ к VDS агент получал разово (пароль), ключ не заводили.

## Сессия 2026-11-24 (итоги)

Сделано за сессию:

- Инфраструктура мониторинга на VDS: mosquitto (10.77.0.1:1883 + WS
  127.0.0.1:9001) + rover-console на FastAPI+SQLite+WebSocket
  (/console/) + node-agent для узлов. Весь контур ~180 МБ RAM.
- rover-console: карточки узлов (LWT online/offline), временные
  графики по каждому датчику (30 мин истории + live), карта лидара
  (canvas, вид сверху, затухающий след), панель активности датчиков
  (msg/s, возраст скана), джойстик teleop, редактор конфигурации.
- Формат сканов в MQTT: `telemetry/lidar` с полем `r` [мм], 360 лучей;
  скаляры (rpm, rate_hz, потери) — отдельно, 1 Гц. Сканы в SQLite
  не пишутся (решение D13).
- node-agent пробрасывает сканы декодера из $ROVER_SCAN_FILE
  (/run/rover/scan.json) в telemetry/lidar — мост «декодер → консоль».
- Проверка end-to-end эмулятором fake_publisher: сканы комнаты 6×4 м,
  карта/графики/активность/LWT — всё работает (скриншоты у владельца).
- Сайт-зеркало: пересбор под альбомную ориентацию (ширина 1380 px,
  двухколоночные списки, таблицы на всю ширину, сетка карточек KB),
  ссылка «Пульт» в меню всех страниц (лендинг, дашборд, KB, этапы).
- Исправления: относительные пути API/WS в консоли (баг за nginx-
  префиксом /console/), синхронизация пароля broker-юзера agent после
  ротации, исключение служебных start/step из метрик.
- План ROS 2/Nav2 зафиксирован: этап 3 в roadmap (Jazzy на Armbian
  24.04 Тинкера, rosbridge-прокси на VDS, вкладка навигации),
  границы каналов MQTT/ROS 2/rosbridge в protocol.md и architecture.md.

## Заблокировано (нужен человек)

- [ ] Замерить уровень TX второго лидара мультиметром (3.3 или 5 В) —
      перед подключением кормового модуля; у Delta-2G TX = 5 В
- [ ] Перезагрузить Тинкер и подтвердить, что лидар поднимается сам
      (юнит `rover-lidar` с rebind в `ExecStartPre`)
- [ ] Сменить пароль root VDS и пароль сайта (снова попадали в чат)
- [ ] Завести SSH-ключ агента на VDS вместо разового пароля

## В работе

- Свободно: мост декодер → ROS 2 LaserScan (этап 0.5), затем этап 1 —
  второй лидар (Delta-2A, ШИМ + PID мотора).

## Ближайшие задачи (по приоритету)

1. Этап 0: подъём Delta-2C PRO → LaserScan в RViz (см. roadmap)
2. Этап 1: подъём Delta-2A (ШИМ + PID мотора)
3. Этап 2: шасси — замеры колёс (человек) → печать → привод
4. Этап 3: ROS 2 Jazzy + Nav2 — подробности в roadmap

## Журнал решений

| ID | Дата | Решение | Почему |
|---|---|---|---|
| D1 | 2026-11-24 | Мозг восприятия — Tinker Board 2 | RK3399 (A72+A53) > H6/H618 по CPU для SGBM/ROS 2 |
| D2 | 2026-11-24 | Не «одна плата под камеру» | Стереоподбор требует оба кадра на одной машине |
| D3 | 2026-11-24 | Лидары из пылесосов, не покупать | Оба в списке kaiaai/LDS, экономия |
| D4 | 2026-11-24 | Батареи не параллелить | Разные BMS/износ — пожароопасно |
| D5 | 2026-11-24 | Рама из PETG, модульная, стол 220 мм | AD5X открытая рама: ABS/ASA нет, PLA хрупкий |
| D6 | 2026-11-24 | 4WD скид-стир, 2 × BTS7960 | Штатные колёсные модули, моторы 1–4 А |
| D7 | 2026-11-24 | Один основной ровер A, ровер B на паузе | Фокус ресурсов |
| D8 | 2026-11-24 | Агенты взаимозаменяемы, роли — шапки | Владелец переключается между агентами по наличию токенов |
| D9 | 2026-11-24 | Сначала один лидар (Delta-2C PRO), потом второй | Минимальный работающий сенсор раньше шасси; 2C PRO проще (нет ШИМ) |
| D10 | 2026-11-24 | VDS = хаб проекта: WG, сайт-зеркало, дашборд | Единая точка входа для агентов и узлов, чистый лист |
| D11 | 2026-11-24 | Канон знаний — GitHub, зеркало — сайт | Одна правка в docs/ → синхронизация скриптом |
| D12 | 2026-11-24 | Лёгкий стек мониторинга: mosquitto + FastAPI + SQLite, без Grafana | VDS имеет 380 МБ RAM / 1 CPU; проверено: весь контур ~180 МБ |
| D13 | 2026-11-24 | Сканы лидара в MQTT как JSON {start,step,r:[мм]}, консоль без БД для сканов | Простое декодирование, 2 КБ/скан — легко для брокера; SQLite не раздувается |
| D14 | 2026-11-24 | Nav2 — бортовой стек на Тинкере, сайт общается через rosbridge-прокси | VDS не тянет ROS 2; браузер не видит ровер за NAT; nginx-прокси почти бесплатен |
| D15 | 2026-11-25 | Мотор первого лидара — 3.3 В постоянно (без ШИМ) | Даёт 5 Гц и стабильные `0xAD`; 5 В = 8 Гц, только `0xAE` |
| D16 | 2026-11-25 | Декодер и агент — отдельные systemd-юниты на Тинкере | Лидар падает/перезапускается независимо от телеметрии; сканы идут потоком |
| D17 | 2026-11-25 | `ExecStartPre` с unbind/bind `dw-apb-uart` в юните лидара | gpiolib-вмешательство оставляет UART0 в режиме GPIO; rebind возвращает приём |
| D18 | 2026-11-26 | ROS 2 на Тинкере — Lyrical, не Jazzy | Образ Ubuntu 26.04/resolute: jazzy-пакетов нет; образ не меняли по просьбе владельца |
| D19 | 2026-11-26 | Единый конвейер пульта — MQTT, rosbridge — дополнительно | Консоль уже на MQTT; мост ROS↔MQTT даёт карту/логи/команды без переделки фронтенда |
| D20 | 2026-11-26 | nginx `/rosbridge/` → `10.77.0.11:9090`, не localhost | rosbridge живёт на Тинкере; `127.0.0.1:9090` на VDS давал 502 |
| D21 | 2026-11-26 | `rover_tf`: `odom→base_link` identity 20 Гц до энкодеров | Без TF SLAM не мог обработать ни один скан; честная заглушка, заменить на одометрию колёс |
| D22 | 2026-11-26 | Карта в MQTT — только занятые ячейки (`occupied`) | Полный OccupancyGrid — сотни КБ JSON; индексы — ~0.6 КБ, пульту хватает |
| D23 | 2026-11-27 | У `rover-lidar` нет `After=multi-user.target`, только `network.target` | Иначе цикл `agent → lidar → multi-user → agent`: systemd удалял старт агента при включении |
| D24 | 2026-11-27 | Второй лидар — UART4 на 40-pin (pin 19 TXD / pin 21 RXD), 3.3 В, `overlays=uart4` | Свободен, не требует USB-адаптера; пины делятся с SPI1, который не используется. TX замерен владельцем — 3.3 В |
| D25 | 2026-11-27 | Второй скан идёт отдельным топиком `telemetry/lidar2`, в ROS — `/scan2` | Не ломает существующий `/scan`; пульт рисует оба скана. Слияние в costmap — только после замера TF `base_link→lidar2` |
| D26 | 2026-11-27 | В юнитах второго лидара нет `EnvironmentFile` | `EnvironmentFile=` читается после `Environment=` и перекрывает его: второй декодер писал в `scan.json` лидара №1. Юнитам второго лидара креды не нужны |
| D27 | 2026-11-27 | Обороты Delta-2C PRO регулируются только напряжением/ШИМ на моторе, внутренней стабилизации нет | В референсе kaiaai/LDS 2C крутится ШИМ + PID на ~7 Гц. 3.3 В DC дают 9.4 Гц → лидар шлёт `0xAE` без измерений. Нужен PWM/PID или подбор напряжения ~2.5 В |

## Этап 3 (2026-11-26): ROS 2 + SLAM + Nav2 + пульт

- ROS 2 **Lyrical** (не Jazzy — текущий образ Ubuntu 26.04 / resolute) установлен на
  Тинкере: `ros-lyrical-ros-base`, `navigation2`, `slam-toolbox`, `rosbridge-suite`,
  `nav2-bringup`.
- systemd-юниты Тинкера: `rover_lidar_ros` (`/run/rover/scan.json` → `/scan`),
  `slam_toolbox` (async → `/map`, `use_map_saver=True`, автосейв),
  `nav2_bringup` (`slam:=True use_localization:=True use_sim_time:=False`),
  `rosbridge` (`:9090`), `rover_bridge` (ROS↔MQTT).
- VDS: nginx `/rosbridge/` → `ws://10.77.0.11:9090`, websocket Upgrade → **101**.
- `rover_bridge`: `/map` → `telemetry/map`, `/odom` → `telemetry/odom`,
  `/rosout` → `telemetry/log`; MQTT `rover/<node>/cmd/teleop` → ROS `/cmd_vel`.
- Консоль: broadcast типов `map`/`log` по WebSocket; SLAM-карта рисуется на canvas
  поверх сканов; журнал показывает ROS-логи. На сайте — `/console/`.
- `/odom` — заглушка identity из `rover_tf` (20 Гц); реальной одометрии колёс
  нет до base controller. Nav2/SLAM работают, TF-цепочка полная.
- Путь управления: джойстик → `/console/ws` → `rover/<node>/cmd/teleop` →
  `rover_bridge` → `/cmd_vel` (исполняющего моторного контроллера ещё нет).

## Аудит 2026-11-26 (проверка соответствия пульта)

Проверено на живой системе (MQTT, WebSocket, ROS). Найдены и исправлены
дефекты, из-за которых «карта/логи» в пульте фактически не работали:

| Что было | Причина | Исправление |
|---|---|---|
| `/scan` не публиковался вообще | `Header.stamp = …to_msg().stamp` — нет поля `stamp` | `stamp = …to_msg()` |
| затем «no attribute intensity» | поле LaserScan — `intensities` (мн. ч.) | `msg.intensities` |
| журнал забивался 20 ошибками/с | ошибка на каждом тике 20 Гц | публикация только нового скана (`ts`) + throttle ошибок 5 с |
| карта не строилась | нет TF `odom→base_link`, SLAM искал `base_footprint` | новый `rover_tf`: `odom→base_link` 20 Гц, `base_link→{lidar, base_footprint}` static |
| карта в пульте была точкой | `k = MAP_R/(RANGE_MM/2)` — px/м вместо px/мм | `ppm = MAP_R/(RANGE_MM/1000)`, координаты ячеек от `origin` |
| журнал: XSS + рост DOM | `innerHTML` со строками ROS, без лимита | `textContent`, лимит 300 строк, история `/api/logs` |
| дубли логов | одинаковые строки подряд | дедуп 5 с со счётчиком `×N` |
| карта — сотни КБ JSON в MQTT | полный OccupancyGrid | только `occupied`-индексы (~0.6 КБ) |

Проверка end-to-end после исправлений: `/scan` ~5.3 Гц; `/map` 52×54
(93 занятых ячейки); MQTT `telemetry/{map,odom,log,lidar,system}` идут;
WS-поток отдаёт `scan`, `map`, `pose`, `log`, `metric`; `/api/logs` — 200.

Остаётся: `/odom` — identity (без энкодеров); в журнале Nav2 фоновые
предупреждения `Keepout/SpeedFilter: Filter mask was not received`
(фильтры Nav2 не настроены, на движение не влияют); нет панели
lifecycle/целей Nav2 и клика по карте.

## Второй лидар 2026-11-27

Оборудование: второй Delta-2C PRO, тот же протокол. Подключение — свободный
UART на 40-pin Tinker Board 2:

- **pin 19 — UART4_TXD**, **pin 21 — UART4_RXD** (GPIO1_B0 / GPIO1_A7);
  уровень TX замерен владельцем — **3.3 В**, делитель не нужен;
- UART4 делит пины с SPI1 (не используется). Включён через
  `overlays=uart4` в `/boot/armbianEnv.txt`; после ребута появился
  `/dev/ttyS4` (`ff370000.serial`, 16550A). Остальные юниты после ребута
  остались `active`.

Софт (в репозитории и установлен на борт):

- `rover-lidar2.service` — второй экземпляр `lidar_delta.py`
  (`/dev/ttyS4` → `/run/rover/scan2.json`, `lidar2_stats.json`);
- `agent.py` — `ROVER_LIDAR_EXTRA="lidar2:<scan>:<stats>"` →
  `rover/<node>/telemetry/lidar2`;
- `rover_lidar2_ros.service` + `lidar_node.py` (`ROVER_SCAN_TOPIC=/scan2`,
  `ROVER_SCAN_FRAME=lidar2`, `ROVER_NODE_NAME=rover_lidar2_node`) → `/scan2`;
- `rover_tf.py` публикует статический `base_link→lidar2` (пока identity);
- пульт: сканы обоих лидаров на карте (`lidar` — синий, `lidar2` — жёлтый),
  частоты по каждому в `/api/nodes` (`lidars`), метрики второго лидара
  с префиксом `lidar2_` (не затирают метрики первого).

Состояние на 2026-11-27: оба юнита `enabled`+`active`, `/dev/ttyS4` открыт,
`/run/rover/lidar2_stats.json` пишется, `telemetry/lidar2` идёт в MQTT.
Пакеты от второго лидара приходят без ошибок (`packets_bad = 0`), но все
кадры — `0xAE` (`dlen=1`, только скорость) при **9.4 Гц / 564 об/мин**:
лидар вне окна измерений. Причина — у 2C PRO нет внутренней стабилизации
оборотов, нужен ШИМ с PID на ~7 Гц (D27); постоянные 3.3 В дают 9.4 Гц.
Первый скан (`scan2.json`, rpm 426) собрался только на старте, пока мотор
не раскрутился. Как только обороты войдут в окно, `0xAD` и сканы пойдут
сами, перезапуск не нужен.

Заодно исправлен лимит кадра декодера под 2C (`MAX_FRAME` 95 → 137 байт):
у 2C бывает до 29+ отсчётов, старый лимит отбрасывал бы валидные кадры.

Ограничение: физическое смещение/поворот второго лидара не замерено —
TF `base_link→lidar2` остаётся identity, поэтому в costmap Nav2/SLAM
`/scan2` пока не подмешивается. Пульт показывает его как отдельный слой.

## Этап: второй модуль — Orange Pi 3 LTS (2026-11-27, подготовка)

Цель этапа: вынести второй лидар (Delta-2C PRO) и/или шлюз телеметрии с
Tinker Board 2 на отдельный модуль **Orange Pi 3 LTS** (RK3399, как и Тинкер,
A72+A53), чтобы распределить нагрузку и получить второй вычислитель в флоте.

Планы (см. `deploy/site.json` + `docs/architecture.md`):

1. **OP3 — второй лидар:** lidar_delta + rover-agent на OP3, второй лидар
   подключается к UART OP3; агент публикует в MQTT как новый узел
   (`rover/<node>/telemetry/lidar2`). Декодер — `deploy/node-agent/lidar_delta.py`.
2. **OP3 — шлюз:** телеуправление, видеострим, дашборд (см. site.json,
   `10.77.0.12`, state `waiting` — «ожидает подключение к проекту»).
3. **WireGuard:** peer `orangepil3 → 10.77.0.12` уже описан
   (`deploy/site.json`, `/usr/local/bin/make-peer.sh` на VDS).

Deployment-артефакты для модуля:

- `deploy/node-agent/rover-lidar-opos3.service` — юнит декодера на OP3
  (аналог `rover-lidar2.service`: UART → `/run/rover/scan2.json` → agent).

Ограничения/отложения:

- Мотор 2C (PWM+PID ~7 Гц) — пока не решён (Tinker: busy/exc, без диода).
  Если лидар переедет на OP3 — там тот же RK3399, решение переносится.
- Слияние `/scan` + `/scan2` в costmap Nav2 — после замера TF.

## Нейросеть (rover-policy) — 2026-12-02

Цель этапа: лидар + камера → нейросеть → решение о движении → пульт/VDS.
Общая идея и дорожная карта: `docs/ai-policy.md`.

### Phase 1 — лидарная политика (самый быстрый путь к работающей сети)

Идея: полноценный детектор (YOLO и т. п.) на RK3399 без NPU и без GPU —
нецелесообразен. Вместо этого маленькая MLP по нормализованному скану +
ориентированию цели + предыдущее действие:

- вход: 120 лучей (360→120, min) + sin/cos(цель) + min(дист, 8)/8 + prev(2)
  = `input_dim 125`;
- сеть: 125 → 128 → 128 → 2, tanh на выходе, MSE, He-init, Adam;
- обучение: лёгкий 2D-симулятор (`deploy/ai/rover_policy/sim.py`), учитель —
  потенциальные поля/свободный сектор; **DAgger** (ученик ёдет, метки учителя).

Результат обучения (`train_policy.py`, numpy-MLP, без torch):

- 160 эпизодов генерации, DAgger ×2, eval 200 сцен;
- студент: success **64.5%**, коллизии **13**;
- учитель: success **68.5%**, коллизии **1**;
- размер: ~33k параметров, `.npz` 258 КБ.

### Инференс на борту (готово к проверке)

- `deploy/ai/policy_infer.py` — numpy-инференс + CLI (`--policy --scan`).
- `deploy/node-agent/rover_policy_node.py` — MQTT-узел (sys.path → `/opt/rover-policy`):
  `cmd/teleop source=policy`, телеметрия `telemetry/ai`, стоп-сигналы.
- `deploy/node-agent/rover-policy.service` — юнит, `After=network`, `Wants=rover-agent`.
- Установка: копировать `deploy/ai/policy_infer.py` → `/opt/rover-policy/`,
  `policy.npz`+`policy.json` → `/opt/rover-policy/`, node → `/opt/rover-agent/`.

Fail-safe: скан свежий (<2 s) → иначе стоп; `min_clearance < 0.25` → стоп;
выход ограничен V_MAX/W_MAX.

Флаги включения: `ROVER_POLICY_ENABLED` (env) либо `rover/<node>/config/set {ai_enabled}`.

### Камера

- Xiaomi 360 2K подключена к Tinker (USB) в этой сессии — камера есть.
- Phase 2 — ветка кадра в MLP + дообучение; мета `camera: true`.

### Что осталось

- Поднять политику на борт (`/opt/rover-policy/`), включить `ai_enabled`,
  проверить `telemetry/ai` и выдачу `cmd/teleop` (с учётом, что base controller
  движения пока не написан — команда «принята» узлом агента).
- Дообучение на реальных телеуправляющих данных.
- Интеграция с base controller: `/cmd_vel`, приоритет автономка > MQTT.

## Холодная загрузка 2026-11-27 (агент не стартовал)

Симптом: после включения Тинкера узел в пульте не появлялся.

Причина: в `rover-lidar.service` стояло `After=multi-user.target`.
Оба юнита (`rover-lidar`, `rover-agent`) — `WantedBy=multi-user.target`,
а агент — `After=rover-lidar.service`; получался цикл
`agent → lidar → multi-user → agent`. systemd писал
`Found ordering cycle` и **удалял job `rover-agent.service/start`** —
декодер работал, а телеметрия/сканы в MQTT не уходили.

Исправление: `After=network.target` в `rover-lidar.service`
(`deploy/node-agent/rover-lidar.service`), `daemon-reload`, перезагрузка.

Проверка после реального `systemctl reboot`: `rover-lidar`, `rover-agent`,
`rover_lidar_ros`, `rover_tf`, `nav2_bringup`, `rosbridge`, `rover_bridge` —
все `active`; `systemctl --failed` — пусто; `scan.json` свежий;
`/api/nodes`: `tinker online, lidar_hz 5.87, scan_age 0.0`;
MQTT идут `lidar`, `map`, `odom`, `log`, `system`; в журнале загрузки
цикла нет.

## Сеть узлов: пять Orange Pi 3 LTS (2026-12-06)

Задача владельца: на каждом Orange Pi 3 LTS оставить только систему,
перевести ОС на eMMC (NAND), очистить пользовательские данные и подключить
все платы к сайту через WireGuard; на 3dlb.ru добавить мониторинг плат.

### Носители

На всех пяти платах ОС уже стоит на **eMMC 8 ГБ** (`/dev/mmcblk2p1`, ext4,
7.1 ГБ), а SD-карта 15 ГБ (`/dev/mmcblk0p1`, exfat) смонтирована в
`/mnt/data` как отдельный диск. Переносить ничего не пришлось — система
изначально на NAND/eMMC, SD использовалась как хранилище.

### Очистка (оставлена только система)

Удалено на всех узлах:

- `k3s-agent` + `containerd` (k3s висел в `activating`, ~324 МБ на узел:
  `/var/lib/rancher` 253 МБ + бинарь 71 МБ);
- `/opt/cluster`, `/opt/cluster-logs`, `/opt/backup` — скрипты и стеки k3s;
- кэш apt и списки пакетов.

Дополнительно:

- **node3** — `llama-server.service`, `/home/orangepi/llama*`,
  `/home/orangepi/models` (1.5 ГБ GGUF), `ll.tgz`;
- **node4** — restic-репозиторий и кэш на SD (`/mnt/data/restic-*`, 225 МБ);
- **node5** — `brain-web`, `brain-collector`, `brain-git-sync`,
  `obsidian-plugins` и `/opt/brain` (5.1 ГБ, единственная копия; удалено
  по решению владельца без бэкапа).

Итог: на каждом узле занято ~1.3 ГБ из 7.1 ГБ (было до 7.0 ГБ на node5),
свободно ~5.5 ГБ; `/opt` пуст.

### WireGuard

Пиры выданы скриптом `/usr/local/bin/make-peer.sh` на VDS, конфиги
разложены в `/etc/wireguard/wg0.conf`, сервис `wg-quick@wg0` включён:

| Узел | WG-адрес | Публичный ключ (peer) |
|---|---|---|
| tinker | 10.77.0.11 | `jye6IX1Y0xuAK855kg3v+Jl2UrdlNF3JGTx7xmv4d14=` |
| node1 | 10.77.0.13 | `zfmCMofLT1lFlCZR0To/BCguk90AOt2egWNIdBoU8SY=` |
| node2 | 10.77.0.14 | `ij5YC/AHI2rtaO8rHs8/4dBug17rDWB9tT0imgQI93w=` |
| node3 | 10.77.0.15 | `hmRWYcC62+o+2IUtDrfPLI2xqxf+6svpZNcUymRLuho=` |
| node4 | 10.77.0.16 | `NO021Y+qvD75w/GocJpWzNmGEOFhOuiruUrJRzgT+Ak=` |
| node5 | 10.77.0.17 | `9ksESMssU5/fxcYmaEgrfwKwezUMogMyKdIMRJ6fBAQ=` |

Хаб — VDS `10.77.0.1` (`3dlb.ru:51820`). С VDS все шесть плат пингуются,
RTT ~86–89 мс; handshake обновляется keepalive каждые 25 с.
Пиры `10.77.0.11` (Тинкер) и `10.77.0.12` (OPi3-шлюз) не затронуты.

### Мониторинг на сайте

На каждой плате (включая Тинкер) стоит `node-status.service`:
`/opt/node-status/agent.py`, stdlib HTTP-сервер на WG-адресе, порт 9101,
эндпоинт `/status`. Отдаёт hostname, плату, ядро, uptime, load1/5/15,
температуру SoC, RAM (МБ и %), диск (ГБ и %).

В пульте (`/opt/rover-console/app.py`) добавлен фоновый опрос раз в 10 с и
эндпоинт `GET /api/hosts`; метрики `cpu_temp_c`, `load1`, `mem_used_pct`,
`disk_used_pct`, `uptime_s` пишутся в SQLite (история 7 дней).

На сайте:

- `/dashboard/` — блок «Одноплатники — живой статус» (обновление 5 с);
- `/nodes/` — отдельная страница мониторинга + таблица состава сети;
- в навигацию добавлен пункт «Узлы».

Проверка: `curl http://10.77.0.13:9101/status` с VDS отдаёт JSON;
`/console/api/hosts` возвращает 6 хостов (tinker + node1–node5).

## Wi-Fi: один резервный AP (2026-12-06)

По запросу владельца: Wi-Fi отключён на всех платах, кроме одной OPI —
keeper'а, которая теперь предоставляет резервное соединение для всего
кластера.

- Keeper: Orange Pi **node2** (`192.168.1.235`, WG `10.77.0.14`). Wi-Fi включён:
  `wlan0` UP, fallback-AP `OrangePi-Setup` / `orangepi-setup` (hostapd + dnsmasq),
  сеть AP `192.168.10.1/24`, DHCP 192.168.10.50–150. Сервис `wifi-setup.service`
  (enabled+active) управляет AP.
- Отключено: tinker (`wlp1s0`), node1 (`wlan0`), node3 (`wlan0`), node4 (`wlan0`),
  node5 (`wlan0`) — netplan-файл `30-wifis-dhcp.yaml` удалён, netplan-wpa +
  wpa_supplicant выключены, интерфейс DOWN, адреса удалены.

Осталась только одна Wi-Fi-линия в кластере — резервный канал keeper'а
(сеть `192.168.10.0/24` через AP `OrangePi-Setup`).

## Кластер k3s на шести платах (2026-12-06)

По запросу владельца развёрнут кластер: **Tinker — мастер (control-plane)**, node1–node5 — рабочие.

- Версия: k3s **v1.37.3+k3s1**, containerd **2.3.7-k3s1**, ОС arm64.
- Мастер: `tinkerboard-2` (Tinker Board 2, LAN `192.168.1.123`, WG `10.77.0.11`),
  `k3s.service` enabled+active, API — `https://10.77.0.11:6443` (сертификат содержит WG-адрес).
- Агенты: node1–node5 (WG `10.77.0.13`–`.17`, LAN `.249/.235/.204/.221/.164`), unit
  `k3s-agent.service`, `ExecStart=/usr/local/bin/k3s agent --token=... --server=https://10.77.0.11:6443`.
- Токен join создан на мастере (`k3s token create <token>`), секрет только в
  `/var/lib/rancher/k3s/server/token` (на мастере); в git не попадает.
- Роли: `tinkerboard-2` — control-plane, node1–node5 — `worker` (метка
  `node-role.kubernetes.io/worker=`).
- Системные поды: coredns, metrics-server, local-path — Running. **Traefik и
  servicelb (svclb) удалены с мастера для разгрузки** (Ingress в кластере не
  используется, реверс-прокси — nginx на VDS): deployment/daemonset/service
  удалены, HelmChart-ресурсы `traefik`/`traefik-crd` удалены, манифест
  `traefik.yaml` убран, поставлены `.skip`-файлы (`traefik.skip`,
  `servicelb.skip` в `/var/lib/rancher/k3s/server/manifests`) — k3s не
  переустановит их при рестарте. RAM мастера после удаления ~1.0–1.1 ГБ занято
  (было ~1.4 ГБ).

- Доступ: мастер — `sudo k3s kubectl ...`; для orangepi — kubeconfig в
  `/home/orangepi/.kube/config` + `KUBECONFIG=/home/orangepi/.kube/config kubectl ...`.
- Ресурсы: мастер ~1.45 ГБ RAM (2 ГБ + swap ~600 МБ), ноды ~250 МБ каждая из 2 ГБ;
  диск ~24% занято.

- Ручная установка агента (get.k3s.io через pipe `sh - agent` не работает): скачать
  бинарник `k3s-arm64` в `/usr/local/bin/k3s`, unit `k3s-agent.service` с ExecStart
  `/usr/local/bin/k3s agent --token=<token> --server=https://10.77.0.11:6443`, enable+start.

## Статические IP по LAN (2026-12-06)

DHCP заменён на статику на всех шести платах (netplan, `/etc/netplan/20-static-lan.yaml`,
прошлый `10-dhcp-all-interfaces.yaml` удалён, бэкап в `/root/netplan-backup-10-dhcp.yaml`):

| Узел | IP (LAN) | Интерфейс |
|---|---|---|
| tinkerboard-2 (мастер) | 192.168.1.123 | end0 |
| node1 | 192.168.1.249 | end0 |
| node2 | 192.168.1.235 | end0 |
| node3 | 192.168.1.204 | end0 |
| node4 | 192.168.1.221 | end0 |
| node5 | 192.168.1.164 | end0 |

- Шлюз `192.168.1.1`, DNS `192.168.1.1, 1.1.1.1, 8.8.8.8`, маска /24.
- Маршрут `proto static`, адреса больше не «dynamic» — после перезагрузки/роутера IP не меняется.
- Wi-Fi AP node2 (`192.168.10.1/24`, wlan0) не затронут — управляется `wifi-setup.service`.
- Проверено после применения: k3s/k3s-agent active, WireGuard OK, DNS резолвит 3dlb.ru, кластер 6/6 Ready.

## Разгрузка мастера: системные поды на воркерах (2026-12-06)

- `coredns` и `metrics-server` переведены на воркеры (nodeSelector
  `node-role.kubernetes.io/worker`): coredns → node5, metrics-server → node4.
- На мастер поставлен taint `node-role.kubernetes.io/control-plane=true:NoSchedule` —
  случайные поды на него не садятся; остался только k3s server + local-path-provisioner.
- `lttng-sessiond` (наследие Armbian) отключён.
- Память мастера: ~900 МБ занято / ~1075 МБ available (k3s server ~700 МБ — это
  неуменьшаемая база control-plane).
- Правило дальнейшей раскладки: лидар-нода — только Tinker (UART физически там,
  hostNetwork); инференс политики, камера, обработка — на node1–5.

## Возврат полётного стека на Tinker (2026-12-06)

Восстановлен лидар/AI-стек (до подключения лидара владельцем):

- `/opt/rover-agent`: `agent.py`, `lidar_delta.py`, `rover_policy_node.py` + venv
  (paho-mqtt, psutil, numpy).
- `/opt/rover-policy`: `policy_infer.py`, `camera_capture.py`, `policy.npz`, `policy.json`.
- `/etc/rover/agent.env`: `ROVER_NODE=tinker`, `ROVER_BROKER=10.77.0.1`,
  `ROVER_MQTT_USER=tinker` (пароль обновлён в mosquitto на VDS, в git не попадает),
  `ROVER_POLICY_ENABLED=false` (политика выключена до подключения лидара — fail-safe).
- Сервисы enabled+active: `rover-lidar` (декодер UART, ждёт данные — 0 пакетов),
  `rover-agent` (подключён к брокеру как пользователь `tinker`),
  `rover-policy` (готов, ждёт свежий scan).
- Правка в репо: `deploy/ai/camera_capture.py` — импорт cv2 стал ленивым
  (камера = фаза 2/3, opencv на Tinker пока не ставим).

**ROS 2 / Nav2 — установлены и подняты (2026-12-07, решение владельца)**:
- Tinker — Ubuntu 26.04 (resolute), ROS lyrical встал из apt (328 пакетов,
  включая nav2/slam/rosbridge; /opt/ros/lyrical восстановлен).
- Все ROS-сервисы на Tinker (enabled+active): `rover_lidar_ros` (scan.json →
  /scan), `rover_tf` (TF-дерево), `rover_bridge` (ROS↔MQTT: /map, /odom,
  /cmd_vel→cmd/teleop), `slam_toolbox`, `nav2_bringup`, `rosbridge` (websocket
  9090), `rover-recorder` (датасет). Домен DDS: `ROS_DOMAIN_ID=77` (в юнитах).
- RAM мастера: ~1440 МБ занято / ~530 МБ available + zram 1.9 ГБ — ROS-стек
  на мастере тяжёлый, но живёт; пока лидар не подключен, SLAM/Nav2 ждут /scan.
- **node1–node5 ROS не получат через apt**: Armbian на Debian 13 (trixie,
  Python 3.13), а ROS lyrical собирается только под Ubuntu (libpython3.14,
  boost 1.90 недоступны — установка на node1 падает по зависимостям).
  Воркеры остаются чистыми k3s-агентами; если позже понадобится ROS на
  воркере — вариант: container-образ (podman/docker) или upgrade ОС плат.
- rover-policy-node (numpy MLP) остаётся параллельным путём; ROS/Nav2 —
  для фазы карт/навигации, включится по /scan после подключения лидара.

## AI-каркас: камерная ветка + записывальщик (2026-12-07)

- `deploy/ai/rover_policy/sim.py`: псевдокамера (`render_frame`, 24x32, FOV
  120°) — симулятор рендерит кадр из геометрии сцены; obs = скан(120) +
  кадр(768) + цель(3) + prev(2) = 893 входа.
- `train_policy.py --camera` — обучение камерной модели (DAgger работает).
  Смоук-тест: 131k параметров, ~1 МБ npz, success 62.5% на крошечном датасете.
- `policy_infer.py`: `prep_frame()` — кадр любого разрешения (640x480 и т.п.)
  сводится к `frame_shape` из мета без cv2; проверка `input_dim`.
- `deploy/node-agent/rover_recorder.py` + `rover-recorder.service` — пары
  «скан → действие» (человек/автономка) в `/var/lib/rover/dataset-*.jsonl`
  для дообучения на реальных поездках.
- Прод-политика на борту — прежняя v1 (только лидар, success 64.5%);
  камерная v2 — каркас, в прод не выкладывается, пока нет реальных кадров.

## Пульт: органы управления вместо графиков (2026-12-07)

- `/console/`: убраны «Графики по датчикам» (uPlot удалён), карта лидара
  и активность датчиков остались.
- Блок «Пульт управления» расширен: D-pad (▲◀■▶▼, ■ = аварийный стоп),
  слайдер скорости 10–100%, поддержка клавиатуры (стрелки = ехать,
  Space = стоп), live-индикация vx/wz, тумблер нейронки (ai_enabled через
  config/set), отправка телепа каждые 200 мс только при вводе (dead-man).
- Цели Nav2: поле X/Y (или клик по карте → м) → POST /api/nav/<node>/goal
  → MQTT rover/<node>/nav/goal → rover_bridge → action /navigate_to_pose;
  «Отмена» → nav/cancel; статус — telemetry/nav → WS → строка на карте.
- Нейронка: живой статус решений из telemetry/ai (v, w, min_clearance,
  blocked) — видны в блоке «Нейронка», пропадают через 10 с тишины.
- Копия в репо `deploy/console/{app.py,static/index.html}` = прод на VDS;
  `rover_bridge.py` переписан начисто (репо-версия была побита синком,
  на борту — рабочая) + ветка целей Nav2.

## Редизайн сайта 3dlb.ru (2026-12-07)

- Тема вынесена из `build_site.py` в `deploy/site_css1.py`,
  `deploy/site_css2.py`, `deploy/site_ui.py`; генератор собирает те же
  страницы, вёрстка — полностью новая.
- Светлая/тёмная тема: по системной настройке + переключатель, выбор
  хранится в localStorage, тема ставится до CSS (без вспышки).
- Лендинг: hero с живым радаром, bento «Из чего собран», архитектура
  списком узлов (мастер / хаб / воркеры), сетевые карточки, CTA-блок.
- Статьи: липкое оглавление TOC, прогресс чтения, копирование кода,
  обёртка таблиц, метаданные (номер документа и время чтения).
- Дашборд и «Узлы»: стат-плитки, живые карточки с полосами RAM/диска,
  состояния в pill-бейджах, таблица состава сети.
- Адаптив: сайдбар-drawer с оверлеем, мобильные крошки, одно- и
  двухколоночные сетки. Без внешних CDN и шрифтов.

## Runbook: восстановление k3s-кластера с нуля

Если мастер или агенты потерялись (переустановка ОС, смена платы):

1. **Мастер (Tinker, LAN 192.168.1.123 / WG 10.77.0.11)**:
   - `curl -sfL https://get.k3s.io | sh -s - --tls-san 10.77.0.11 --write-kubeconfig-mode 600`
   - В `/etc/rancher/k3s/k3s.yaml` заменить `server: https://127.0.0.1:6443` → `https://10.77.0.11:6443`, `systemctl restart k3s`.
   - Токен для агентов: `sudo k3s token create <имя>` (формат `[a-z0-9]{6}\.[a-z0-9]{16}`); также лежит в `/var/lib/rancher/k3s/server/token`.
   - kubeconfig пользователя: скопировать `/etc/rancher/k3s/k3s.yaml` в `/home/orangepi/.kube/config`, `chown orangepi`.
2. **Агент (node1–node5)** — `get.k3s.io` через pipe не работает для агента, ставить вручную:
   - `curl -sfL -o /usr/local/bin/k3s https://github.com/k3s-io/k3s/releases/download/v1.37.3%2Bk3s1/k3s-arm64 && chmod +x /usr/local/bin/k3s` (ассета `k3s-agent-arm64` не существует — агент это тот же бинарь).
   - Юнит `/etc/systemd/system/k3s-agent.service`: `ExecStart=/usr/local/bin/k3s agent --token=<токен> --server=https://10.77.0.11:6443`, `ExecStartPre=-/sbin/modprobe br_netfilter` и `overlay` (с минусом). `daemon-reload && enable --now k3s-agent`.
3. **Проверка**: на мастере `k3s kubectl get nodes` — 6/6 Ready; метки worker: `k3s kubectl label node node1..node5 node-role.kubernetes.io/worker= --overwrite`.
4. **Traefik/servicelb не возвращать**: `.skip`-файлы в `/var/lib/rancher/k3s/server/manifests/` (traefik.skip, servicelb.skip); ingress — nginx на VDS.
5. Известные грабли: юнит без `sudo -S` не применить; `token create` с произвольным именем не валиден — только `token generate`/`create` с правильным форматом; в base64-юнитах не терять точность ExecStart (203/EXEC при опечатке).

## Открытые вопросы

- ~~Распиновка~~ — подтверждена: pin 8 TX, pin 10 RX, pin 6 GND, pin 2 +5 В
- ~~Образ Тинкера~~ — Armbian Ubuntu 26.04, ядро 6.18.64
- Уровень TX второго лидара: 3.3 или 5 В (первый подключён напрямую и работает)
- Как поведёт себя приём UART0 после холодной перезагрузки (проверить)
- Сменить пароль root VDS и сайта (были в чате) — напомнить владельцу
