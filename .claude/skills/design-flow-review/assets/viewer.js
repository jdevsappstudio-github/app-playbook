/* design-flow-review viewer. Data comes from #fv-data (built by scripts/build_viewer.py).
   Mockups render in shadow roots with the design doc's CSS; layout by dagre (CDN) with a simple fallback. */
(function () {
  'use strict';
  const D = JSON.parse(document.getElementById('fv-data').textContent);
  const S = D.screens;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const store = {
    get(k, d) { try { const v = localStorage.getItem('fv.' + D.title + '.' + k); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('fv.' + D.title + '.' + k, v); } catch (e) { /* private mode */ } },
  };
  const st = { view: 'flows', flow: null, group: 'all', sstage: 'all', mode: store.get('mode', 'phones'), dir: store.get('dir', 'LR'),
    sel: null, q: '', tx: 0, ty: 0, k: 1, spec: null, layout: null, collapsed: new Set(JSON.parse(store.get('collapsed', '[]'))) };

  // ───────── data ─────────
  const GROUPS = D.groups;
  const FLOWS = D.flows.slice().sort((a, b) => GROUPS.indexOf(a.group) - GROUPS.indexOf(b.group));
  const FLOW = Object.fromEntries(FLOWS.map((f) => [f.id, f]));
  const ALL = [];
  FLOWS.forEach((f) => f.edges.forEach((e) => ALL.push({ a: e[0], lbl: e[1], b: e[2], prop: e[3], flow: f })));
  const inFlows = {};
  ALL.forEach((e) => [e.a, e.b].forEach((r) => { (inFlows[r] = inFlows[r] || new Set()).add(e.flow.id); }));
  const SEC = Object.fromEntries(D.sections.map((s) => [s.id, s]));
  const STAGE_I = Object.fromEntries(D.stages.map((s, i) => [s, i]));
  const altN = (stage) => Math.min(3, STAGE_I[stage] || 0); // 0 = main stage, 1..3 = other stages (colours)

  function kind(raw) {
    if (raw.startsWith('SYS:')) return 'sys';
    if (raw.startsWith('NEW:')) return 'new';
    if (raw.startsWith('END:')) return 'end';
    if (S[raw]) return S[raw].st === D.main ? 'scr' : 'alt' + altN(S[raw].st);
    if (/^[A-Z][A-Z0-9_]*$/.test(raw)) return /^(MISSED|LAPSED|EXPIRED|FAILED|ERROR|REFUNDED|BLOCK|CANT|DENIED|REJECT)/.test(raw) ? 'bad' : 'state';
    return 'unknown';
  }
  const kindLabel = (k, raw) => ({ scr: 'Screen', sys: 'System / outside the app', new: 'Not designed yet', end: 'End (the flow stops here on purpose)', state: 'State', bad: 'State (problem)',
    unknown: 'Unknown id (typo or missing screen)' }[k] || ((S[raw] && S[raw].st) || 'other') + ' screen');
  function titleOf(raw, titles) {
    return (titles && titles[raw]) || (S[raw] && S[raw].t) || raw.replace(/^(SYS|NEW|END):/, '').replace(/[-_]/g, ' ');
  }

  // ───────── sandboxed mockups ─────────
  let SHEET;
  function sheet() {
    if (SHEET !== undefined) return SHEET;
    try { SHEET = new CSSStyleSheet(); SHEET.replaceSync(D.css + HOST_FIX); } catch (e) { SHEET = null; }
    return SHEET;
  }
  const HOST_FIX = '\n:host{display:inline-block!important;position:relative!important;margin:0!important;padding:0!important;width:auto!important;height:auto!important;'
    + 'min-width:0!important;min-height:0!important;max-width:none!important;background:transparent!important;overflow:visible!important;transform:none!important}';
  const LINKS = D.cssLinks.map((h) => `<link rel="stylesheet" href="${esc(h)}">`).join('');
  function mount(host, raw) {
    const s = S[raw];
    let inner = s.html;
    (s.wrap || []).slice().reverse().forEach(([tag, cls]) => { inner = `<${tag}${cls ? ` class="${esc(cls)}"` : ''} style="display:contents">${inner}</${tag}>`; });
    const root = host.attachShadow({ mode: 'open' });
    const sh = sheet();
    if (sh) root.adoptedStyleSheets = [sh];
    root.innerHTML = LINKS + (sh ? '' : `<style>${D.css}${HOST_FIX}</style>`) + inner;
  }
  function mockup(raw, cls) {
    const host = document.createElement('div');
    host.className = 'fv-mock ' + (cls || '');
    mount(host, raw);
    return host;
  }

  // ───────── specs ─────────
  function flowSpec(f) {
    const nodes = [];
    f.edges.forEach((e) => [e[0], e[2]].forEach((r) => { if (!nodes.includes(r)) nodes.push(r); }));
    return { key: 'flow:' + f.id, title: f.title, sub: f.group, nodes, titles: f.titles,
      edges: f.edges.map((e) => ({ a: e[0], lbl: e[1], b: e[2], prop: e[3] })), boxes: !nodes.some((r) => S[r]) };
  }
  function neighbourSpec(raw) {
    const seen = new Set(), edges = [], titles = {};
    ALL.filter((e) => e.a === raw || e.b === raw).forEach((e) => {
      const key = e.a + '|' + e.b + '|' + e.lbl;
      if (seen.has(key)) return;
      seen.add(key);
      edges.push({ a: e.a, lbl: e.lbl, b: e.b, prop: e.prop });
      [e.a, e.b].forEach((r) => { if (!titles[r] && e.flow.titles[r]) titles[r] = e.flow.titles[r]; });
    });
    const nodes = [raw];
    edges.forEach((e) => [e.a, e.b].forEach((r) => { if (!nodes.includes(r)) nodes.push(r); }));
    return { key: 'around:' + raw, title: 'Around: ' + titleOf(raw, titles), sub: edges.length ? 'Every arrow into and out of it, from all flows' : 'No flow uses it yet',
      nodes, titles, edges, boxes: false, focus: raw };
  }

  // ───────── canvas ─────────
  const world = $('fv-world'), canvas = $('fv-canvas');
  const mctx = document.createElement('canvas').getContext('2d');
  function textW(t) { mctx.font = '700 22px system-ui, "Segoe UI", sans-serif'; return mctx.measureText(t).width; }

  function render(spec, keepView) {
    st.spec = spec;
    world.innerHTML = '';
    const phones = st.mode === 'phones' && !spec.boxes;
    const els = {};
    spec.nodes.forEach((raw) => {
      const k = kind(raw), t = titleOf(raw, spec.titles);
      const div = document.createElement('div');
      div.className = 'fv-node ' + k;
      div.dataset.raw = raw;
      if (phones && S[raw]) {
        div.innerHTML = `<div class="fv-ntitle">${esc(t)}<small>${esc(raw)}${k !== 'scr' ? ' · ' + esc(S[raw].st) : ''}</small></div>`;
        div.appendChild(mockup(raw));
      } else {
        const sub = S[raw] ? raw + (k !== 'scr' ? ' · ' + S[raw].st : '') : kindLabel(k, raw);
        div.innerHTML = `<div class="fv-card ${k}"><b>${esc(t)}</b><small>${esc(sub)}</small></div>`;
      }
      world.appendChild(div);
      els[raw] = div;
    });
    const sizes = Object.fromEntries(spec.nodes.map((r) => [r, { w: els[r].offsetWidth || 300, h: els[r].offsetHeight || 100 }]));
    const L = window.dagre ? dagreLayout(spec, sizes, phones) : fallbackLayout(spec, sizes);
    st.layout = L;
    spec.nodes.forEach((r) => { const q = L.nodes[r]; els[r].style.left = (q.x - sizes[r].w / 2) + 'px'; els[r].style.top = (q.y - sizes[r].h / 2) + 'px'; });
    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'fv-edges');
    svg.setAttribute('width', L.w);
    svg.setAttribute('height', L.h);
    svg.innerHTML = '<defs><marker id="fv-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#5B6B80"/></marker>'
      + '<marker id="fv-ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#7AB8FF"/></marker></defs>';
    world.insertBefore(svg, world.firstChild);
    L.edges.forEach((le, i) => {
      const e = spec.edges[i];
      if (!le || !le.points || le.points.length < 2) return;
      const p = document.createElementNS(NS, 'path');
      p.setAttribute('d', pathD(le.points));
      p.setAttribute('marker-end', 'url(#fv-a)');
      if (e.prop) p.classList.add('prop');
      p.dataset.a = e.a; p.dataset.b = e.b;
      svg.appendChild(p);
      if (e.lbl) {
        const l = document.createElement('div');
        l.className = 'fv-elbl';
        l.textContent = e.lbl;
        l.dataset.a = e.a; l.dataset.b = e.b;
        l.style.left = le.lx + 'px'; l.style.top = le.ly + 'px';
        world.appendChild(l);
      }
    });
    $('fv-flowtitle').innerHTML = esc(spec.title) + `<small>${esc(spec.sub)} · ${spec.nodes.length} boxes · ${spec.edges.length} arrows</small>`;
    $('fv-mode').textContent = st.mode === 'phones' ? 'Boxes' : 'Mockups';
    $('fv-mode').disabled = !!spec.boxes;
    $('fv-dir').textContent = st.dir === 'TB' ? '→ Left-right' : '↓ Top-down';
    legend(spec);
    if (!keepView) fit(); else apply();
    if (st.sel && els[st.sel]) highlight(st.sel); else if (spec.focus) select(spec.focus, true);
  }
  function legend(spec) {
    const ks = [...new Set(spec.nodes.map(kind))];
    const lab = { scr: 'screen', sys: 'system', new: 'not designed yet', end: 'end', state: 'state', bad: 'bad state', unknown: 'unknown id' };
    const alt = (k) => { const stg = D.stages[+k.slice(3)] || 'other'; return stg + ' screen'; };
    $('fv-legend').innerHTML = ks.map((k) => `<span class="l-${k}">${esc(lab[k] || alt(k))}</span>`).join('')
      + (spec.edges.some((e) => e.prop) ? '<span class="l-prop">- - proposal</span>' : '');
  }
  function dagreLayout(spec, sizes, phones) {
    const g = new dagre.graphlib.Graph({ multigraph: true });
    g.setGraph({ rankdir: st.dir, nodesep: phones ? 90 : 50, ranksep: phones ? 170 : 100, edgesep: 40, marginx: 80, marginy: 80 });
    spec.nodes.forEach((r) => g.setNode(r, { width: sizes[r].w, height: sizes[r].h }));
    spec.edges.forEach((e, i) => g.setEdge(e.a, e.b, { label: e.lbl, width: e.lbl ? textW(e.lbl) + 34 : 0, height: e.lbl ? 46 : 0, labelpos: 'c' }, 'e' + i));
    dagre.layout(g);
    const nodes = {};
    spec.nodes.forEach((r) => { const n = g.node(r); nodes[r] = { x: n.x, y: n.y }; });
    const edges = spec.edges.map((e, i) => { const ed = g.edge({ v: e.a, w: e.b, name: 'e' + i }); return ed && { points: ed.points, lx: ed.x, ly: ed.y }; });
    return { nodes, edges, w: g.graph().width, h: g.graph().height };
  }
  function fallbackLayout(spec, sizes) { // offline: columns by distance from the first box
    const lvl = {}, q = [spec.nodes[0]];
    lvl[spec.nodes[0]] = 0;
    while (q.length) { const r = q.shift(); spec.edges.filter((e) => e.a === r && lvl[e.b] == null).forEach((e) => { lvl[e.b] = lvl[r] + 1; q.push(e.b); }); }
    spec.nodes.forEach((r) => { if (lvl[r] == null) lvl[r] = 0; });
    const nodes = {};
    let x = 80, w = 0, h = 0;
    [...new Set(Object.values(lvl))].sort((a, b) => a - b).forEach((c) => {
      let y = 80, cw = 0;
      spec.nodes.filter((r) => lvl[r] === c).forEach((r) => { nodes[r] = { x: x + sizes[r].w / 2, y: y + sizes[r].h / 2 }; y += sizes[r].h + 80; cw = Math.max(cw, sizes[r].w); });
      x += cw + 220; h = Math.max(h, y); w = x;
    });
    const edges = spec.edges.map((e) => { const a = nodes[e.a], b = nodes[e.b]; return { points: [a, b], lx: (a.x + b.x) / 2, ly: (a.y + b.y) / 2 }; });
    return { nodes, edges, w, h };
  }
  function pathD(pts) {
    let d = `M${pts[0].x},${pts[0].y}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      d += ` C${p1.x + (p2.x - p0.x) / 6},${p1.y + (p2.y - p0.y) / 6} ${p2.x - (p3.x - p1.x) / 6},${p2.y - (p3.y - p1.y) / 6} ${p2.x},${p2.y}`;
    }
    return d;
  }

  // ───────── pan / zoom ─────────
  function apply() { world.style.transform = `translate(${st.tx}px,${st.ty}px) scale(${st.k})`; $('fv-zl').textContent = Math.round(st.k * 100) + '%'; }
  function fit() {
    if (!st.layout) return;
    const vw = canvas.clientWidth, vh = canvas.clientHeight - 70;
    st.k = Math.max(0.04, Math.min(1, Math.min(vw / st.layout.w, vh / st.layout.h) * 0.95));
    st.tx = (vw - st.layout.w * st.k) / 2;
    st.ty = 60 + (vh - st.layout.h * st.k) / 2;
    apply();
  }
  function zoomAt(f, px, py) {
    const k = Math.max(0.04, Math.min(2.5, st.k * f));
    st.tx = px - (px - st.tx) * (k / st.k); st.ty = py - (py - st.ty) * (k / st.k); st.k = k;
    apply();
  }
  function centerOn(raw) {
    const q = st.layout && st.layout.nodes[raw];
    if (!q) return;
    st.k = Math.max(st.k, 0.45);
    st.tx = canvas.clientWidth / 2 - q.x * st.k; st.ty = canvas.clientHeight / 2 - q.y * st.k;
    apply();
  }
  canvas.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    const r = canvas.getBoundingClientRect();
    zoomAt(Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0015)), ev.clientX - r.left, ev.clientY - r.top);
  }, { passive: false });
  let drag = null;
  canvas.addEventListener('pointerdown', (ev) => {
    if (ev.button !== 0 || ev.target.closest('.fv-tools,.fv-flowtitle,.fv-legend')) return;
    drag = { x: ev.clientX, y: ev.clientY, tx: st.tx, ty: st.ty, moved: false, node: ev.target.closest('.fv-node') };
    canvas.setPointerCapture(ev.pointerId);
  });
  canvas.addEventListener('pointermove', (ev) => {
    if (!drag) return;
    const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;
    drag.moved = true;
    canvas.classList.add('drag');
    st.tx = drag.tx + dx; st.ty = drag.ty + dy;
    apply();
  });
  canvas.addEventListener('pointerup', () => {
    if (drag && !drag.moved) { if (drag.node) select(drag.node.dataset.raw); else closeDrawer(); }
    drag = null;
    canvas.classList.remove('drag');
  });
  $('fv-zin').onclick = () => zoomAt(1.25, canvas.clientWidth / 2, canvas.clientHeight / 2);
  $('fv-zout').onclick = () => zoomAt(0.8, canvas.clientWidth / 2, canvas.clientHeight / 2);
  $('fv-fit').onclick = fit;
  $('fv-mode').onclick = () => { st.mode = st.mode === 'phones' ? 'boxes' : 'phones'; store.set('mode', st.mode); render(st.spec); };
  $('fv-dir').onclick = () => { st.dir = st.dir === 'TB' ? 'LR' : 'TB'; store.set('dir', st.dir); render(st.spec); };

  // ───────── collapsible side panel + groups ─────────
  const mq = window.matchMedia('(max-width: 760px)');
  function setSide(open) {
    document.body.classList.toggle('fv-noside', !open);
    $('fv-sidebtn').setAttribute('aria-expanded', String(open));
    if (!mq.matches) store.set('side', open ? '1' : '0');
    if (st.view === 'flows' && st.layout) setTimeout(() => apply(), 0);
  }
  setSide(mq.matches ? false : store.get('side', '1') === '1');
  $('fv-sidebtn').onclick = () => setSide(document.body.classList.contains('fv-noside'));
  document.addEventListener('keydown', (ev) => {
    if (ev.target.matches('input,textarea')) return;
    if (ev.key === 'Escape') closeDrawer();
    if (ev.key === '[') setSide(document.body.classList.contains('fv-noside'));
    if (st.view !== 'flows') return;
    if (ev.key === '+' || ev.key === '=') $('fv-zin').onclick();
    else if (ev.key === '-') $('fv-zout').onclick();
    else if (ev.key === '0') fit();
  });
  function toggleGroup(g) {
    if (st.collapsed.has(g)) st.collapsed.delete(g); else st.collapsed.add(g);
    store.set('collapsed', JSON.stringify([...st.collapsed]));
  }

  // ───────── selection + drawer ─────────
  function highlight(raw) {
    world.querySelectorAll('.fv-node').forEach((n) => {
      const r = n.dataset.raw, linked = r === raw || st.spec.edges.some((e) => (e.a === raw && e.b === r) || (e.b === raw && e.a === r));
      n.classList.toggle('sel', r === raw);
      n.classList.toggle('dim', !!raw && !linked);
    });
    world.querySelectorAll('.fv-edges path, .fv-elbl').forEach((q) => {
      const on = raw && (q.dataset.a === raw || q.dataset.b === raw);
      q.classList.toggle('hl', !!on);
      q.classList.toggle('dim', !!raw && !on);
      if (q.tagName === 'path') q.setAttribute('marker-end', on ? 'url(#fv-ah)' : 'url(#fv-a)');
    });
  }
  function select(raw, center) {
    st.sel = raw;
    if (st.view === 'flows') { highlight(raw); if (center) centerOn(raw); }
    document.querySelectorAll('.fv-thumb').forEach((t) => t.classList.toggle('sel', t.dataset.raw === raw));
    drawer(raw);
    setHash();
  }
  function closeDrawer() {
    st.sel = null;
    $('fv-drawer').hidden = true;
    if (st.view === 'flows' && st.spec) highlight(null);
    document.querySelectorAll('.fv-thumb.sel').forEach((t) => t.classList.remove('sel'));
    setHash();
  }
  function linkList(list, other) {
    if (!list.length) return '<div class="fv-empty">None in the flows.</div>';
    const seen = new Set();
    return list.filter((e) => { const k = e[other] + '|' + e.lbl; if (seen.has(k)) return false; seen.add(k); return true; })
      .map((e) => `<button class="fv-link" data-go="${esc(e[other])}" data-flow="${esc(e.flow.id)}">${other === 'a' ? '← ' : '→ '}${esc(titleOf(e[other], e.flow.titles))}`
        + `<small>${e.lbl ? '“' + esc(e.lbl) + '” · ' : ''}${esc(e.flow.title)}</small></button>`).join('');
  }
  function drawer(raw) {
    const s = S[raw], k = kind(raw), dr = $('fv-drawer');
    const flows = [...(inFlows[raw] || [])].map((id) => FLOW[id]);
    const sec = s && SEC[s.s];
    const ctl = s && s.controls && s.controls.length ? '<div class="fv-h">Controls on this screen</div><div class="fv-ctl">'
      + s.controls.map((c) => `<span class="${c[2] ? 'ip' : ''}">${esc(c[1])}</span>`).join('') + '</div>' : '';
    dr.innerHTML = `<button class="x" aria-label="Close">✕</button><h2>${esc(titleOf(raw, st.spec && st.spec.titles))}</h2>`
      + `<div class="fv-pills"><span class="fv-pill k-${k}">${esc(kindLabel(k, raw))}</span>`
      + (sec ? `<span class="fv-pill">${esc(sec.name)}</span>` : '') + (s ? `<span class="fv-pill">${esc(raw)}</span>` : '')
      + (s ? s.tags.map((t) => `<span class="fv-pill">${esc(t)}</span>`).join('') : '') + '</div>'
      + (s ? '<div class="fv-dphone" id="fv-dphone"></div>' + (s.note ? `<div class="fv-note">${fixLinks(s.note)}</div>` : '') : '')
      + `<div class="fv-act">${(inFlows[raw] || new Set()).size ? `<button data-around="${esc(raw)}">Show everything around it</button>` : ''}`
      + (s && s.anchor ? `<a class="soft" href="${esc(D.doc)}#${esc(raw)}" target="_blank">Open in design doc ↗</a>` : '') + '</div>'
      + ctl
      + `<div class="fv-h">Comes from</div>${linkList(ALL.filter((e) => e.b === raw), 'a')}`
      + `<div class="fv-h">Goes to</div>${linkList(ALL.filter((e) => e.a === raw), 'b')}`
      + '<div class="fv-h">In flows</div>' + (flows.length ? flows.map((f) => `<button class="fv-link" data-flow="${esc(f.id)}" data-go="${esc(raw)}">${esc(f.title)}<small>${esc(f.group)}</small></button>`).join('') : '<div class="fv-empty">Not part of a flow yet.</div>');
    if (s) $('fv-dphone').appendChild(mockup(raw));
    dr.hidden = false;
    dr.scrollTop = 0;
  }
  function fixLinks(note) { return note.replace(/href="#([^"]+)"/g, (m, id) => `href="${esc(D.doc)}#${id}" target="_blank"`); }
  $('fv-drawer').addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (!b) return;
    if (b.classList.contains('x')) return closeDrawer();
    if (b.dataset.around) { showView('flows'); around(b.dataset.around); return; }
    const go = b.dataset.go, fid = b.dataset.flow;
    if (st.view !== 'flows') showView('flows');
    if (go && st.spec && st.spec.nodes.includes(go) && (!fid || st.flow === fid || !st.flow)) return select(go, true);
    if (fid) openFlow(fid, go);
  });
  function around(raw) { st.flow = null; st.sel = raw; render(neighbourSpec(raw)); sideFlows(); setHash(); }

  // ───────── views ─────────
  const VIEWS = [['flows', 'Flows'], ['screens', 'Screens']].concat(D.pages.map((pg, i) => ['page' + i, pg.title]));
  $('fv-tabs').innerHTML = VIEWS.map(([k, t]) => `<button data-view="${k}">${esc(t)}</button>`).join('');
  function showView(v) {
    if (!VIEWS.some(([k]) => k === v)) v = 'flows';
    st.view = v;
    document.querySelectorAll('.fv-tabs button').forEach((b) => b.classList.toggle('on', b.dataset.view === v));
    $('fv-canvas').hidden = v !== 'flows';
    $('fv-page').hidden = v === 'flows';
    $('fv-q').placeholder = v === 'flows' ? 'Search flows & screens…' : v === 'screens' ? 'Search screens…' : 'Search…';
    if (v === 'flows') { sideFlows(); if (!st.spec) openFlow(st.flow || defaultFlow()); }
    else if (v === 'screens') pageScreens();
    else pageMd(+v.slice(4));
    setHash();
  }
  document.querySelectorAll('.fv-tabs button').forEach((b) => (b.onclick = () => showView(b.dataset.view)));
  $('fv-q').addEventListener('input', (ev) => { st.q = ev.target.value.trim().toLowerCase(); if (st.view === 'flows') sideFlows(); else if (st.view === 'screens') pageScreens(); });
  const defaultFlow = () => (FLOWS.find((f) => f.group.toLowerCase() === 'overview') || FLOWS[0] || {}).id;

  function openFlow(id, sel) {
    const f = FLOW[id];
    if (!f) { emptyCanvas(); return; }
    st.flow = id;
    st.sel = sel || null;
    if (st.view !== 'flows') showView('flows');
    render(flowSpec(f));
    if (sel) select(sel, true); else $('fv-drawer').hidden = true;
    sideFlows();
    setHash();
  }
  function emptyCanvas() {
    world.innerHTML = '';
    $('fv-flowtitle').innerHTML = 'No flows yet<small>Write flows in the arrow format (see the config\'s "flows" files), then rebuild. The Screens tab already works.</small>';
  }
  function chips(list, cur, attr) {
    return '<div class="fv-chips">' + list.map(([k, t]) => `<button class="fv-chip${cur === k ? ' on' : ''}" data-${attr}="${esc(k)}">${esc(t)}</button>`).join('') + '</div>';
  }
  function flowMatches(f) {
    if (!st.q) return true;
    if (f.title.toLowerCase().includes(st.q)) return true;
    return f.edges.some((e) => [e[0], e[2]].some((r) => r.toLowerCase().includes(st.q) || titleOf(r, f.titles).toLowerCase().includes(st.q)));
  }
  function grpHead(g, n, extra) {
    const c = st.collapsed.has(g) && !st.q;
    return `<button class="fv-grp" data-grp="${esc(g)}" aria-expanded="${!c}"><span class="car">${c ? '▸' : '▾'}</span>${esc(g)}<span class="n">${n}</span>${extra || ''}</button>`;
  }
  function sideFlows() {
    let h = GROUPS.length > 1 ? chips([['all', 'All']].concat(GROUPS.map((g) => [g, g])), st.group, 'group') : '';
    GROUPS.filter((g) => st.group === 'all' || st.group === g).forEach((g) => {
      const fl = FLOWS.filter((f) => f.group === g && flowMatches(f));
      if (!fl.length) return;
      h += grpHead(g, fl.length);
      if (st.collapsed.has(g) && !st.q) return;
      h += fl.map((f) => `<button class="fv-item${st.flow === f.id ? ' on' : ''}" data-flow="${esc(f.id)}">${esc(f.title)}<small>${new Set(f.edges.flatMap((e) => [e[0], e[2]])).size} boxes · ${f.edges.length} arrows</small></button>`).join('');
    });
    if (!FLOWS.length) h += '<div class="fv-empty">No flows yet. The Screens tab lists every mockup found in the design doc.</div>';
    if (st.q) {
      const hits = Object.keys(S).filter((r) => (r + ' ' + S[r].t).toLowerCase().includes(st.q)).slice(0, 40);
      if (hits.length) h += '<div class="fv-grp static">Screens · show around it</div>' + hits.map((r) => `<button class="fv-item" data-around="${esc(r)}">${esc(S[r].t)}<small>${esc(r)}</small></button>`).join('');
    }
    $('fv-side').innerHTML = h;
  }
  $('fv-side').addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (!b) return;
    if (b.dataset.grp) { toggleGroup(b.dataset.grp); if (st.view === 'flows') sideFlows(); else if (st.view === 'screens') pageScreens(); }
    else if (b.dataset.group) { st.group = b.dataset.group; sideFlows(); }
    else if (b.dataset.sstage) { st.sstage = b.dataset.sstage; pageScreens(); }
    else if (b.dataset.flow) openFlow(b.dataset.flow);
    else if (b.dataset.around) around(b.dataset.around);
    else if (b.dataset.jump) { const t = document.getElementById(b.dataset.jump); if (t) t.scrollIntoView({ behavior: 'smooth' }); }
    if (mq.matches && (b.dataset.flow || b.dataset.around || b.dataset.jump)) setSide(false);
  });

  function pageScreens() {
    const cnt = (r) => (inFlows[r] ? inFlows[r].size : 0);
    const match = (r) => (st.sstage === 'all' || S[r].st === st.sstage) && (!st.q || (r + ' ' + S[r].t + ' ' + S[r].note).toLowerCase().includes(st.q));
    let side = D.stages.length > 1 ? chips([['all', 'All']].concat(D.stages.map((s) => [s, s])), st.sstage, 'sstage') : '';
    side += '<div class="fv-grp static">Sections</div>';
    const page = $('fv-page');
    page.innerHTML = `<h1>All screens</h1><div class="fv-sub">${Object.keys(S).length} mockups from the design doc, grouped by section. Click one for its notes, its controls and where it leads; the number says how many flows use it.</div>`;
    D.sections.forEach((sec) => {
      const ids = Object.keys(S).filter((r) => S[r].s === sec.id && match(r));
      if (!ids.length) return;
      side += `<button class="fv-item" data-jump="sec-${esc(sec.id)}">${esc(sec.name)}<small>${ids.length} screens${sec.stage !== D.main ? ' · ' + esc(sec.stage) : ''}</small></button>`;
      const h = document.createElement('div');
      h.innerHTML = `<div class="fv-sech" id="sec-${esc(sec.id)}">${esc(sec.name)}<small>${ids.length}</small></div><div class="fv-grid"></div>`;
      const grid = h.querySelector('.fv-grid');
      ids.forEach((r) => {
        const t = document.createElement('button');
        t.className = 'fv-thumb' + (st.sel === r ? ' sel' : '') + (cnt(r) ? '' : ' unused');
        t.dataset.raw = r;
        t.appendChild(mockup(r, 'tz'));
        t.insertAdjacentHTML('beforeend', `<div class="tt">${esc(S[r].t)}</div><div class="tm">${esc(r)} · ${cnt(r)} flow${cnt(r) === 1 ? '' : 's'}</div>`);
        grid.appendChild(t);
      });
      while (h.firstChild) page.appendChild(h.firstChild);
    });
    $('fv-side').innerHTML = side;
  }
  $('fv-page').addEventListener('click', (ev) => {
    const t = ev.target.closest('.fv-thumb');
    if (t) return select(t.dataset.raw);
    const f = ev.target.closest('[data-flow]');
    if (f) openFlow(f.dataset.flow);
  });
  function pageMd(i) {
    const pg = D.pages[i];
    $('fv-page').innerHTML = '<article class="fv-md">' + (window.marked ? marked.parse(pg.md) : '<pre>' + esc(pg.md) + '</pre>') + '</article>';
    let side = '<div class="fv-grp static">Contents</div>';
    $('fv-page').querySelectorAll('.fv-md h1, .fv-md h2, .fv-md h3').forEach((hd, j) => {
      hd.id = 'md-' + j;
      side += `<button class="fv-item" data-jump="md-${j}" style="${hd.tagName === 'H3' ? 'padding-left:22px;font-size:13px' : ''}">${esc(hd.textContent)}</button>`;
    });
    $('fv-side').innerHTML = side;
  }

  // ───────── deep links: #flow=f3&sel=id · #around=id · #view=screens ─────────
  function setHash() {
    const q = new URLSearchParams();
    if (st.view !== 'flows') q.set('view', st.view);
    else if (st.flow) q.set('flow', st.flow);
    else if (st.spec && st.spec.focus) q.set('around', st.spec.focus);
    if (st.sel) q.set('sel', st.sel);
    try { history.replaceState(null, '', '#' + q.toString()); } catch (e) { /* file:// in some browsers */ }
  }
  function boot() {
    const q = new URLSearchParams(location.hash.slice(1));
    if (q.get('side') === '0') setSide(false);
    const view = q.get('view') || 'flows';
    if (view !== 'flows') { showView(view); if (q.get('sel') && S[q.get('sel')]) select(q.get('sel')); return; }
    st.flow = FLOW[q.get('flow')] ? q.get('flow') : defaultFlow();
    if (q.get('around')) { st.spec = { nodes: [], edges: [] }; showView('flows'); around(q.get('around')); return; }
    showView('flows'); // opens st.flow
    if (q.get('sel') && st.spec && st.spec.nodes.includes(q.get('sel'))) select(q.get('sel'), true);
  }
  boot();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (st.view === 'flows' && st.spec) { render(st.spec, false); if (st.sel) centerOn(st.sel); } });
})();
