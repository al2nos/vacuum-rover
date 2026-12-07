"""CSS сайта, часть 1: токены, каркас, навигация, hero."""

CSS1 = r"""
/* ============================================================
   vacuum-rover · design system 2026
   ============================================================ */
*,*::before,*::after{box-sizing:border-box}
*{margin:0;padding:0}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:88px}
:root{
  color-scheme:light;
  --font:"Inter","SF Pro Display",-apple-system,BlinkMacSystemFont,"Segoe UI Variable Display","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:"JetBrains Mono","SFMono-Regular",ui-monospace,Consolas,"Liberation Mono",monospace;
  --bg:#f5f5f1; --bg-soft:#fafaf7; --surface:#ffffff; --surface-2:#efefe9;
  --ink:#101216; --ink-2:#3b4049; --muted:#6f747d;
  --line:rgba(16,18,22,.09); --line-strong:rgba(16,18,22,.17);
  --accent:#2f5cff; --accent-2:#7b4dff; --on-accent:#ffffff;
  --green:#0f8a4c; --orange:#a86400; --red:#c0342c;
  --glow-1:rgba(47,92,255,.10); --glow-2:rgba(123,77,255,.08);
  --shadow-sm:0 1px 2px rgba(16,18,22,.06);
  --shadow:0 1px 2px rgba(16,18,22,.05),0 18px 40px -18px rgba(16,18,22,.22);
  --side-w:276px; --radius:18px; --maxw:1180px;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    color-scheme:dark;
    --bg:#07080b; --bg-soft:#0b0d11; --surface:#101318; --surface-2:#171b22;
    --ink:#f2f4f8; --ink-2:#c3c8d2; --muted:#8b93a1;
    --line:rgba(255,255,255,.08); --line-strong:rgba(255,255,255,.17);
    --accent:#7f9dff; --accent-2:#b78cff; --on-accent:#0a0c10;
    --green:#42d17e; --orange:#ffb454; --red:#ff6b63;
    --glow-1:rgba(127,157,255,.13); --glow-2:rgba(183,140,255,.10);
    --shadow-sm:0 1px 2px rgba(0,0,0,.45);
    --shadow:0 1px 2px rgba(0,0,0,.45),0 22px 50px -20px rgba(0,0,0,.8);
  }
}
html[data-theme="dark"]{
  color-scheme:dark;
  --bg:#07080b; --bg-soft:#0b0d11; --surface:#101318; --surface-2:#171b22;
  --ink:#f2f4f8; --ink-2:#c3c8d2; --muted:#8b93a1;
  --line:rgba(255,255,255,.08); --line-strong:rgba(255,255,255,.17);
  --accent:#7f9dff; --accent-2:#b78cff; --on-accent:#0a0c10;
  --green:#42d17e; --orange:#ffb454; --red:#ff6b63;
  --glow-1:rgba(127,157,255,.13); --glow-2:rgba(183,140,255,.10);
  --shadow-sm:0 1px 2px rgba(0,0,0,.45);
  --shadow:0 1px 2px rgba(0,0,0,.45),0 22px 50px -20px rgba(0,0,0,.8);
}
html[data-theme="light"]{color-scheme:light}

body{
  background:var(--bg);color:var(--ink);font-family:var(--font);
  font-size:15px;line-height:1.6;letter-spacing:-.006em;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;
  min-height:100vh;
}
body::before{
  content:"";position:fixed;inset:0;z-index:0;pointer-events:none;
  background:
    radial-gradient(900px 520px at 88% -8%,var(--glow-1),transparent 70%),
    radial-gradient(720px 480px at 12% -4%,var(--glow-2),transparent 72%);
}
::selection{background:var(--glow-1);color:var(--ink)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
a{color:var(--accent);text-underline-offset:3px}
img,svg{display:block;max-width:100%}
button{font:inherit;color:inherit}
.skip{
  position:fixed;left:16px;top:-60px;z-index:100;padding:9px 14px;border-radius:9px;
  background:var(--ink);color:var(--bg);text-decoration:none;font-size:13px;transition:top .2s;
}
.skip:focus{top:12px}

/* ---------- каркас ---------- */
.shell{position:relative;z-index:1}
.main{margin-left:var(--side-w);min-height:100vh;display:flex;flex-direction:column}
.content{flex:1;width:100%;max-width:var(--maxw);margin:0 auto;padding:42px 44px 84px}
.progress{position:fixed;top:0;left:var(--side-w);right:0;height:2px;z-index:70;pointer-events:none}
.progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),var(--accent-2));transition:width .1s linear}

/* ---------- сайдбар ---------- */
aside{
  position:fixed;top:0;left:0;bottom:0;width:var(--side-w);z-index:60;
  display:flex;flex-direction:column;padding:20px 14px 16px;
  background:var(--bg-soft);border-right:1px solid var(--line);
  overflow:hidden;
}
.side-head{display:flex;align-items:center;gap:10px;padding:0 6px 16px}
.brand{
  display:flex;align-items:center;gap:11px;text-decoration:none;color:var(--ink);
  font-size:16.5px;font-weight:680;letter-spacing:-.035em;line-height:1;flex:1;min-width:0;
}
.brand .mark{width:34px;height:34px;border-radius:11px;flex:none;box-shadow:var(--shadow-sm)}
.brand em{font-style:normal;color:var(--accent);font-weight:600;padding:0 .06em}
.side-close{
  display:none;width:32px;height:32px;border-radius:9px;border:1px solid var(--line);
  background:var(--surface);color:var(--ink-2);cursor:pointer;font-size:17px;line-height:1;
}
.nav{display:flex;flex-direction:column;gap:1px;flex:1;overflow-y:auto;overscroll-behavior:contain;padding:2px 2px 12px}
.nav::-webkit-scrollbar{width:6px}
.nav::-webkit-scrollbar-thumb{background:var(--line-strong);border-radius:6px}
.nav-label{
  font-size:10px;font-weight:650;text-transform:uppercase;letter-spacing:.15em;
  color:var(--muted);padding:18px 12px 7px;
}
.nav-label:first-child{padding-top:4px}
.nav-group{
  font-size:9.5px;font-weight:650;text-transform:uppercase;letter-spacing:.13em;
  color:var(--muted);opacity:.75;padding:13px 12px 4px;
}
.nav-link{
  display:flex;align-items:center;gap:10px;padding:8px 12px;border-radius:10px;
  border:1px solid transparent;color:var(--ink-2);text-decoration:none;
  font-size:13.5px;font-weight:500;line-height:1.35;
  transition:background .15s,color .15s,border-color .15s;
}
.nav-link svg{width:17px;height:17px;flex:none;opacity:.7}
.nav-link:hover{background:var(--surface-2);color:var(--ink)}
.nav-link.on{
  background:var(--surface);color:var(--ink);border-color:var(--line);
  box-shadow:var(--shadow-sm);font-weight:600;
}
.nav-link.on svg{color:var(--accent);opacity:1}
.nav-sub{
  display:flex;align-items:baseline;gap:9px;padding:6px 12px 6px 13px;
  border-left:1px solid transparent;border-radius:0 9px 9px 0;
  color:var(--muted);text-decoration:none;font-size:12.8px;line-height:1.4;
  transition:background .15s,color .15s,border-color .15s;
}
.nav-sub .n{font-family:var(--mono);font-size:9.5px;letter-spacing:.04em;opacity:.65;flex:none;min-width:15px}
.nav-sub:hover{color:var(--ink);background:var(--surface-2)}
.nav-sub.on{color:var(--ink);font-weight:600;border-left-color:var(--accent);background:linear-gradient(90deg,var(--glow-1),transparent 80%)}
.nav-sub.on .n{color:var(--accent);opacity:1}
.side-foot{margin-top:auto;padding:12px 2px 0;display:grid;gap:8px}
.cluster-card{
  border:1px solid var(--line);border-radius:13px;background:var(--surface);
  padding:11px 13px;font-size:12.3px;font-weight:600;color:var(--ink-2);
  box-shadow:var(--shadow-sm);line-height:1.45;
}
.cluster-card .row{display:flex;align-items:center;gap:7px}
.cluster-card small{display:block;margin-top:2px;color:var(--muted);font-weight:400;font-size:11.2px}
.side-gh{
  display:flex;align-items:center;justify-content:center;gap:7px;height:34px;
  border:1px solid var(--line);border-radius:10px;background:var(--surface);
  color:var(--ink-2);text-decoration:none;font-size:12px;font-weight:500;
}
.side-gh:hover{color:var(--ink);border-color:var(--line-strong)}
.side-gh svg{width:14px;height:14px;opacity:.75}

/* ---------- топбар ---------- */
.topbar{
  position:sticky;top:0;z-index:40;height:64px;
  display:flex;align-items:center;gap:12px;padding:0 32px;
  border-bottom:1px solid var(--line);
  background:color-mix(in srgb,var(--bg) 84%,transparent);
  -webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px);
}
.burger{
  display:none;width:36px;height:36px;border-radius:10px;border:1px solid var(--line);
  background:var(--surface);color:var(--ink-2);cursor:pointer;place-items:center;
}
.burger svg{width:18px;height:18px}
.crumbs{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--muted);min-width:0}
.crumbs a{color:var(--muted);text-decoration:none;white-space:nowrap}
.crumbs a:hover{color:var(--ink)}
.crumbs span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.crumbs .sep{opacity:.45;flex:none}
.top-actions{margin-left:auto;display:flex;align-items:center;gap:7px;flex:none}
.stage-chip{
  display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 12px;
  border:1px solid var(--line);border-radius:9px;background:var(--surface);
  font-size:11.8px;color:var(--muted);white-space:nowrap;
}
.stage-chip b{color:var(--ink-2);font-weight:600}
.icon-btn{
  width:34px;height:34px;border-radius:9px;border:1px solid var(--line);
  background:var(--surface);color:var(--ink-2);display:grid;place-items:center;
  cursor:pointer;transition:color .15s,border-color .15s;
}
.icon-btn:hover{color:var(--ink);border-color:var(--line-strong)}
.icon-btn svg{width:16px;height:16px}
.gh-btn{
  display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 13px;
  border:1px solid var(--line);border-radius:9px;background:var(--surface);
  color:var(--ink-2);text-decoration:none;font-size:12.3px;font-weight:500;
  transition:color .15s,border-color .15s;
}
.gh-btn:hover{color:var(--ink);border-color:var(--line-strong)}
.gh-btn svg{width:14px;height:14px;opacity:.75}
.overlay{
  position:fixed;inset:0;z-index:55;background:rgba(4,6,10,.45);
  -webkit-backdrop-filter:blur(2px);backdrop-filter:blur(2px);
  opacity:0;pointer-events:none;transition:opacity .2s;
}
body.nav-open .overlay{opacity:1;pointer-events:auto}

/* ---------- типографика ---------- */
h1{font-size:clamp(30px,3.6vw,45px);line-height:1.04;letter-spacing:-.038em;font-weight:680}
h2{letter-spacing:-.022em;font-weight:650}
h3{letter-spacing:-.015em;font-weight:620}
p{color:var(--ink-2)}
.kicker{
  display:flex;align-items:center;gap:9px;margin-bottom:13px;
  font-family:var(--mono);font-size:10.5px;font-weight:500;
  letter-spacing:.14em;text-transform:uppercase;color:var(--accent);
}
.kicker::before{content:"";width:20px;height:1px;background:var(--accent);flex:none}
.page-head{padding:4px 0 8px}
.page-head h1{margin-bottom:13px}
.page-head .lede{color:var(--muted);font-size:15px;line-height:1.68;max-width:72ch}
.page-head .lede a{color:var(--ink-2)}

/* ---------- кнопки и чипы ---------- */
.btn{
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
  height:40px;padding:0 18px;border-radius:10px;border:1px solid transparent;
  font-size:13.5px;font-weight:600;text-decoration:none;white-space:nowrap;
  transition:transform .15s,opacity .15s,border-color .15s,background .15s;
}
.btn:hover{transform:translateY(-1px)}
.btn svg{width:15px;height:15px;flex:none}
.btn.primary{background:var(--ink);color:var(--bg);box-shadow:var(--shadow-sm)}
.btn.primary:hover{opacity:.9}
.btn.ghost{background:var(--surface);border-color:var(--line);color:var(--ink)}
.btn.ghost:hover{border-color:var(--line-strong)}
.cta-row{display:flex;flex-wrap:wrap;gap:9px;align-items:center}
.chip{
  display:inline-flex;align-items:center;gap:5px;padding:3px 9px;
  border:1px solid var(--line);border-radius:999px;background:var(--surface);
  font-family:var(--mono);font-size:10.3px;color:var(--muted);line-height:1.55;
}
.pulse{position:relative;display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);flex:none}
.pulse::after{
  content:"";position:absolute;inset:-4px;border-radius:50%;
  border:1px solid var(--green);opacity:0;animation:ping 2.6s ease-out infinite;
}
@keyframes ping{0%{transform:scale(.55);opacity:.7}70%,100%{transform:scale(1.55);opacity:0}}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);flex:none}
.dot.wait{background:var(--orange)}
.dot.off{background:var(--muted);opacity:.55}
.dot.bad{background:var(--red)}

/* ---------- hero ---------- */
.hero{
  display:grid;grid-template-columns:minmax(0,1.12fr) minmax(330px,.88fr);
  gap:52px;align-items:center;padding:22px 0 54px;
}
.eyebrow{
  display:inline-flex;align-items:center;gap:8px;margin-bottom:22px;
  padding:5px 12px 5px 9px;border:1px solid var(--line);border-radius:999px;
  background:var(--surface);color:var(--ink-2);text-decoration:none;
  font-size:12px;box-shadow:var(--shadow-sm);transition:border-color .15s;
}
.eyebrow:hover{border-color:var(--line-strong)}
.eyebrow b{font-weight:600}
.eyebrow .arr{color:var(--muted);font-size:13px}
.hero h1{margin-bottom:20px;max-width:15ch}
.hero h1 .hl{
  background:linear-gradient(100deg,var(--accent) 10%,var(--accent-2) 90%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}
.hero .lead{color:var(--muted);font-size:16.5px;line-height:1.66;max-width:56ch;margin-bottom:26px}
.hero-stats{
  display:flex;gap:34px;margin-top:34px;padding-top:22px;
  border-top:1px solid var(--line);flex-wrap:wrap;
}
.hero-stats div{min-width:0}
.hero-stats dt{font-size:23px;font-weight:660;letter-spacing:-.035em;line-height:1.1}
.hero-stats dd{margin-top:3px;font-size:11.5px;color:var(--muted);letter-spacing:.01em}

/* радар в hero */
.hero-visual{position:relative;min-width:0}
.hero-visual::before{
  content:"";position:absolute;inset:-18% -12%;z-index:-1;
  background:radial-gradient(closest-side,var(--glow-1),transparent 75%);
}
.viz-card{
  position:relative;border:1px solid var(--line);border-radius:24px;
  background:linear-gradient(160deg,var(--surface),var(--surface-2));
  padding:14px;box-shadow:var(--shadow);overflow:hidden;
}
.viz-top{
  display:flex;align-items:center;gap:8px;padding:3px 4px 12px;
  font-family:var(--mono);font-size:10px;letter-spacing:.07em;
  text-transform:uppercase;color:var(--muted);
}
.viz-top .viz-ip{margin-left:auto;color:var(--ink-2)}
.radar{
  position:relative;aspect-ratio:1.08/1;border-radius:17px;overflow:hidden;
  border:1px solid var(--line);
  background:radial-gradient(circle at 50% 50%,var(--surface-2),var(--bg-soft));
}
.radar::before{
  content:"";position:absolute;inset:0;
  background:repeating-radial-gradient(circle at 50% 50%,transparent 0 20%,var(--line) 20% 20.6%);
}
.radar::after{
  content:"";position:absolute;inset:0;opacity:.9;
  background:
    linear-gradient(var(--line),var(--line)) center/1px 100% no-repeat,
    linear-gradient(var(--line),var(--line)) center/100% 1px no-repeat;
}
.radar-sweep{
  position:absolute;inset:-2px;border-radius:50%;
  background:conic-gradient(from 0deg at 50% 50%,transparent 0 74%,var(--glow-1) 90%,transparent 100%);
  animation:sweep 7s linear infinite;
}
@keyframes sweep{to{transform:rotate(360deg)}}
.radar-dot{
  position:absolute;width:6px;height:6px;border-radius:50%;background:var(--accent);
  box-shadow:0 0 0 4px var(--glow-1);animation:blink 3.4s ease-in-out infinite;
}
.radar-dot.g{background:var(--green);box-shadow:0 0 0 4px rgba(15,138,76,.12)}
.radar-dot.v{background:var(--accent-2);box-shadow:0 0 0 4px var(--glow-2)}
.radar-dot.d1{left:63%;top:28%}
.radar-dot.d2{left:29%;top:62%;animation-delay:.7s}
.radar-dot.d3{left:72%;top:67%;animation-delay:1.4s}
.radar-dot.d4{left:43%;top:20%;animation-delay:2s}
@keyframes blink{0%,100%{opacity:.35}50%{opacity:1}}
.radar-core{
  position:absolute;left:50%;top:50%;width:38px;height:38px;transform:translate(-50%,-50%);
  display:grid;place-items:center;border-radius:50%;
  border:1px solid var(--line-strong);background:var(--surface);box-shadow:var(--shadow-sm);
}
.radar-core i{width:9px;height:9px;border-radius:50%;background:var(--green);box-shadow:0 0 0 4px rgba(15,138,76,.15)}
.viz-foot{display:flex;flex-wrap:wrap;gap:5px;padding:12px 2px 0}
"""
