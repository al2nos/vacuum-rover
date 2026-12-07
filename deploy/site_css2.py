"""CSS сайта, часть 2: секции, карточки, статьи, дашборд, адаптив."""

CSS2 = r"""
/* ---------- секции лендинга ---------- */
.section{padding:42px 0;border-top:1px solid var(--line)}
.section-head{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;margin-bottom:22px}
.section-head h2{font-size:23px;margin-top:6px}
.section-head .hint{font-size:12.5px;color:var(--muted);padding-bottom:4px;white-space:nowrap}
.section-head .hint a{color:var(--muted)}
.section-head .hint a:hover{color:var(--ink)}

.quick-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px}
.q-tile{
  position:relative;display:block;padding:17px 17px 18px;overflow:hidden;
  border:1px solid var(--line);border-radius:15px;background:var(--surface);
  color:var(--ink);text-decoration:none;box-shadow:var(--shadow-sm);
  transition:transform .18s,border-color .18s,box-shadow .18s;
}
.q-tile:hover{transform:translateY(-2px);border-color:var(--line-strong);box-shadow:var(--shadow)}
.q-icon{
  width:34px;height:34px;display:grid;place-items:center;border-radius:10px;
  background:var(--surface-2);color:var(--accent);
}
.q-icon svg{width:17px;height:17px}
.q-tile b{display:block;margin-top:14px;font-size:14px;font-weight:600;letter-spacing:-.01em}
.q-tile small{display:block;margin-top:3px;color:var(--muted);font-size:11.8px;line-height:1.5}
.q-arrow{position:absolute;top:15px;right:15px;color:var(--muted);opacity:.5;transition:transform .18s,opacity .18s}
.q-tile:hover .q-arrow{transform:translate(1px,-1px);opacity:1}
.q-arrow svg{width:14px;height:14px}

/* bento */
.bento{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}
.card{
  position:relative;overflow:hidden;padding:22px;border:1px solid var(--line);
  border-radius:var(--radius);background:var(--surface);box-shadow:var(--shadow-sm);
  transition:transform .18s,border-color .18s,box-shadow .18s;
}
.card:hover{transform:translateY(-2px);border-color:var(--line-strong);box-shadow:var(--shadow)}
.card .tag{
  display:inline-flex;align-items:center;height:22px;padding:0 9px;
  border:1px solid var(--line);border-radius:999px;background:var(--surface-2);
  font-size:10px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);
}
.card h3{font-size:17px;margin:12px 0 7px}
.card p{color:var(--muted);font-size:13.2px;line-height:1.62;max-width:40ch}
.card .idx{
  position:absolute;right:16px;bottom:6px;font-family:var(--mono);font-size:46px;
  font-weight:700;letter-spacing:-.07em;line-height:1;color:var(--line);pointer-events:none;
}

/* архитектура */
.arch-list{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);overflow:hidden;box-shadow:var(--shadow-sm)}
.arch-row{
  display:grid;align-items:center;gap:14px;padding:12px 18px;
  grid-template-columns:12px minmax(150px,210px) 108px minmax(0,1fr);
  grid-template-areas:"dot name ip role";
  border-top:1px solid var(--line);font-size:13.2px;
  transition:background .15s;
}
.arch-row:first-child{border-top:none}
.arch-row:hover{background:var(--surface-2)}
.arch-row .a-dot{grid-area:dot;width:7px;height:7px;border-radius:50%;background:var(--muted);opacity:.55}
.arch-row .a-name{grid-area:name;font-weight:600;letter-spacing:-.01em}
.arch-row .a-ip{grid-area:ip;font-family:var(--mono);font-size:11.3px;color:var(--muted)}
.arch-row .a-role{grid-area:role;color:var(--muted);font-size:12.6px;min-width:0}
.arch-row.master .a-dot{background:var(--green);opacity:1;box-shadow:0 0 0 4px rgba(15,138,76,.12)}
.arch-row.hub .a-dot{background:var(--accent);opacity:1;box-shadow:0 0 0 4px var(--glow-1)}
.arch-row.master{background:linear-gradient(90deg,var(--glow-1),transparent 42%)}
.arch-note{display:flex;flex-wrap:wrap;gap:14px;margin-top:12px;font-size:11.5px;color:var(--muted)}
.arch-note span{display:inline-flex;align-items:center;gap:6px}
.arch-note .dot{width:6px;height:6px}
.arch-note .dot.hub{background:var(--accent)}

/* сеть */
.net-grid{display:grid;grid-template-columns:1fr 1fr;gap:11px}
.net-card{display:flex;flex-direction:column}
.net-icon{
  width:38px;height:38px;display:grid;place-items:center;border-radius:11px;
  background:var(--surface-2);color:var(--accent);margin-bottom:14px;
}
.net-icon svg{width:18px;height:18px}
.net-links{display:flex;flex-wrap:wrap;gap:14px;margin-top:auto;padding-top:14px;font-size:13px;font-weight:500}
.net-links a{display:inline-flex;align-items:center;gap:5px;text-decoration:none}
.net-links a:hover{text-decoration:underline}
.net-links svg{width:13px;height:13px;opacity:.7}

/* cta band */
.cta-band{
  display:flex;align-items:center;justify-content:space-between;gap:22px;flex-wrap:wrap;
  margin-top:46px;padding:26px 28px;border:1px solid var(--line);border-radius:20px;
  background:
    radial-gradient(620px 220px at 8% 0%,var(--glow-1),transparent 70%),
    radial-gradient(420px 180px at 100% 100%,var(--glow-2),transparent 70%),
    var(--surface);
  box-shadow:var(--shadow-sm);
}
.cta-band h3{font-size:19px;margin-bottom:4px}
.cta-band p{color:var(--muted);font-size:13px;max-width:52ch}

/* ---------- статьи / база знаний ---------- */
.article-layout{display:grid;grid-template-columns:minmax(0,1fr) 200px;gap:56px;align-items:start}
.article{min-width:0;max-width:790px}
.article-meta{
  display:flex;flex-wrap:wrap;gap:8px 18px;margin-bottom:20px;
  font-family:var(--mono);font-size:10.5px;letter-spacing:.05em;
  text-transform:uppercase;color:var(--muted);
}
.article-meta span{display:inline-flex;align-items:center;gap:6px}
.article-meta .dot{width:5px;height:5px;background:var(--accent);opacity:1}
.article h1{font-size:clamp(28px,3vw,38px);margin-bottom:14px}
.article h2{
  font-size:21px;line-height:1.25;margin:38px 0 12px;padding-top:22px;
  border-top:1px solid var(--line);scroll-margin-top:88px;
}
.article h3{font-size:16px;margin:24px 0 7px;scroll-margin-top:88px}
.article h4{font-size:14px;margin:18px 0 6px;color:var(--ink-2);scroll-margin-top:88px}
.article p,.article li{color:var(--ink-2);font-size:14.8px;line-height:1.72}
.article p{margin:9px 0}
.article ul,.article ol{margin:10px 0;padding-left:21px;display:grid;gap:4px}
.article li::marker{color:var(--muted)}
.article strong{color:var(--ink);font-weight:620}
.article a{color:var(--accent)}
.article hr{border:none;border-top:1px solid var(--line);margin:28px 0}
.article code{
  font-family:var(--mono);font-size:.85em;letter-spacing:0;
  background:var(--surface-2);border:1px solid var(--line);
  border-radius:5px;padding:.09em .36em;color:var(--ink);
}
.article pre{
  position:relative;margin:15px 0;padding:15px 16px;overflow:auto;
  border:1px solid var(--line);border-radius:12px;background:var(--surface);
  font-size:12.3px;line-height:1.62;box-shadow:var(--shadow-sm);
}
.article pre code{background:none;border:none;padding:0;font-size:inherit;color:var(--ink-2)}
.article blockquote{
  margin:15px 0;padding:11px 16px;border-left:2px solid var(--accent);
  border-radius:0 10px 10px 0;background:var(--surface);color:var(--muted);
}
.article blockquote p{color:var(--muted);font-size:14px}
.article blockquote p:first-child{margin-top:0}
.article blockquote p:last-child{margin-bottom:0}
.article img{border-radius:12px;border:1px solid var(--line);margin:14px 0}
.article .table-wrap{overflow-x:auto;margin:15px 0;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
.article table{width:100%;border-collapse:collapse;font-size:13px;min-width:420px}
.article th,.article td{padding:9px 13px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
.article th{
  font-size:9.8px;font-weight:650;letter-spacing:.09em;text-transform:uppercase;
  color:var(--muted);background:var(--surface-2);white-space:nowrap;
}
.article tr:last-child td{border-bottom:none}
.article td code{white-space:nowrap}
.article input[type="checkbox"]{accent-color:var(--accent);margin-right:7px}
.article .copy{
  position:absolute;top:8px;right:8px;height:26px;padding:0 9px;
  border:1px solid var(--line);border-radius:7px;background:var(--bg-soft);
  color:var(--muted);font-family:var(--font);font-size:10.5px;cursor:pointer;
  opacity:0;transition:opacity .15s,color .15s;
}
.article pre:hover .copy,.article .copy:focus{opacity:1}
.article .copy:hover{color:var(--ink)}
.toc{position:sticky;top:88px;max-height:calc(100vh - 120px);overflow-y:auto;font-size:12.2px}
.toc-title{
  font-size:9.8px;font-weight:650;text-transform:uppercase;letter-spacing:.13em;
  color:var(--muted);margin-bottom:10px;
}
.toc a{
  display:block;padding:5px 0 5px 12px;border-left:1px solid var(--line);
  color:var(--muted);text-decoration:none;line-height:1.42;
  transition:color .15s,border-color .15s;
}
.toc a:hover{color:var(--ink)}
.toc a.on{color:var(--ink);border-left-color:var(--accent);font-weight:600}
.toc a.sub{padding-left:22px;font-size:11.6px}
.article-layout.no-toc{grid-template-columns:minmax(0,1fr)}
.article-layout.no-toc .toc{display:none}

/* индекс базы знаний */
.doc-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:28px}
.doc-card{
  display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:13px;align-items:start;
  padding:17px 18px;border:1px solid var(--line);border-radius:14px;
  background:var(--surface);color:var(--ink);text-decoration:none;
  box-shadow:var(--shadow-sm);transition:transform .18s,border-color .18s,box-shadow .18s;
}
.doc-card:hover{transform:translateY(-1px);border-color:var(--line-strong);box-shadow:var(--shadow)}
.doc-num{font-family:var(--mono);font-size:10.5px;color:var(--accent);padding-top:2px;letter-spacing:.05em}
.doc-card b{display:block;font-size:14px;font-weight:600;letter-spacing:-.01em}
.doc-card small{display:block;margin-top:3px;color:var(--muted);font-size:12px;line-height:1.5}
.doc-card .arr{color:var(--muted);opacity:.5;padding-top:2px}
.doc-card:hover .arr{opacity:1}
.doc-card .arr svg{width:14px;height:14px}
.doc-card.feature{border-color:color-mix(in srgb,var(--accent) 35%,var(--line));background:linear-gradient(140deg,var(--glow-1),transparent 65%),var(--surface)}
.kb-group{margin-top:36px}
.kb-group-head{
  display:flex;align-items:baseline;justify-content:space-between;gap:8px 18px;
  flex-wrap:wrap;padding-bottom:10px;border-bottom:1px solid var(--line);
}
.kb-group-head h2{font-size:16.5px;margin:0;letter-spacing:-.01em}
.kb-group-head p{font-size:12.2px;color:var(--muted);margin:0}
.kb-group .doc-grid{margin-top:12px}

/* дневник: дата записи — бейдж */
.article.journal h2{display:flex;align-items:baseline;flex-wrap:wrap;gap:7px 12px}
.jr-date{
  font-family:var(--mono);font-size:10.5px;letter-spacing:.05em;font-weight:500;
  padding:3px 8px;border:1px solid var(--line);border-radius:999px;
  background:var(--surface-2);color:var(--accent);white-space:nowrap;
}
.jr-title{font-size:21px;line-height:1.25}

/* ---------- уведомление / статус ---------- */
.notice{
  display:flex;gap:11px;align-items:flex-start;margin:0 0 26px;padding:13px 16px;
  border:1px solid var(--line);border-radius:13px;background:var(--surface);
  font-size:12.8px;color:var(--muted);line-height:1.6;
}
.notice .pulse{margin-top:5px}
.notice b{color:var(--ink-2);font-weight:600}
.notice a{color:var(--ink-2)}

/* ---------- дашборд ---------- */
.stat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:26px 0 6px}
.stat{
  padding:15px 17px;border:1px solid var(--line);border-radius:14px;
  background:var(--surface);box-shadow:var(--shadow-sm);
}
.stat b{display:block;font-size:26px;font-weight:660;letter-spacing:-.045em;line-height:1.05}
.stat span{display:block;margin-top:4px;font-size:10px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.stat.accent{background:linear-gradient(140deg,var(--glow-1),transparent 70%),var(--surface)}
.live-status{
  display:flex;align-items:center;gap:8px;margin:8px 0 16px;
  font-family:var(--mono);font-size:10.6px;letter-spacing:.04em;color:var(--muted);
}
.node-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(295px,1fr));gap:11px}
.node-card{
  padding:17px;border:1px solid var(--line);border-radius:15px;
  background:var(--surface);box-shadow:var(--shadow-sm);min-width:0;
  transition:border-color .18s,box-shadow .18s;
}
.node-card:hover{border-color:var(--line-strong);box-shadow:var(--shadow)}
.node-head{display:flex;align-items:center;gap:8px;min-width:0}
.node-head h3{font-size:13.6px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.node-ip{margin-left:auto;font-family:var(--mono);font-size:10px;color:var(--muted);flex:none}
.node-role{margin-top:3px;color:var(--muted);font-size:11.8px;line-height:1.5;min-height:35px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;margin:11px 0 0}
.metrics div{padding:7px 8px;border-radius:8px;background:var(--surface-2);min-width:0}
.metrics span{display:block;font-size:8.6px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
.metrics b{display:block;margin-top:2px;font-family:var(--mono);font-size:12.2px;font-weight:600;letter-spacing:-.02em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bars{display:grid;gap:5px;margin-top:9px}
.bar{display:grid;grid-template-columns:30px minmax(0,1fr) 34px;align-items:center;gap:7px;font-size:9.6px;color:var(--muted);letter-spacing:.03em}
.bar .track{height:4px;border-radius:4px;background:var(--surface-2);overflow:hidden}
.bar .track i{display:block;height:100%;border-radius:4px;background:var(--green);transition:width .4s}
.bar.warn .track i{background:var(--orange)}
.bar.crit .track i{background:var(--red)}
.bar b{font-family:var(--mono);font-size:10px;font-weight:500;text-align:right;color:var(--ink-2);white-space:nowrap}
.node-foot{
  display:flex;justify-content:space-between;gap:10px;margin-top:11px;padding-top:9px;
  border-top:1px solid var(--line);font-size:10.2px;color:var(--muted);
}
.node-foot span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.node-card .offline-note{display:flex;align-items:center;gap:7px;margin-top:11px;font-size:11.5px;color:var(--muted)}

/* таблицы */
.table-card{border:1px solid var(--line);border-radius:14px;background:var(--surface);overflow:auto;box-shadow:var(--shadow-sm)}
table.data{width:100%;border-collapse:collapse;font-size:12.8px;min-width:640px}
table.data th{
  padding:10px 15px;text-align:left;font-size:9.6px;font-weight:650;
  letter-spacing:.09em;text-transform:uppercase;color:var(--muted);
  background:var(--surface-2);border-bottom:1px solid var(--line);white-space:nowrap;
}
table.data td{padding:10px 15px;border-bottom:1px solid var(--line);vertical-align:top;color:var(--ink-2)}
table.data tr:last-child td{border-bottom:none}
table.data tr:hover td{background:var(--bg-soft)}
table.data td:first-child{font-weight:600;color:var(--ink)}
table.data .mono{font-family:var(--mono);font-size:11.3px;color:var(--muted)}
.state-pill{
  display:inline-flex;align-items:center;gap:5px;padding:2px 8px;border-radius:999px;
  border:1px solid var(--line);background:var(--surface-2);font-size:10.5px;color:var(--ink-2);white-space:nowrap;
}
.state-pill.on{color:var(--green);border-color:color-mix(in srgb,var(--green) 30%,var(--line))}
.state-pill.wait{color:var(--orange);border-color:color-mix(in srgb,var(--orange) 30%,var(--line))}
.state-pill.off{color:var(--muted)}
.small-note{display:block;margin-top:3px;color:var(--muted);font-size:11px;line-height:1.45}
.page-note{margin-top:26px;color:var(--muted);font-size:13px;line-height:1.6;max-width:70ch}

/* инфо-сетка */
.info-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:14px}
.info-card{padding:15px 16px;border:1px solid var(--line);border-radius:13px;background:var(--surface);box-shadow:var(--shadow-sm)}
.info-card b{display:flex;align-items:center;gap:7px;font-size:12.5px;margin-bottom:5px}
.info-card b svg{width:14px;height:14px;color:var(--accent)}
.info-card p{font-size:11.8px;color:var(--muted);line-height:1.55}
.info-card code{font-family:var(--mono);font-size:10.5px}

/* ---------- футер ---------- */
footer{
  display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;
  padding:20px 44px;border-top:1px solid var(--line);
  font-size:12px;color:var(--muted);
}
footer .f-brand{display:flex;align-items:center;gap:8px;font-weight:600;color:var(--ink-2);letter-spacing:-.02em}
footer .f-brand svg{width:20px;height:20px;border-radius:6px}
footer a{color:var(--muted);text-decoration:none}
footer a:hover{color:var(--ink)}
footer .f-links{display:flex;gap:16px;flex-wrap:wrap}

/* ---------- анимации появления ---------- */
.reveal{opacity:0;transform:translateY(12px);transition:opacity .55s ease,transform .55s ease}
.reveal.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation-duration:.001ms!important;animation-iteration-count:1!important;transition-duration:.001ms!important}
  .reveal{opacity:1;transform:none}
  html{scroll-behavior:auto}
}
@media print{.reveal{opacity:1!important;transform:none!important}}

/* ---------- адаптив ---------- */
@media (max-width:1120px){
  .hero{gap:34px;grid-template-columns:minmax(0,1fr) minmax(300px,.8fr)}
  .content{padding:36px 30px 72px}
  .topbar{padding:0 24px}
  .article-layout{grid-template-columns:minmax(0,1fr) 178px;gap:36px}
}
@media (max-width:1040px){
  .quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .bento{grid-template-columns:1fr 1fr}
  .bento .card:last-child{grid-column:1/-1}
  .stat-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .info-grid{grid-template-columns:1fr 1fr}
}
@media (max-width:920px){
  aside{
    transform:translateX(-105%);transition:transform .26s cubic-bezier(.4,0,.2,1);
    width:min(86vw,330px);box-shadow:0 0 60px rgba(0,0,0,.35);
  }
  body.nav-open aside{transform:none}
  .side-close{display:grid;place-items:center}
  .main{margin-left:0}
  .progress{left:0}
  .burger{display:grid}
  .topbar{padding:0 18px;height:60px}
  .content{padding:28px 20px 60px}
  .hero{grid-template-columns:1fr;gap:30px;padding:12px 0 40px}
  .hero h1{max-width:18ch}
  .hero-visual{max-width:520px}
  .hero-stats{gap:26px}
  footer{padding:18px 20px}
  .article-layout{grid-template-columns:1fr}
  .toc{display:none}
  .section{padding:34px 0}
}
@media (max-width:720px){
  .quick-grid,.bento,.net-grid,.doc-grid,.info-grid{grid-template-columns:1fr}
  .bento .card:last-child{grid-column:auto}
  .section-head{flex-direction:column;align-items:flex-start;gap:4px}
  .section-head .hint{padding-bottom:0}
  .stage-chip span:last-child{display:none}
  .stage-chip{padding:0 9px}
  .gh-btn span{display:none}
  .gh-btn{padding:0 10px}
  .hero-stats{gap:20px 28px}
  .cta-band{padding:22px}
  .arch-row{
    grid-template-columns:12px minmax(0,1fr);grid-template-areas:"dot name" ". ip" ". role";
    gap:3px 12px;padding:12px 15px;
  }
  .arch-row .a-ip{font-size:10.8px}
  .arch-row .a-role{font-size:11.8px}
  .stat-grid{grid-template-columns:1fr 1fr}
  .doc-card{padding:15px}
  .topbar{gap:8px}
  .crumbs{font-size:11.5px}
  .article h2{font-size:19px}
}
@media (max-width:480px){
  .content{padding:22px 15px 52px}
  .hero .lead{font-size:15.5px}
  .hero-stats dt{font-size:20px}
  .stat b{font-size:22px}
  .node-grid{grid-template-columns:1fr}
  .crumbs .hide-sm{display:none}
  .crumbs > *:not(:last-child){display:none}
  .metrics{grid-template-columns:1fr 1fr 1fr}
}
"""
