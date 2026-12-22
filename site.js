/* Thorongil — interactions : tableau des champions, filtres, pool. */
(function () {
  var D = JSON.parse(document.getElementById('data').textContent);
  var L = D.lang, EN = L === 'en', T = D.t;
  var ROLES = ['Jungle', 'Mid', 'Top', 'ADC', 'Support'];
  var state = { season: 'S26', role: 'All', all: false, pool: {} };

  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  var saved = store('thorongil.pool');
  try { (saved ? JSON.parse(saved) : D.pool).forEach(function (c) { state.pool[c] = 1; }); } catch (e) { D.pool.forEach(function (c) { state.pool[c] = 1; }); }

  function fr(x, d) { var s = x.toFixed(d); return EN ? s : s.replace('.', ','); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function agg(seasons, roles) {
    var m = {};
    roles.forEach(function (r) {
      seasons.forEach(function (se) {
        ((D.sheets[r] || {})[se] || []).forEach(function (c) {
          var k = c[0] + '|' + r, x = m[k] || (m[k] = { name: c[0], role: r, g: 0, w: 0 });
          x.g += c[1]; x.w += c[2];
        });
      });
    });
    return Object.keys(m).map(function (k) { return m[k]; });
  }

  var ADVM = D.adv, POOLM = state.pool;

  function advFor(name, rl, sea){
    if (sea !== 'S26') return null;
    var G = 0, K = 0, Dd = 0, A = 0, C = 0, V = 0, GD = 0, GN = 0, one = null, n = 0;
    rl.forEach(function(r){ var X = ADVM[name + '|' + r]; if (!X) return; n++; one = X; var g = X[0]; G += g; K += X[2] * g; Dd += X[3] * g; A += X[4] * g; C += X[6] * g; V += X[8] * g; if (X[7] !== null) { GD += X[7] * g; GN += g; } });
    if (!G) return null;
    if (n === 1) return { k: one[2], d: one[3], a: one[4], kda: one[5], cs: one[6], gd: one[7], vis: one[8] };
    return { k: K / G, d: Dd / G, a: A / G, kda: (K + A) / Math.max(Dd, 1), cs: C / G, gd: GN ? Math.round(GD / GN) : null, vis: V / G };
  }
  function buildRows(base, roleSel, sea){
    var list;
    if (roleSel === 'All') {
      var m = {};
      base.forEach(function(c){ var x = m[c.name] || (m[c.name] = { name: c.name, g: 0, w: 0, parts: [] }); x.g += c.g; x.w += c.w; x.parts.push(c); });
      list = Object.keys(m).map(function(k){ var x = m[k]; x.parts.sort(function(a, b){ return b.g - a.g; }); x.roles = x.parts.map(function(p){ return p.role; }); return x; });
    } else {
      list = base.filter(function(c){ return c.role === roleSel; }).map(function(c){ return { name: c.name, g: c.g, w: c.w, roles: [c.role] }; });
    }
    return list.filter(function(x){ return x.g > 0; }).sort(function(a, b){ return b.g - a.g; }).map(function(c){
      var X = advFor(c.name, c.roles, sea), wr = c.w / c.g, NA = '—';
      return { name: c.name, role: c.roles.join(' · '), g: c.g, wr: fr(wr * 100, 1) + '%', bwn: Math.round(wr * 150),
        bc: wr >= 0.55 ? '#E4DFD3' : (wr >= 0.5 ? '#BFB49A' : '#4A5670'),
        kda: X ? fr(X.kda, 2) : NA, kd: X ? '· ' + fr(X.k, 1) + '/' + fr(X.d, 1) + '/' + fr(X.a, 1) : '',
        cs: X ? fr(X.cs, 1) : NA, gd: X && X.gd !== null ? (X.gd >= 0 ? '+' : '−') + Math.abs(X.gd) : NA,
        gdc: X && X.gd !== null && X.gd < 0 ? '#8E887A' : '#E4DFD3', vis: X ? fr(X.vis, 2) : NA,
        star: POOLM[c.name] && c.roles.indexOf('Jungle') >= 0 ? '★' : '' };
    });
  }
  function rows() {
    var sel = state.season === 'Career' ? ['S24', 'S25', 'S26'] : [state.season];
    return buildRows(agg(sel, ROLES), state.role, state.season).map(function (r) { r.bw = r.bwn; return r; });
  }

  function render() {
    var all = rows(), n = all.length, more = n > 15 && !state.all, list = more ? all.slice(0, 15) : all;
    document.getElementById('rows').innerHTML = list.map(function (r) {
      return '<tr><th scope="row">' + esc(r.name) + '<span class="star">' + r.star + '</span></th><td class="m mute">' + r.role +
        '</td><td class="r num">' + r.g + '</td><td><span class="bar" style="width:' + r.bw + 'px;background:' + r.bc + '"></span><span class="num" style="margin-left:8px">' + r.wr +
        '</span></td><td class="num">' + r.kda + ' <span class="mute">' + r.kd + '</span></td><td class="r num">' + r.cs +
        '</td><td class="r num" style="color:' + r.gdc + '">' + r.gd + '</td><td class="r num">' + r.vis + '</td></tr>';
    }).join('');
    document.getElementById('cards').innerHTML = list.map(function (r) {
      return '<div class="card"><div class="top"><span class="n" style="font-size:24px">' + esc(r.name) + ' <span class="star">' + r.star + '</span></span><span class="m mute">' + r.role + ' · ' + r.g + ' ' + T.gShort +
        '</span></div><div class="wr"><span class="bar" style="width:' + r.bw + 'px;background:' + r.bc + '"></span><span class="n num" style="font-size:22px">' + r.wr +
        '</span></div><div class="g4 num"><div><div class="m mute">KDA</div>' + r.kda + '</div><div><div class="m mute">CS/min</div>' + r.cs +
        '</div><div><div class="m mute">GD@15</div><span style="color:' + r.gdc + '">' + r.gd + '</span></div><div><div class="m mute">Vision</div>' + r.vis + '</div></div></div>';
    }).join('');
    var btn = document.getElementById('more');
    btn.hidden = !more;
    btn.textContent = T.showAll.replace('{n}', n) + ' ↓';
    var sL = state.season === 'Career' ? T.career : state.season, rL = state.role === 'All' ? T.all : state.role;
    document.getElementById('countLabel').textContent = '03 — ' + n + ' ' + T.champs + ' · ' + sL + ' · ' + rL;
    press('#seasonTabs .tab', function (b) { return b.dataset.s === state.season; });
    press('#roleTabs .tab', function (b) { return b.dataset.r === state.role; });
  }

  function press(sel, on) { document.querySelectorAll(sel).forEach(function (b) { b.setAttribute('aria-pressed', on(b) ? 'true' : 'false'); }); }

  function renderPool() {
    document.querySelectorAll('.chip').forEach(function (b) { b.setAttribute('aria-pressed', state.pool[b.dataset.champ] ? 'true' : 'false'); });
    document.querySelectorAll('.terrain [data-champ]').forEach(function (g) { g.classList.toggle('on', !!state.pool[g.dataset.champ]); });
  }

  document.getElementById('seasonTabs').addEventListener('click', function (ev) { var b = ev.target.closest('.tab'); if (!b) return; state.season = b.dataset.s; state.all = false; render(); });
  document.getElementById('roleTabs').addEventListener('click', function (ev) { var b = ev.target.closest('.tab'); if (!b) return; state.role = b.dataset.r; state.all = false; render(); });
  document.getElementById('more').addEventListener('click', function () { state.all = true; render(); });
  document.querySelector('.pool').addEventListener('click', function (ev) {
    var b = ev.target.closest('.chip'); if (!b) return;
    var k = b.dataset.champ; if (state.pool[k]) delete state.pool[k]; else state.pool[k] = 1;
    store('thorongil.pool', JSON.stringify(Object.keys(state.pool)));
    renderPool(); render();
  });

  renderPool(); render();
})();
