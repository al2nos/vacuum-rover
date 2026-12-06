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

Генерируются: index.html (лендинг), dashboard/index.html, kb/*.html,
kb/index.html, stages/index.html, robots.txt.

Вёрстка: фиксированное боковое меню (разделы + оглавление базы знаний),
контент справа; на узких экранах меню складывается в верхнюю панель.
"""
import html
import json
import os
import pathlib
import shutil
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent
SITE_JSON = BASE / "site.json"
PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc") or "pandoc"

CSS = """
  :root{
    --bg:#0d1117; --bg2:#0a0e14; --panel:#161b22; --line:#21262d; --text:#e6edf3;
    --dim:#8b949e; --accent:#58a6ff; --green:#3fb950; --orange:#d29922; --red:#f85149;
    --side-w:264px;
  }
  *{margin:0;padding:0;box-sizing:border-box}
  html{scroll-behavior:smooth}
  body{background:var(--bg);color:var(--text);font-family:-apple-system,"Segoe UI",Roboto,Arial,sans-serif;line-height:1.65}

  /* ===== боковое меню ===== */
  aside{position:fixed;top:0;left:0;bottom:0;width:var(--side-w);background:var(--bg2);
    border-right:1px solid var(--line);overflow-y:auto;padding:20px 0 32px;z-index:50}
  .side-logo{display:block;padding:0 22px 18px;font-weight:700;font-size:17px;text-decoration:none;color:var(--text)}
  .side-logo span{color:var(--accent)}
  .side-sec{padding:14px 22px 6px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}
  aside nav a{display:block;padding:7px 22px;color:var(--dim);text-decoration:none;font-size:14px;border-left:2px solid transparent}
  aside nav a:hover{color:var(--text);background:#11161d}
  aside nav a.on{color:var(--text);border-left-color:var(--accent);background:#11161d}
  aside nav a.sub{padding-left:38px;font-size:13px}
  aside nav a.sub.on{border-left-color:var(--green)}
  .side-live{margin:18px 22px 0;padding:10px 12px;border:1px solid var(--line);border-radius:8px;font-size:12px;color:var(--dim)}
  .side-live b{color:var(--green)}
  .burger{display:none}

  /* ===== контент ===== */
  .main{margin-left:var(--side-w);min-height:100vh;display:flex;flex-direction:column}
  .topbar{position:sticky;top:0;background:rgba(13,17,23,.92);backdrop-filter:blur(6px);
    border-bottom:1px solid var(--line);padding:12px 28px;z-index:40;display:flex;align-items:center;gap:16px}
  .topbar .path{color:var(--dim);font-size:13px}
  .topbar .path a{color:var(--dim);text-decoration:none}
  .topbar .path a:hover{color:var(--text)}
  .topbar .status-chip{margin-left:auto;font-size:12px;color:var(--dim);border:1px solid var(--line);border-radius:20px;padding:4px 12px}
  .topbar .status-chip b{color:var(--orange)}
  .content{flex:1;width:100%;max-width:1240px;padding:28px 36px 64px}
  article{padding-bottom:24px}
  article p,article blockquote{max-width:820px}
  h1{font-size:30px;margin-bottom:20px;letter-spacing:-.01em}
  h2{font-size:20px;margin:34px 0 12px;padding-top:18px;border-top:1px solid var(--line)}
  h2:first-of-type{border-top:none;padding-top:0;margin-top:8px}
  h3{font-size:16px;margin:20px 0 8px}
  p,li{color:#c9d1d9;font-size:15px}
  ul,ol{padding-left:24px;margin:8px 0}
  @media(min-width:1100px){article ul{columns:2;column-gap:44px}article li{break-inside:avoid}}
  a{color:var(--accent)}
  code{background:#010409;border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:13px;color:#a5d6ff}
  pre{background:#010409;border:1px solid var(--line);border-radius:8px;padding:14px;overflow-x:auto;margin:12px 0;font-size:13px;color:#a5d6ff}
  pre code{background:none;border:none;padding:0}
  table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}
  th,td{border:1px solid var(--line);padding:8px 12px;text-align:left}
  th{background:var(--panel)}
  blockquote{border-left:3px solid var(--accent);padding-left:14px;color:var(--dim);margin:12px 0}
  .status-banner{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--orange);border-radius:8px;padding:14px 18px;margin-bottom:24px;font-size:14px}
  .status-banner b{color:var(--orange)}
  footer{border-top:1px solid var(--line);padding:22px 36px;color:var(--dim);font-size:13px;margin-top:auto}
  footer a{color:var(--dim)}
  input[type="checkbox"]{accent-color:var(--green);margin-right:8px}

  /* сетки карточек */
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin:16px 0}
  .grid a{display:block;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px 18px;text-decoration:none;color:var(--text);font-size:15px;transition:border-color .15s}
  .grid a:hover{border-color:var(--accent);transform:translateY(-1px)}
  .grid a small{display:block;color:var(--dim);font-size:12px;margin-top:4px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:20px;transition:border-color .15s}
  .card:hover{border-color:#30363d}
  .card h3{font-size:16px;margin-bottom:8px}
  .card p{color:var(--dim);font-size:14px}
  .card .tag{display:inline-block;font-size:11px;color:var(--accent);border:1px solid var(--line);border-radius:4px;padding:2px 8px;margin-bottom:10px}
  .card .links{margin-top:12px;font-size:14px}
  .card .links a{display:inline-block;margin-right:16px}

  /* лендинг */
  .hero{padding:56px 0 40px;text-align:center}
  .hero h1{font-size:40px;margin-bottom:16px}
  .hero p{color:var(--dim);font-size:18px;max-width:680px;margin:0 auto 24px}
  .badge{display:inline-block;border:1px solid var(--line);border-radius:20px;padding:6px 16px;font-size:13px;color:var(--dim);margin:0 4px 8px}
  .badge b{color:var(--green);font-weight:600}
  section.block{padding:40px 0;border-top:1px solid var(--line)}
  section.block h2{margin-top:0;padding-top:0;border-top:none}

  /* узлы/дашборд */
  .node h3{font-size:15px;margin-bottom:6px}
  .node .muted{color:var(--dim);font-size:13px}
  .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);margin-right:8px}
  .dot.wait{background:var(--orange)}
  .dot.off{background:var(--dim)}
  .dot.bad{background:var(--red)}
  .node .metrics{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
  .node .metrics span{font-size:12px;color:var(--dim);background:#0d1117;border:1px solid var(--line);border-radius:4px;padding:2px 8px}
  .muted.small{font-size:12px}
  .live-status{color:var(--dim);font-size:13px;margin:6px 0 14px}
  .crumb{color:var(--dim);font-size:13px;margin-bottom:16px}
  .crumb a{color:var(--dim)}

  /* мобильная версия: меню складывается наверх */
  @media(max-width:920px){
    aside{position:fixed;top:0;left:-100%;width:min(84vw,320px);transition:left .2s;box-shadow:0 0 40px rgba(0,0,0,.5)}
    body.side-open aside{left:0}
    .main{margin-left:0}
    .burger{display:block;background:none;border:1px solid var(--line);color:var(--text);border-radius:8px;padding:6px 10px;font-size:16px;cursor:pointer}
    .content{padding:20px 18px 48px}
    footer{padding:18px}
    .hero h1{font-size:30px}
    .hero{padding:32px 0 24px}
  }
"""

# Структура сайта: (url, label, подраздел-заголовок?)
SECTIONS = [
    ("/", "Проект"),
    ("/dashboard/", "Дашборд"),
    ("/nodes/", "Узлы"),
    ("/stages/", "Этапы"),
    ("/console/", "Пульт"),
]

LIVE_JS = """
<script>
(function(){
  const el = document.getElementById('fleet');
  if (!el) return;
  const fmt = s => {
    if (s == null) return '—';
    const d = Math.floor(s/86400), h = Math.floor((s%86400)/3600), m = Math.floor((s%3600)/60);
    if (d) return d + 'д ' + h + 'ч';
    if (h) return h + 'ч ' + m + 'м';
    return m + 'м';
  };
  const num = (v, suffix) => (typeof v === 'number' && isFinite(v) ? v + (suffix || '') : '—');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  async function refresh(){
    try {
      const res = await fetch('/console/api/hosts', {cache:'no-store'});
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const hosts = await res.json();
      el.innerHTML = hosts.map(h => {
        const on = !!h.online;
        return '<div class="card node">' +
          '<h3><span class="dot' + (on ? '' : ' bad') + '"></span>' + esc(h.name) + '</h3>' +
          '<p class="muted">' + esc(h.ip) + ' · ' + esc(h.role) + '</p>' +
          (on
            ? '<div class="metrics">' +
                '<span>CPU ' + num(h.cpu_temp_c, ' °C') + '</span>' +
                '<span>LA ' + num(h.load1) + '</span>' +
                '<span>RAM ' + num(h.mem_used_pct, '%') + '</span>' +
                '<span>диск ' + num(h.disk_used_pct, '%') + '</span>' +
                '<span>uptime ' + fmt(h.uptime_s) + '</span>' +
              '</div>'
            : '<p class="muted">офлайн · ' + esc(h.error || 'нет ответа') + '</p>') +
          '<p class="muted small">' + esc(h.board) + (h.kernel ? ' · ' + esc(h.kernel) : '') + '</p>' +
          '</div>';
      }).join('');
      const st = document.getElementById('fleet-status');
      if (st) st.textContent = 'обновлено ' + new Date().toLocaleTimeString('ru-RU');
    } catch (e) {
      el.innerHTML = '<div class="card"><p class="muted">нет связи с пультом: ' + esc(e.message) + '</p></div>';
    }
  }
  refresh();
  setInterval(refresh, 5000);
})();
</script>
<script>
document.addEventListener('click', function(e){
  if (e.target.closest('.burger')) document.body.classList.toggle('side-open');
  else if (!e.target.closest('aside')) document.body.classList.remove('side-open');
});
</script>
"""


def esc(value):
    return html.escape(str(value), quote=True)


def load_site():
    with SITE_JSON.open(encoding="utf-8") as f:
        return json.load(f)


def sidebar_html(site, active, sub=None):
    """active — основной раздел ('/', '/kb/'...), sub — страница kb."""
    links = []
    for url, label in SECTIONS:
        cls = ' class="on"' if url == active else ""
        links.append(f'<a href="{url}"{cls}>{label}</a>')
    kb = ['<div class="side-sec">База знаний</div>']
    kb.append(f'<a href="/kb/"{" class=\"on\"" if active == "/kb/" and sub is None else ""}>Оглавление</a>')
    for p in site["kb"]:
        on = ' class="sub on"' if (active == "/kb/" and sub == p["slug"]) else ' class="sub"'
        kb.append(f'<a href="/kb/{esc(p["slug"])}.html"{on}>{esc(p["title"])}</a>')
    side = "\n    ".join(links) + "\n    " + "\n    ".join(kb)
    fleet = site["fleet_summary"] if "fleet_summary" in site else "6 плат · WireGuard · k3s"
    return f"""<aside>
  <a class="side-logo" href="/">vacuum<span>-</span>rover</a>
  <nav>
    {side}
  </nav>
  <div class="side-live">кластер k3s · <b>6/6 Ready</b><br>{esc(fleet)}</div>
</aside>"""


def page(site, title, body, active, sub=None, crumb=None, status_chip=True):
    repo = site["repo"]
    st = site["status"]
    chip = (f'<span class="status-chip">этап: <b>{esc(st["stage"])}</b></span>'
            if status_chip else "")
    crumb_html = (f'<div class="path">{crumb}</div>' if crumb else "")
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)} — vacuum-rover</title>
<style>{CSS}</style>
</head>
<body>
{sidebar_html(site, active, sub)}
<div class="main">
  <div class="topbar">
    <button class="burger" aria-label="Меню">☰</button>
    {crumb_html}
    {chip}
  </div>
  <div class="content">
{body}
  </div>
  <footer>
    vacuum-rover · код и документация: <a href="{esc(repo)}">al2nos/vacuum-rover</a> ·
    ведут сменяющиеся ИИ-агенты по правилам <a href="{esc(repo)}/blob/main/AGENTS.md">AGENTS.md</a>
  </footer>
</div>
{LIVE_JS}
</body>
</html>
"""


def render_markdown(md_path):
    try:
        result = subprocess.run(
            [PANDOC, "--from", "markdown+pipe_tables", "--to", "html",
             str(md_path)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=True,
        )
    except FileNotFoundError:
        sys.exit("pandoc не найден: установите pandoc или добавьте его в PATH")
    return result.stdout


def status_banner(site):
    st = site["status"]
    return (f'<div class="status-banner">Статус: <b>{esc(st["stage"])}</b> — '
            f'{esc(st["title"])} · {esc(st["detail"])}</div>')


def render_landing(site):
    hero = site["hero"]
    st = site["status"]
    badges = [f'<span class="badge">Статус: <b>{esc(st["stage"])}</b> — {esc(st["title"])}</span>']
    badges += [f'<span class="badge">{esc(b)}</span>' for b in site.get("badges", [])]

    cards = []
    for c in site["components"]:
        cards.append(f"""      <div class="card">
        <span class="tag">{esc(c["tag"])}</span>
        <h3>{esc(c["title"])}</h3>
        <p>{esc(c["text"])}</p>
      </div>""")
    components = "\n".join(cards)

    arch = esc("\n".join(site["arch"]))

    net = []
    for c in site.get("net_cards", []):
        links = []
        for key in ("link", "link2"):
            if c.get(key):
                links.append(f'<a href="{esc(c[key]["url"])}">{esc(c[key]["label"])}</a>')
        links_html = f'\n        <div class="links">{" ".join(links)}</div>' if links else ""
        net.append(f"""      <div class="card">
        <h3>{esc(c["title"])}</h3>
        <p>{esc(c["text"])}</p>{links_html}
      </div>""")
    net = "\n".join(net)

    quick = "\n".join(
        f'<a href="{esc(u)}">{esc(l)}<small>{esc(d)}</small></a>'
        for u, l, d in [
            ("/dashboard/", "Дашборд", "живой статус всех шести плат"),
            ("/nodes/", "Узлы", "мониторинг по каждому узлу"),
            ("/kb/architecture.html", "Архитектура", "роли плат, сеть, кластер"),
            ("/stages/", "Этапы", "дорожная карта и прогресс"),
        ])
    body = f"""<div>
  <div class="hero">
    <h1>{esc(hero["title"])}</h1>
    <p>{esc(hero["lead"])}</p>
    {" ".join(badges)}
  </div>

  <section class="block" id="quick">
    <h2>Быстрый вход</h2>
    <div class="grid">
{quick}
    </div>
  </section>

  <section class="block" id="about">
    <h2>Из чего собран</h2>
    <div class="cards">
{components}
    </div>
  </section>

  <section class="block" id="arch">
    <h2>Архитектура</h2>
    <pre>{arch}</pre>
    <p><a href="/kb/architecture.html">Подробнее об архитектуре</a></p>
  </section>

  <section class="block" id="net">
    <h2>Сеть 10.77.0.0/24</h2>
    <div class="cards">
{net}
    </div>
  </section>
</div>"""
    return page(site, "4WD ровер из роботов-пылесосов", body, "/", crumb='<a href="/">Проект</a>')


def render_dashboard(site):
    cards = []
    for n in site["nodes"]:
        dot_cls = {"online": "", "waiting": " wait", "paused": " off"}.get(n["state"], " off")
        cards.append(f"""      <div class="card node">
        <h3><span class="dot{dot_cls}"></span>{esc(n["name"])}</h3>
        <p class="muted">{esc(n["ip"])} · {esc(n["role"])}<br>{esc(n["note"])}</p>
      </div>""")
    cards = "\n".join(cards)
    body = f"""<div>
  {status_banner(site)}
  <h1>Дашборд флотилии</h1>
  <p style="color:var(--dim);margin-bottom:20px">vacuum-rover · сеть 10.77.0.0/24 · живой статус узлов и статическая сводка</p>

  <h2>Одноплатники — живой статус</h2>
  <p class="live-status" id="fleet-status">обновление каждые 5 секунд</p>
  <div class="cards" id="fleet">
    <div class="card"><p class="muted">загрузка…</p></div>
  </div>

  <h2>Состав сети</h2>
  <div class="cards">
{cards}
  </div>
  <p style="color:var(--dim);font-size:13px;margin-top:32px">Живая телеметрия, карта лидара и управление — в
  <a href="/console/">пульте</a>. Подробный мониторинг плат — на странице
  <a href="/nodes/">«Узлы»</a>.</p>
</div>"""
    return page(site, "Дашборд", body, "/dashboard/",
                crumb='<a href="/">Проект</a> / Дашборд')


def render_nodes(site):
    rows = "\n".join(
        f'      <tr><td>{esc(n["name"])}</td><td>{esc(n["ip"])}</td>'
        f'<td>{esc(n["role"])}</td><td>{esc(n["state"])}</td></tr>'
        for n in site["nodes"])
    body = f"""<div>
  {status_banner(site)}
  <h1>Одноплатники</h1>
  <p style="color:var(--dim);max-width:820px">Живой статус пяти Orange Pi 3 LTS и Tinker Board 2
  через WireGuard-сеть 10.77.0.0/24. На каждом узле работает агент <code>node-status</code>
  (HTTP/JSON на WG-адресе, порт 9101); пульт опрашивает их раз в 10 секунд.</p>
  <p class="live-status" id="fleet-status">обновление каждые 5 секунд</p>
  <div class="cards" id="fleet">
    <div class="card"><p class="muted">загрузка…</p></div>
  </div>

  <h2>Состав сети</h2>
  <table>
    <thead><tr><th>Узел</th><th>IP</th><th>Роль</th><th>Статус</th></tr></thead>
    <tbody>
{rows}
    </tbody>
  </table>

  <h2>Что показывает мониторинг</h2>
  <ul>
    <li>CPU: температура SoC (<code>cpu_temp_c</code>) и load average;</li>
    <li>RAM: занято МБ и процент (<code>mem_used_mb</code>, <code>mem_used_pct</code>);</li>
    <li>диск: занято ГБ и процент корневой ФС;</li>
    <li>uptime и ядро — чтобы видеть перезагрузки и обновления.</li>
  </ul>
</div>"""
    return page(site, "Узлы", body, "/nodes/",
                crumb='<a href="/">Проект</a> / Узлы')


def render_kb_page(site, docs_dir, out_dir, slug, title, descr):
    md = docs_dir / f"{slug}.md"
    if not md.exists():
        sys.exit(f"нет файла {md} для страницы «{title}»")
    body = f"""<article>
{render_markdown(md)}
</article>"""
    out = out_dir / "kb" / f"{slug}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, title, body, "/kb/", sub=slug,
                        crumb=f'<a href="/">Проект</a> / <a href="/kb/">База знаний</a> / {esc(title)}'),
                   encoding="utf-8")
    print(f"  {out}")


def render_kb_index(site, out_dir):
    cards = "\n".join(
        f'<a href="/kb/{esc(p["slug"])}.html">{esc(p["title"])}'
        f'<small>{esc(p["descr"])}</small></a>' for p in site["kb"])
    body = f"""<article>
<h1>База знаний</h1>
<div class="grid">
{cards}
</div>
</article>"""
    out = out_dir / "kb" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, "База знаний", body, "/kb/",
                        crumb='<a href="/">Проект</a> / База знаний'),
                   encoding="utf-8")
    print(f"  {out}")


def render_stages(site, docs_dir, out_dir):
    md = docs_dir / "roadmap.md"
    if not md.exists():
        sys.exit(f"нет файла {md}")
    body = f"""<article>
{status_banner(site)}
{render_markdown(md)}
</article>"""
    out = out_dir / "stages" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site, "Дорожная карта", body, "/stages/",
                        crumb='<a href="/">Проект</a> / Этапы'),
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
