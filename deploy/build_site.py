#!/usr/bin/env python3
"""Генератор сайта vacuum-rover: repo -> статические страницы.

Источники:
  docs/*.md        — канон базы знаний (kb/, stages/), GitHub = источник истины
  deploy/site.json — данные лендинга и дашборда (статус, узлы, карточки)

Использование:
  python3 deploy/build_site.py <каталог_с_docs> <каталог_вывода>

Сайт https://3dlb.ru — зеркало базы знаний репозитория, целиком под
basic auth. Пример выкладки и сниппет nginx — deploy/README.md.
Требуется: pandoc.

Дизайн 2026: светлая/тёмная тема (системная + переключатель), сайдбар
с оглавлением, hero с радаром, bento-сетки, статьи с TOC и прогрессом
чтения. Вся тема — deploy/site_css1.py, site_css2.py, site_ui.py.
"""
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

from site_css1 import CSS1
from site_css2 import CSS2
from site_ui import BODY_JS, FAVICON, HEAD_JS, ICONS, LOGO

BASE = pathlib.Path(__file__).resolve().parent
SITE_JSON = BASE / "site.json"
PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc") or "pandoc"
CSS = CSS1 + CSS2

SECTIONS = [
    ("/", "Проект", "project"),
    ("/dashboard/", "Дашборд", "dashboard"),
    ("/nodes/", "Узлы", "nodes"),
    ("/stages/", "Этапы", "stages"),
    ("/console/", "Пульт", "console"),
]

STATE_RU = {"online": "онлайн", "waiting": "ожидание", "paused": "пауза"}
STATE_DOT = {"online": "", "waiting": " wait", "paused": " off"}
STATE_PILL = {"online": "on", "waiting": "wait", "paused": "off"}


def esc(value):
    return html.escape(str(value), quote=True)


def load_site():
    with SITE_JSON.open(encoding="utf-8") as f:
        return json.load(f)


def sidebar_html(site, active, sub=None):
    links = ['<div class="nav-label">Разделы</div>']
    for url, label, icon in SECTIONS:
        on = " on" if url == active else ""
        links.append(
            f'<a class="nav-link{on}" href="{url}">{ICONS[icon]}<span>{esc(label)}</span></a>'
        )
    kb = ['<div class="nav-label">База знаний</div>']
    kb_on = " on" if active == "/kb/" and sub is None else ""
    kb.append(
        f'<a class="nav-link{kb_on}" href="/kb/">{ICONS["kb"]}<span>Оглавление</span></a>'
    )
    by_slug = {p["slug"]: p for p in site["kb"]}
    order = [p["slug"] for p in site["kb"]]
    for group in site.get("kb_groups", []):
        kb.append(f'<div class="nav-group">{esc(group["title"])}</div>')
        for slug in group["slugs"]:
            p = by_slug.get(slug)
            if not p:
                continue
            i = order.index(slug) + 1
            on = " on" if active == "/kb/" and sub == slug else ""
            kb.append(
                f'<a class="nav-sub{on}" href="/kb/{esc(slug)}.html">'
                f'<span class="n">{i:02d}</span><span>{esc(p["title"])}</span></a>'
            )
    nav = "\n    ".join(links + kb)
    return f"""<aside id="sidebar">
  <div class="side-head">
    <a class="brand" href="/">{LOGO}<span>vacuum<em>·</em>rover</span></a>
    <button class="side-close" aria-label="Закрыть меню">×</button>
  </div>
  <nav class="nav" aria-label="Основная навигация">
    {nav}
  </nav>
  <div class="side-foot">
    <div class="cluster-card">
      <div class="row"><span class="pulse"></span>кластер k3s · <b>6/6 Ready</b></div>
      <small>WireGuard · 10.77.0.0/24</small>
    </div>
    <a class="side-gh" href="{esc(site["repo"])}" target="_blank" rel="noopener">
      {ICONS["github"]}<span>Репозиторий</span>
    </a>
  </div>
</aside>"""


def page(site, title, body, active, sub=None, crumb=None, descr=None):
    st = site["status"]
    repo = esc(site["repo"])
    descr = descr or site["hero"]["lead"]
    crumb_html = crumb or '<a href="/">Проект</a>'
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — vacuum-rover</title>
<meta name="description" content="{esc(descr)}">
<meta name="theme-color" content="#f5f5f1">
<link rel="icon" href="{FAVICON}">
{HEAD_JS}
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#main">Перейти к содержимому</a>
{sidebar_html(site, active, sub)}
<div class="main">
  <div class="progress" aria-hidden="true"><i></i></div>
  <header class="topbar">
    <button class="burger" aria-label="Открыть меню">{ICONS["menu"]}</button>
    <nav class="crumbs" aria-label="Хлебные крошки">{crumb_html}</nav>
    <div class="top-actions">
      <span class="stage-chip"><span class="pulse"></span><span>этап: <b>{esc(st["stage"])}</b></span></span>
      <a class="gh-btn" href="{repo}" target="_blank" rel="noopener">{ICONS["github"]}<span>GitHub</span></a>
      <button class="icon-btn" id="themeBtn" aria-label="Сменить тему"></button>
    </div>
  </header>
  <main class="content" id="main">
{body}
  </main>
  <footer>
    <div class="f-brand">{LOGO}<span>vacuum-rover · 2026</span></div>
    <div class="f-links">
      <a href="{repo}" target="_blank" rel="noopener">GitHub</a>
      <a href="/kb/">База знаний</a>
      <a href="/console/">Пульт</a>
      <a href="{repo}/blob/main/AGENTS.md" target="_blank" rel="noopener">AGENTS.md</a>
    </div>
  </footer>
</div>
<div class="overlay" aria-hidden="true"></div>
{BODY_JS}
</body>
</html>
"""


def render_markdown(md_path):
    try:
        result = subprocess.run(
            [PANDOC, "--from", "markdown+pipe_tables", "--to", "html",
             "--wrap=none", str(md_path)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=True,
        )
    except FileNotFoundError:
        sys.exit("pandoc не найден: установите pandoc или добавьте его в PATH")
    out = result.stdout
    # ссылки на соседние документы в репозитории — на сайте это .html
    out = re.sub(
        r'href="([^":#]+)\.md(#[^"]*)?"',
        lambda m: f'href="{m.group(1)}.html{m.group(2) or ""}"',
        out,
    )
    # дорожная карта живёт на отдельной странице /stages/, а не в /kb/
    out = out.replace('href="roadmap.html"', 'href="/stages/"')
    return out


def journal_stats(md_text):
    dates = re.findall(r"^## (\d{4}-\d{2}-\d{2}) — ", md_text, re.M)
    return len(dates), (dates[0] if dates else ""), (dates[-1] if dates else "")


def journalize(md_html):
    """Дата записи — отдельным бейджем, чтобы дневник читался как лента."""
    return re.sub(
        r'<h2 id="([^"]+)">(\d{4}-\d{2}-\d{2}) — (.*?)</h2>',
        r'<h2 id="\1"><span class="jr-date">\2</span> '
        r'<span class="jr-title">\3</span></h2>',
        md_html,
    )


def read_time(md_text):
    words = len(re.findall(r"[0-9A-Za-zА-Яа-яЁё]+", md_text))
    return max(1, round(words / 170))


def status_banner(site):
    st = site["status"]
    return (f'<div class="notice"><span class="pulse"></span><div>'
            f'Статус: <b>{esc(st["stage"])}</b> — {esc(st["title"])} · '
            f'{esc(st["detail"])}</div></div>')


def parse_arch(lines):
    """'Tinker Board 2   10.77.0.11   — роль' -> (name, ip, role)."""
    rows = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        left, _, role = line.partition("—")
        parts = [p.strip() for p in re.split(r"\s{2,}", left.strip()) if p.strip()]
        name = parts[0] if parts else line
        ip = parts[1] if len(parts) > 1 else ""
        rows.append((name, ip, role.strip()))
    return rows


def render_landing(site):
    hero = site["hero"]
    st = site["status"]
    title_html = esc(hero["title"]).replace(
        "мёртвых пылесосов", '<span class="hl">мёртвых пылесосов</span>')

    quick_items = [
        ("/console/", "Пульт", "D-pad, карта лидара, цели Nav2", "console"),
        ("/dashboard/", "Дашборд", "живой статус всех плат", "dashboard"),
        ("/nodes/", "Узлы", "мониторинг по каждому узлу", "nodes"),
        ("/kb/report-2026-12.html", "Отчёт 12/2026", "что сделано за два дня", "kb"),
    ]
    quick = "\n".join(
        f'<a class="q-tile" href="{url}"><span class="q-icon">{ICONS[icon]}</span>'
        f'<span class="q-arrow">{ICONS["arrow"]}</span>'
        f'<b>{esc(label)}</b><small>{esc(descr)}</small></a>'
        for url, label, descr, icon in quick_items)

    components = []
    for i, c in enumerate(site["components"], 1):
        components.append(
            f'<article class="card"><span class="tag">{esc(c["tag"])}</span>'
            f'<h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p>'
            f'<span class="idx">{i:02d}</span></article>')
    components = "\n".join(components)

    arch_rows = []
    for name, ip, role in parse_arch(site["arch"]):
        cls = " master" if "Tinker" in name else " hub" if "VDS" in name else ""
        arch_rows.append(
            f'<div class="arch-row{cls}"><span class="a-dot"></span>'
            f'<span class="a-name">{esc(name)}</span>'
            f'<span class="a-ip">{esc(ip or "—")}</span>'
            f'<span class="a-role">{esc(role)}</span></div>')
    arch_rows = "\n".join(arch_rows)

    net_cards = []
    for i, c in enumerate(site.get("net_cards", [])):
        icon = "globe" if i == 0 else "server"
        links = []
        for key in ("link", "link2"):
            if c.get(key):
                links.append(
                    f'<a href="{esc(c[key]["url"])}">{esc(c[key]["label"])}'
                    f'{ICONS["arrow"]}</a>')
        links_html = (f'<div class="net-links">{"".join(links)}</div>'
                      if links else "")
        net_cards.append(
            f'<article class="card net-card"><span class="net-icon">{ICONS[icon]}</span>'
            f'<h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p>{links_html}</article>')
    net_cards = "\n".join(net_cards)

    body = f"""<div class="hero">
  <div class="hero-copy" data-reveal>
    <a class="eyebrow" href="/kb/report-2026-12.html">
      <span class="pulse"></span><b>Отчёт 12/2026</b><span>что сделано за два дня</span>
      <span class="arr">→</span>
    </a>
    <h1>{title_html}</h1>
    <p class="lead">{esc(hero["lead"])}</p>
    <div class="cta-row">
      <a class="btn primary" href="/console/">Открыть пульт {ICONS["arrow"]}</a>
      <a class="btn ghost" href="/kb/state.html">Состояние проекта</a>
    </div>
    <dl class="hero-stats">
      <div><dt>6</dt><dd>плат в кластере k3s</dd></div>
      <div><dt>2</dt><dd>лидара Delta на борту</dd></div>
      <div><dt>360°</dt><dd>обзор вокруг ровера</dd></div>
    </dl>
  </div>
  <div class="hero-visual" data-reveal>
    <div class="viz-card">
      <div class="viz-top"><span class="pulse"></span>rover-a · live map
        <span class="viz-ip">10.77.0.11</span></div>
      <div class="radar" aria-hidden="true">
        <div class="radar-sweep"></div>
        <span class="radar-dot g d1"></span>
        <span class="radar-dot d2"></span>
        <span class="radar-dot v d3"></span>
        <span class="radar-dot d4"></span>
        <div class="radar-core"><i></i></div>
      </div>
      <div class="viz-foot">
        <span class="chip">SLAM Toolbox</span>
        <span class="chip">Nav2</span>
        <span class="chip">ROS 2 lyrical</span>
        <span class="chip">DOMAIN 77</span>
      </div>
    </div>
  </div>
</div>

<section class="section" data-reveal>
  <div class="section-head">
    <div><div class="kicker">01 — Навигация</div><h2>Быстрый вход</h2></div>
    <div class="hint">{esc(st["stage"])}</div>
  </div>
  <div class="quick-grid">
    {quick}
  </div>
</section>

<section class="section" data-reveal>
  <div class="section-head">
    <div><div class="kicker">02 — Железо</div><h2>Из чего собран</h2></div>
    <div class="hint">доноры, мозг, сенсоры</div>
  </div>
  <div class="bento">
    {components}
  </div>
</section>

<section class="section" data-reveal>
  <div class="section-head">
    <div><div class="kicker">03 — Архитектура</div><h2>Девять узлов, одна сеть</h2></div>
    <div class="hint"><a href="/kb/architecture.html">Подробнее →</a></div>
  </div>
  <div class="arch-list">
    {arch_rows}
  </div>
  <div class="arch-note">
    <span><span class="dot"></span>мастер k3s</span>
    <span><span class="dot hub"></span>хаб WireGuard</span>
    <span><span class="dot off"></span>воркер</span>
  </div>
</section>

<section class="section" data-reveal>
  <div class="section-head">
    <div><div class="kicker">04 — Сеть</div><h2>WireGuard 10.77.0.0/24</h2></div>
    <div class="hint">независимо от домашнего NAT</div>
  </div>
  <div class="net-grid">
    {net_cards}
  </div>
</section>

<div class="cta-band" data-reveal>
  <div>
    <h3>Посмотреть, как ровер думает</h3>
    <p>Пульт: живая карта лидара, телеметрия плат и цели Nav2 — в одном окне.</p>
  </div>
  <div class="cta-row">
    <a class="btn primary" href="/console/">Открыть пульт {ICONS["arrow"]}</a>
    <a class="btn ghost" href="/kb/report-2026-12.html">Читать отчёт</a>
  </div>
</div>"""
    return page(site, "4WD ровер из роботов-пылесосов", body, "/",
                crumb='<a href="/">Проект</a>')


def static_node_card(n):
    state = n.get("state", "offline")
    dot = STATE_DOT.get(state, " off")
    pill = STATE_PILL.get(state, "off")
    return (f'<article class="node-card"><div class="node-head">'
            f'<span class="dot{dot}"></span><h3>{esc(n["name"])}</h3>'
            f'<span class="node-ip">{esc(n["ip"])}</span></div>'
            f'<p class="node-role">{esc(n["role"])}</p>'
            f'<div class="node-foot"><span>{esc(n["note"])}</span>'
            f'<span class="state-pill {pill}">{STATE_RU.get(state, state)}</span>'
            f'</div></article>')


def render_dashboard(site):
    nodes = site["nodes"]
    online = sum(1 for n in nodes if n.get("state") == "online")
    waiting = sum(1 for n in nodes if n.get("state") == "waiting")
    paused = sum(1 for n in nodes if n.get("state") == "paused")
    cards = "\n".join(static_node_card(n) for n in nodes)
    body = f"""<div class="page-head" data-reveal>
  <div class="kicker">Живой мониторинг</div>
  <h1>Дашборд флотилии</h1>
  <p class="lede">Сеть 10.77.0.0/24, шесть плат и хаб на VDS. Живые метрики
  приходят из <a href="/console/">пульта</a> каждые пять секунд.</p>
</div>

{status_banner(site)}

<div class="stat-grid" data-reveal>
  <div class="stat"><b>{len(nodes)}</b><span>узлов в сети</span></div>
  <div class="stat"><b>{online}</b><span>онлайн</span></div>
  <div class="stat"><b>{waiting + paused}</b><span>ждут / на паузе</span></div>
  <div class="stat accent"><b>6/6</b><span>k3s Ready</span></div>
</div>

<div class="section-head" data-reveal>
  <div><div class="kicker">Live</div><h2>Одноплатники</h2></div>
  <div class="hint">обновление каждые 5 секунд</div>
</div>
<div class="live-status"><span class="pulse"></span><span id="fleet-status">загрузка…</span></div>
<div class="node-grid" id="fleet" aria-live="polite">
  <article class="node-card"><p class="node-role">загрузка…</p></article>
  <article class="node-card"><p class="node-role">загрузка…</p></article>
  <article class="node-card"><p class="node-role">загрузка…</p></article>
</div>

<div class="section-head" data-reveal style="margin-top:40px">
  <div><div class="kicker">Состав</div><h2>Узлы сети</h2></div>
  <div class="hint">роли и статические адреса</div>
</div>
<div class="node-grid">
  {cards}
</div>

<p class="page-note">Подробный мониторинг — на странице
<a href="/nodes/">«Узлы»</a>, живая карта и управление — в
<a href="/console/">пульте</a>.</p>"""
    return page(site, "Дашборд", body, "/dashboard/",
                crumb='<a href="/">Проект</a><span class="sep">/</span><span>Дашборд</span>',
                descr="Живой статус плат vacuum-rover: температура, load average, RAM, диск, uptime.")


def render_nodes(site):
    rows = "\n".join(
        f'<tr><td>{esc(n["name"])}</td><td class="mono">{esc(n["ip"])}</td>'
        f'<td>{esc(n["role"])}</td>'
        f'<td><span class="state-pill {STATE_PILL.get(n["state"], "off")}">'
        f'{STATE_RU.get(n["state"], n["state"])}</span>'
        f'<span class="small-note">{esc(n["note"])}</span></td></tr>'
        for n in site["nodes"])
    body = f"""<div class="page-head" data-reveal>
  <div class="kicker">Инфраструктура</div>
  <h1>Одноплатники</h1>
  <p class="lede">Пять Orange Pi 3 LTS и Tinker Board 2 в WireGuard-сети
  10.77.0.0/24. На каждом узле — агент <code>node-status</code> (HTTP/JSON,
  порт 9101); пульт опрашивает их раз в 10 секунд.</p>
</div>

<div class="notice"><span class="pulse"></span><div>
  Живые метрики ниже — из API пульта. Статический состав — из
  <code>deploy/site.json</code>, он обновляется вместе с документацией.</div></div>

<div class="section-head" data-reveal>
  <div><div class="kicker">Live</div><h2>Сейчас в сети</h2></div>
  <div class="hint">CPU · load · RAM · диск · uptime</div>
</div>
<div class="live-status"><span class="pulse"></span><span id="fleet-status">загрузка…</span></div>
<div class="node-grid" id="fleet" aria-live="polite">
  <article class="node-card"><p class="node-role">загрузка…</p></article>
  <article class="node-card"><p class="node-role">загрузка…</p></article>
  <article class="node-card"><p class="node-role">загрузка…</p></article>
</div>

<div class="section-head" data-reveal style="margin-top:40px">
  <div><div class="kicker">Состав</div><h2>Все узлы</h2></div>
  <div class="hint">статическая сводка</div>
</div>
<div class="table-card">
  <table class="data">
    <thead><tr><th>Узел</th><th>IP</th><th>Роль</th><th>Статус</th></tr></thead>
    <tbody>
{rows}
    </tbody>
  </table>
</div>

<div class="section-head" data-reveal style="margin-top:42px">
  <div><div class="kicker">Метрики</div><h2>Что показывает мониторинг</h2></div>
  <div class="hint">источник — агент узла</div>
</div>
<div class="info-grid">
  <div class="info-card"><b>{ICONS["cpu"]}CPU</b><p>Температура SoC и load average — видно перегрев и загрузку.</p></div>
  <div class="info-card"><b>{ICONS["ram"]}RAM</b><p>Занято мегабайт и процент: <code>mem_used_mb</code>, <code>mem_used_pct</code>.</p></div>
  <div class="info-card"><b>{ICONS["disk"]}Диск</b><p>Занято гигабайт и процент корневой ФС — следим за eMMC.</p></div>
  <div class="info-card"><b>{ICONS["clock"]}Uptime</b><p>Время работы и ядро: перезагрузки и обновления не спрячутся.</p></div>
</div>"""
    return page(site, "Узлы", body, "/nodes/",
                crumb='<a href="/">Проект</a><span class="sep">/</span><span>Узлы</span>',
                descr="Мониторинг узлов vacuum-rover: температура, память, диск, uptime.")


def render_kb_page(site, docs_dir, out_dir, slug, title, descr):
    md = docs_dir / f"{slug}.md"
    if not md.exists():
        sys.exit(f"нет файла {md} для страницы «{title}»")
    md_text = md.read_text(encoding="utf-8")
    idx = [p["slug"] for p in site["kb"]].index(slug) + 1
    total = len(site["kb"])
    article_cls = "article"
    label = "База знаний"
    extra_meta = ""
    md_html = render_markdown(md)
    if slug == "journal":
        article_cls = "article journal"
        label = "Дневник"
        count, first, last = journal_stats(md_text)
        extra_meta = f"<span>{count} записей · {first} — {last}</span>"
        md_html = journalize(md_html)
    body = f"""<div class="article-layout">
  <article class="{article_cls}">
    <div class="article-meta">
      <span><span class="dot"></span>{label}</span>
      <span>{idx:02d} / {total:02d}</span>
      <span>~{read_time(md_text)} мин чтения</span>
      {extra_meta}
    </div>
{md_html}
  </article>
  <nav class="toc" id="toc" aria-label="Оглавление страницы"></nav>
</div>"""
    out = out_dir / "kb" / f"{slug}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, title, body, "/kb/", sub=slug,
                        crumb=(f'<a href="/">Проект</a><span class="sep">/</span>'
                               f'<a href="/kb/">База знаний</a><span class="sep">/</span>'
                               f'<span>{esc(title)}</span>'),
                        descr=descr),
                   encoding="utf-8")
    print(f"  {out}")


def render_kb_index(site, out_dir):
    by_slug = {p["slug"]: p for p in site["kb"]}
    order = [p["slug"] for p in site["kb"]]
    groups = []
    for group in site.get("kb_groups", []):
        cards = []
        for slug in group["slugs"]:
            p = by_slug.get(slug)
            if not p:
                continue
            i = order.index(slug) + 1
            feature = " feature" if slug.startswith("report") else ""
            cards.append(
                f'<a class="doc-card{feature}" href="/kb/{esc(slug)}.html">'
                f'<span class="doc-num">{i:02d}</span>'
                f'<span><b>{esc(p["title"])}</b><small>{esc(p["descr"])}</small></span>'
                f'<span class="arr">{ICONS["arrow"]}</span></a>')
        groups.append(
            f'<section class="kb-group">'
            f'<div class="kb-group-head"><h2>{esc(group["title"])}</h2>'
            f'<p>{esc(group["descr"])}</p></div>'
            f'<div class="doc-grid">{"".join(cards)}</div></section>')
    body = f"""<div class="page-head" data-reveal>
  <div class="kicker">Документация</div>
  <h1>База знаний</h1>
  <p class="lede">Канон проекта, разложенный по полкам: сначала статус и
  архитектура, затем железо, софт и история работ. Источник истины —
  Markdown в репозитории, сайт собирается из него.</p>
</div>
{"".join(groups)}"""
    out = out_dir / "kb" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, "База знаний", body, "/kb/",
                        crumb='<a href="/">Проект</a><span class="sep">/</span><span>База знаний</span>',
                        descr="База знаний vacuum-rover: статус, железо, софт, дневник и решения."),
                   encoding="utf-8")
    print(f"  {out}")


def render_stages(site, docs_dir, out_dir):
    md = docs_dir / "roadmap.md"
    if not md.exists():
        sys.exit(f"нет файла {md}")
    md_text = md.read_text(encoding="utf-8")
    body = f"""<div class="article-layout">
  <article class="article">
    <div class="article-meta">
      <span><span class="dot"></span>Дорожная карта</span>
      <span>~{read_time(md_text)} мин чтения</span>
    </div>
{status_banner(site)}
{render_markdown(md)}
  </article>
  <nav class="toc" id="toc" aria-label="Оглавление страницы"></nav>
</div>"""
    out = out_dir / "stages" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, "Дорожная карта", body, "/stages/",
                        crumb='<a href="/">Проект</a><span class="sep">/</span><span>Этапы</span>',
                        descr="Дорожная карта проекта vacuum-rover: этапы, прогресс, блокеры."),
                   encoding="utf-8")
    print(f"  {out}")


def render_robots(out_dir):
    out = out_dir / "robots.txt"
    out.write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"  {out}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 3:
        sys.exit("использование: build_site.py <каталог_с_docs> <каталог_вывода>")
    docs_dir = pathlib.Path(sys.argv[1])
    out_dir = pathlib.Path(sys.argv[2])
    site = load_site()

    print("Landing:")
    out = out_dir / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_landing(site), encoding="utf-8")
    print(f"  {out}")

    print("Dashboard:")
    out = out_dir / "dashboard" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_dashboard(site), encoding="utf-8")
    print(f"  {out}")

    print("Nodes:")
    out = out_dir / "nodes" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_nodes(site), encoding="utf-8")
    print(f"  {out}")

    print("KB:")
    for entry in site["kb"]:
        render_kb_page(site, docs_dir, out_dir, entry["slug"],
                       entry["title"], entry["descr"])
    render_kb_index(site, out_dir)

    print("Stages:")
    render_stages(site, docs_dir, out_dir)

    print("Extra:")
    render_robots(out_dir)


if __name__ == "__main__":
    main()
