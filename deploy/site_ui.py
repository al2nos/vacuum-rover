"""Инлайн-ресурсы сайта: иконки, логотип, favicon, тема, клиентский JS."""

import urllib.parse

ICONS = {
    "project": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
    "dashboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 13h4l2.5-8 4.5 14 2.5-6H21"/></svg>',
    "nodes": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2.5"/><rect x="10" y="10" width="4" height="4" rx="1"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg>',
    "stages": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 21V4"/><path d="M5 5h13l-2.2 3.5L18 12H5"/></svg>',
    "console": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="4"/><path d="M6 12h4M8 10v4"/><circle cx="16" cy="10.5" r="1"/><circle cx="18.5" cy="13" r="1"/></svg>',
    "kb": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5V5.5Z"/><path d="M4 18.5A2.5 2.5 0 0 1 6.5 16H20"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M8 7h9v9"/></svg>',
    "chevron": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 .8a11.2 11.2 0 0 0-3.54 21.82c.56.1.77-.24.77-.54v-2.05c-3.12.68-3.78-1.32-3.78-1.32-.51-1.3-1.25-1.65-1.25-1.65-1.02-.7.08-.68.08-.68 1.13.08 1.72 1.16 1.72 1.16 1 1.72 2.63 1.22 3.27.93.1-.72.39-1.22.71-1.5-2.49-.28-5.11-1.24-5.11-5.54 0-1.22.44-2.22 1.16-3-.12-.28-.5-1.42.11-2.96 0 0 .94-.3 3.08 1.15a10.7 10.7 0 0 1 5.6 0c2.14-1.45 3.08-1.15 3.08-1.15.61 1.54.23 2.68.11 2.96.72.78 1.16 1.78 1.16 3 0 4.31-2.63 5.26-5.13 5.53.4.35.76 1.03.76 2.08v3.08c0 .3.2.65.78.54A11.2 11.2 0 0 0 12 .8Z"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.4 3.8 5.5 3.8 9S14.5 18.6 12 21c-2.5-2.4-3.8-5.5-3.8-9S9.5 5.4 12 3Z"/></svg>',
    "server": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M7 7.5h.01M7 16.5h.01"/></svg>',
    "cpu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="7" width="10" height="10" rx="2"/><path d="M10 10h4v4h-4zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg>',
    "ram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="10" rx="2"/><path d="M6 17v3M10 17v3M14 17v3M18 17v3M6 10v4M10 10v4M14 10v4M18 10v4"/></svg>',
    "disk": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.2M12 19.8V22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2 12h2.2M19.8 12H22M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 14.2A8.6 8.6 0 0 1 9.8 3.5 8.9 8.9 0 1 0 20.5 14.2Z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
}

LOGO = """<svg class="mark" viewBox="0 0 40 40" role="img" aria-label="vacuum-rover">
<defs><linearGradient id="vrlg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f5cff"/><stop offset="1" stop-color="#7b4dff"/></linearGradient></defs>
<rect width="40" height="40" rx="12" fill="url(#vrlg)"/>
<g fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1"><circle cx="20" cy="20" r="12.5"/><circle cx="20" cy="20" r="7"/></g>
<path d="M20 20 30.8 10.2" stroke="#fff" stroke-opacity=".9" stroke-width="1.6" stroke-linecap="round"/>
<circle cx="20" cy="20" r="3.1" fill="#fff"/><circle cx="30.8" cy="10.2" r="1.7" fill="#fff"/>
</svg>"""

_FAVICON_SVG = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
                "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
                "<stop offset='0' stop-color='#2f5cff'/><stop offset='1' stop-color='#7b4dff'/>"
                "</linearGradient></defs><rect width='32' height='32' rx='9' fill='url(#g)'/>"
                "<circle cx='16' cy='16' r='9' fill='none' stroke='white' stroke-opacity='.55'/>"
                "<circle cx='16' cy='16' r='3' fill='white'/></svg>")
FAVICON = "data:image/svg+xml," + urllib.parse.quote(_FAVICON_SVG)

HEAD_JS = """<script>
(function(){try{var t=localStorage.getItem('vr-theme');if(t==='dark'||t==='light'){document.documentElement.dataset.theme=t}}catch(e){}})();
</script>"""

BODY_JS = r"""
<script>
(function(){
  "use strict";
  var root = document.documentElement;
  var SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.2M12 19.8V22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2 12h2.2M19.8 12H22M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6"/></svg>';
  var MOON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 14.2A8.6 8.6 0 0 1 9.8 3.5 8.9 8.9 0 1 0 20.5 14.2Z"/></svg>';
  function effective(){
    var t = root.dataset.theme;
    if (t === 'dark' || t === 'light') return t;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function paintTheme(){
    var btn = document.getElementById('themeBtn');
    if (!btn) return;
    var dark = effective() === 'dark';
    btn.innerHTML = dark ? SUN : MOON;
    btn.setAttribute('aria-label', dark ? 'Включить светлую тему' : 'Включить тёмную тему');
    btn.title = dark ? 'Светлая тема' : 'Тёмная тема';
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = dark ? '#07080b' : '#f5f5f1';
  }
  paintTheme();
  var themeBtn = document.getElementById('themeBtn');
  if (themeBtn) themeBtn.addEventListener('click', function(){
    var next = effective() === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('vr-theme', next); } catch(e) {}
    paintTheme();
  });
  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onChange = function(){ if (!root.dataset.theme) paintTheme(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }

  /* ----- мобильное меню ----- */
  function closeNav(){ document.body.classList.remove('nav-open'); }
  var burger = document.querySelector('.burger');
  if (burger) burger.addEventListener('click', function(){ document.body.classList.add('nav-open'); });
  var sideClose = document.querySelector('.side-close');
  if (sideClose) sideClose.addEventListener('click', closeNav);
  var overlay = document.querySelector('.overlay');
  if (overlay) overlay.addEventListener('click', closeNav);
  Array.prototype.forEach.call(document.querySelectorAll('aside a'), function(a){
    a.addEventListener('click', closeNav);
  });
  document.addEventListener('keydown', function(e){ if (e.key === 'Escape') closeNav(); });

  /* ----- живой статус флота ----- */
  function esc(s){
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
    });
  }
  function num(v, suffix){
    return (typeof v === 'number' && isFinite(v)) ? v + (suffix || '') : '—';
  }
  function uptime(s){
    if (typeof s !== 'number' || !isFinite(s)) return '—';
    var d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
    if (d) return d + 'д ' + h + 'ч';
    if (h) return h + 'ч ' + m + 'м';
    return m + 'м';
  }
  function bar(label, v){
    if (typeof v !== 'number' || !isFinite(v)) return '';
    var p = Math.max(0, Math.min(100, v));
    var cls = p > 90 ? 'crit' : p > 75 ? 'warn' : '';
    return '<div class="bar ' + cls + '"><span>' + label + '</span>' +
           '<div class="track"><i style="width:' + p + '%"></i></div>' +
           '<b>' + Math.round(p) + '%</b></div>';
  }
  function nodeCard(h){
    var on = !!h.online;
    var html = '<article class="node-card">' +
      '<div class="node-head"><span class="dot' + (on ? '' : ' bad') + '"></span>' +
      '<h3>' + esc(h.name) + '</h3><span class="node-ip">' + esc(h.ip) + '</span></div>' +
      '<p class="node-role">' + esc(h.role) + '</p>';
    if (on) {
      html += '<div class="metrics">' +
        '<div><span>CPU</span><b>' + num(h.cpu_temp_c, '°C') + '</b></div>' +
        '<div><span>load</span><b>' + num(h.load1) + '</b></div>' +
        '<div><span>uptime</span><b>' + uptime(h.uptime_s) + '</b></div>' +
        '</div><div class="bars">' + bar('RAM', h.mem_used_pct) + bar('диск', h.disk_used_pct) + '</div>';
    } else {
      html += '<div class="offline-note"><span class="dot bad"></span>офлайн · ' +
              esc(h.error || 'нет ответа') + '</div>';
    }
    html += '<div class="node-foot"><span>' + esc(h.board || '—') + '</span>' +
            '<span>' + esc(h.kernel || '') + '</span></div></article>';
    return html;
  }
  var fleet = document.getElementById('fleet');
  if (fleet) {
    var refresh = function(){
      fetch('/console/api/hosts', {cache: 'no-store'}).then(function(res){
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      }).then(function(hosts){
        fleet.innerHTML = hosts.map(nodeCard).join('');
        var st = document.getElementById('fleet-status');
        if (st) {
          var online = hosts.filter(function(h){ return h.online; }).length;
          st.textContent = online + '/' + hosts.length + ' онлайн · обновлено ' +
            new Date().toLocaleTimeString('ru-RU');
        }
      }).catch(function(e){
        fleet.innerHTML = '<article class="node-card"><p class="node-role" style="min-height:0">' +
          'нет связи с пультом: ' + esc(e.message) + '</p></article>';
      });
    };
    refresh();
    setInterval(refresh, 5000);
  }

  /* ----- оглавление статьи ----- */
  var article = document.querySelector('.article');
  var toc = document.getElementById('toc');
  if (article && toc) {
    var heads = Array.prototype.filter.call(article.querySelectorAll('h2,h3'), function(h){ return h.id; });
    if (heads.length >= 2) {
      toc.innerHTML = '<div class="toc-title">На этой странице</div>' + heads.map(function(h){
        var txt = h.textContent.trim();
        if (/^\d{4}-\d{2}-\d{2}\s/.test(txt)) txt = txt.slice(0, 10) + ' · ' + txt.slice(11);
        return '<a class="' + (h.tagName === 'H3' ? 'sub' : '') + '" href="#' + h.id + '">' +
               esc(txt) + '</a>';
      }).join('');
      var links = Array.prototype.slice.call(toc.querySelectorAll('a'));
      if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function(entries){
          entries.forEach(function(e){
            if (!e.isIntersecting) return;
            links.forEach(function(l){
              l.classList.toggle('on', l.getAttribute('href') === '#' + e.target.id);
            });
          });
        }, {rootMargin: '-15% 0px -72% 0px'});
        heads.forEach(function(h){ io.observe(h); });
      }
    } else {
      var layout = toc.closest('.article-layout');
      if (layout) layout.classList.add('no-toc');
    }
  }

  /* ----- прогресс чтения ----- */
  var progress = document.querySelector('.progress i');
  if (progress && article) {
    var update = function(){
      var r = article.getBoundingClientRect();
      var total = Math.max(1, r.height - window.innerHeight * 0.55);
      var p = Math.min(1, Math.max(0, (-r.top + 90) / total));
      progress.style.width = (p * 100).toFixed(1) + '%';
    };
    window.addEventListener('scroll', update, {passive: true});
    window.addEventListener('resize', update);
    update();
  }

  /* ----- таблицы и копирование кода ----- */
  Array.prototype.forEach.call(document.querySelectorAll('.article table'), function(t){
    if (t.parentNode && t.parentNode.classList && t.parentNode.classList.contains('table-wrap')) return;
    var w = document.createElement('div');
    w.className = 'table-wrap';
    t.parentNode.insertBefore(w, t);
    w.appendChild(t);
  });
  Array.prototype.forEach.call(document.querySelectorAll('.article pre'), function(pre){
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy';
    btn.textContent = 'Копировать';
    btn.addEventListener('click', function(){
      var code = pre.querySelector('code');
      var text = (code ? code.innerText : pre.innerText) || '';
      var done = function(){
        btn.textContent = 'Скопировано';
        setTimeout(function(){ btn.textContent = 'Копировать'; }, 1500);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function(){});
      } else {
        var ta = document.createElement('textarea');
        ta.value = text; document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); done(); } catch(e) {}
        document.body.removeChild(ta);
      }
    });
    pre.appendChild(btn);
  });

  /* ----- появление секций ----- */
  var revealEls = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));
  if (revealEls.length) {
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduce && 'IntersectionObserver' in window) {
      revealEls.forEach(function(el){ el.classList.add('reveal'); });
      var rio = new IntersectionObserver(function(entries){
        entries.forEach(function(e){
          if (e.isIntersecting) { e.target.classList.add('in'); rio.unobserve(e.target); }
        });
      }, {rootMargin: '0px 0px -8% 0px'});
      revealEls.forEach(function(el){ rio.observe(el); });
      /* страховка: контент не должен остаться скрытым, если observer не сработал */
      setTimeout(function(){
        revealEls.forEach(function(el){ el.classList.add('in'); });
      }, 1800);
    }
  }
})();
</script>
"""
