(function () {
  'use strict';
const D = window.R6;
  if (!D) return;
  const models = D.models;
  const modelByKey = new Map(models.map(m => [m.key, m]));
  const cases = D.cases;
  const caseById = new Map(cases.map(c => [c.id, c]));
  const state = {
    game: 'all', label: 'all', outcome: 'all', focus: 'all', onlyWrong: false,
    q: '', sort: 'hard', selected: null
  };
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  }
  function stateZh(s) { return (D.stateZh && D.stateZh[s]) || s; }
  function noteZh(n) {
    if (!n) return '';
    let s = String(n);
    s = s.replace(/R6 label audit:\s*relabeled from ([a-z_]+) to ([a-z_]+)/gi, function(m,a,b){ return 'R6 标签审计：重标 ' + stateZh(a) + ' → ' + stateZh(b); });
    s = s.replace(/respawn walk-out from base/gi, '基地复活出门（非野区刷野）').replace(/blue-side jungle camp/gi, '蓝色方野区营地').replace(/jungle camp/gi, '野区营地');
    s = s.replace(/\bcarousel (\d+-\d+)/gi, '共享选秀 $1').replace(/\baugment 3 cards\b/gi, '强化选择三选一');
    s = s.replace(/\bCombat\b/g, '自动战斗').replace(/\bLoading screen before match\b/gi, '对局前加载画面').replace(/\bIn-game\b/gi, '局内');
    s = s.replace(/\b(lobby|ready|champ_select|loading|laning|jungle|teamfight|shop|dead|augment|carousel|preparation|combat|ended|unknown)\b/gi, function(m){ return stateZh(m.toLowerCase()); });
    return s;
  }
  function gameZh(g) { return (D.gameZh && D.gameZh[g]) || g; }
  function modelDisplay(k) { const m = modelByKey.get(k); return m ? m.display : k; }
  function fmtMs(v) { return v == null ? '—' : Math.round(v).toLocaleString('en-US') + 'ms'; }
  function fmtConf(v) { return typeof v === 'number' ? v.toFixed(2) : '—'; }
  function hardSort(a, b) {
    return a.ok_calls - b.ok_calls || a.ok_models - b.ok_models || a.game.localeCompare(b.game) || a.id.localeCompare(b.id);
  }

  function filteredCases() {
    const q = state.q;
    let list = cases.filter(c => {
      if (state.game !== 'all' && c.game !== state.game) return false;
      if (state.label !== 'all' && c.label !== state.label) return false;
      if (q && !(c.id.toLowerCase().includes(q) || (c.note || '').toLowerCase().includes(q))) return false;
      if (state.outcome === 'perfect' && c.ok_models !== 10) return false;
      if (state.outcome === 'split' && !(c.ok_models > 0 && c.ok_models < 10)) return false;
      if (state.outcome === 'majorityWrong' && c.ok_models > 4) return false;
      if (state.outcome === 'allWrong' && c.ok_calls !== 0) return false;
      if (state.focus !== 'all' && state.onlyWrong) {
        const r = c.results.find(x => x.key === state.focus);
        if (r && r.ok_n === 2) return false;
      }
      return true;
    });
    if (state.sort === 'easy') list.sort((a, b) => -hardSort(a, b));
    else if (state.sort === 'id') list.sort((a, b) => a.id.localeCompare(b.id));
    else list.sort(hardSort);
    return list;
  }

  function hardestId() {
    const l = cases.slice().sort(hardSort);
    return l.length ? l[0].id : null;
  }

  function ensureSelected(list) {
    if (!list.length) { state.selected = null; return; }
    if (!state.selected || !list.some(c => c.id === state.selected)) {
      state.selected = list[0].id;
    }
  }

  function renderList(list) {
    const listEl = $('#case-list');
    const countEl = $('#case-count');
    if (countEl) countEl.textContent = list.length + ' / ' + cases.length + ' 张';
    if (!list.length) {
      listEl.innerHTML = '<div class="empty">没有符合筛选条件的案例。<br>试试放宽筛选或清空搜索。</div>';
      return;
    }
    listEl.innerHTML = list.map(c => {
      const dots = c.results.map(r => {
        const cls = r.ok_n === 2 ? 'ok' : (r.ok_n === 1 ? 'part' : 'no');
        const tip = modelDisplay(r.key) + ': ' + r.preds.map(p => stateZh(p)).join(' / ');
        const mm = modelByKey.get(r.key) || {logo: 'openai', color: '#334155'};
        return '<span class="mdot ' + cls + (r.key === state.focus ? ' focus' : '') + '" style="--mc:' + esc(mm.color || '#334155') + '" title="' + esc(tip) + '"><img src="../logos/' + esc(mm.logo || 'openai') + '.svg" alt=""></span>';
      }).join('');
      return '<button type="button" class="case-row' + (c.id === state.selected ? ' selected' : '') + '" data-case="' + esc(c.id) + '" aria-pressed="' + (c.id === state.selected) + '">' +
        '<img class="thumb" loading="lazy" src="../images/r6_' + esc(c.id) + '.jpg" alt="' + esc(c.id) + '">' +
        '<span class="info"><span class="top"><span class="cid">' + esc(c.id) + '</span><span class="g">' + esc(gameZh(c.game)) + '</span><span class="st">' + esc(stateZh(c.label)) + '</span></span>' +
        '<span class="scoreline"><span><b>' + c.ok_models + '</b>/10 模型全对</span><span>·</span><span><b>' + c.ok_calls + '</b>/20 次正确</span></span>' +
        '<span class="dots">' + dots + '</span></span></button>';
    }).join('');
  }

  function predictionHtml(r, pass) {
    const p = r.preds[pass];
    const ok = r.ok[pass];
    return '<span class="pred ' + (ok ? 'ok' : 'no') + '">' + esc(stateZh(p)) + '</span>';
  }

  function renderDetail(list) {
    const el = $('#case-detail');
    if (!state.selected || !caseById.has(state.selected)) {
      el.innerHTML = '<div class="empty">请选择左侧任意一张案例，查看 10 个模型的逐轮判断。</div>';
      return;
    }
    const c = caseById.get(state.selected);
    const idx = list.findIndex(x => x.id === c.id);
    const counts = {};
    c.results.forEach(r => r.preds.forEach(p => { counts[p] = (counts[p] || 0) + 1; }));
    const dist = Object.keys(counts).sort((a, b) => counts[b] - counts[a]).map(p =>
      '<span class="pd-chip' + (p === c.label ? ' gold' : '') + '">' + esc(stateZh(p)) + ' × ' + counts[p] + '</span>'
    ).join('');
    const rows = c.results.map(r => {
      const m = modelByKey.get(r.key) || {display: r.key, family: 'flash', logo: 'openai', color: '#334155'};
      return '<tr class="' + (r.key === state.focus ? 'focus' : '') + '">' +
        '<td><span class="mname"><span class="tbl-logo" style="background:' + esc(m.color || '#334155') + '"><img src="../logos/' + esc(m.logo || 'openai') + '.svg" alt=""></span>' + esc(m.display) + '<span class="mid">' + esc(r.key) + '</span></span></td>' +
        '<td class="pass-cell">' + predictionHtml(r, 0) + '</td>' +
        '<td class="pass-cell">' + predictionHtml(r, 1) + '</td>' +
        '<td class="cf">' + fmtConf(r.confs[0]) + ' / ' + fmtConf(r.confs[1]) + '</td>' +
        '<td class="cf">' + fmtMs(r.ms[0]) + ' / ' + fmtMs(r.ms[1]) + '</td>' +
        '<td><span class="score-badge s' + r.ok_n + '">' + (r.ok_n === 2 ? '✓✓' : (r.ok_n === 1 ? '1 / 2' : '✗')) + '</span></td></tr>';
    }).join('');
    el.innerHTML = '<div class="detail-head"><div><div class="detail-title"><span class="cid">' + esc(c.id) + '</span><span class="g">' + esc(gameZh(c.game)) + '</span><span class="st">' + esc(stateZh(c.label)) + '</span></div>' +
      '<div class="detail-note">' + esc(noteZh(c.note || '')) + '</div></div>' +
      '<div class="detail-actions"><button type="button" class="mini-btn" data-copy>复制链接</button></div></div>' +
      '<div class="detail-body"><div class="case-figure" data-zoom><img loading="lazy" src="../images/r6_' + esc(c.id) + '.jpg" alt="' + esc(c.id) + '"><span class="hint">点击放大</span></div>' +
      '<div class="case-summary"><span class="metric"><b>' + c.ok_models + '</b>/10 模型两轮全对</span><span class="metric"><b>' + c.ok_calls + '</b>/20 次调用正确</span><span class="metric"><b>' + esc(stateZh(c.label)) + '</b> 标注</span></div>' +
      '<div class="pred-dist">' + dist + '</div>' +
      '<table class="case-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>置信度 1/2</th><th>耗时 1/2</th><th>结果</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<div class="detail-foot"><div class="pager"><button type="button" class="mini-btn" data-pager="-1"' + (idx <= 0 ? ' disabled' : '') + '>← 上一张</button><span class="idx">' + (idx + 1) + ' / ' + list.length + '</span><button type="button" class="mini-btn" data-pager="1"' + (idx >= list.length - 1 ? ' disabled' : '') + '>下一张 →</button></div>' +
      '<span class="note">绿色 = 与标注一致；红色 = 误判。每格为该模型 2 轮的预测与置信度。</span></div></div>';
  }

  function updateHash() {
    try {
      if (state.selected) history.replaceState(null, '', '#case=' + encodeURIComponent(state.selected));
      else history.replaceState(null, '', location.pathname + location.search);
    } catch (e) { /* file:// may restrict history in old browsers */ }
  }

  function renderAll(scrollList) {
    const list = filteredCases();
    ensureSelected(list);
    renderList(list);
    renderDetail(list);
    updateHash();
    if (scrollList) {
      const row = $('#case-list .case-row.selected');
      if (row) row.scrollIntoView({block: 'nearest'});
    }
  }

  function selectCase(id, opts) {
    opts = opts || {};
    if (!caseById.has(id)) return;
    state.selected = id;
    renderAll(!!opts.scrollList);
    if (opts.scrollPage) {
      const sec = $('#cases');
      if (sec) sec.scrollIntoView({behavior: 'smooth', block: 'start'});
    }
  }

  function move(delta) {
    const list = filteredCases();
    if (!list.length) return;
    let idx = list.findIndex(c => c.id === state.selected);
    if (idx < 0) idx = 0;
    const next = list[Math.max(0, Math.min(list.length - 1, idx + delta))];
    if (next) selectCase(next.id, {scrollList: true});
  }

  function toast(msg) {
    const el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('on');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove('on'), 1900);
  }

  function copyLink() {
    if (!state.selected) return;
    const url = location.href.split('#')[0] + '#case=' + encodeURIComponent(state.selected);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(() => toast('已复制案例链接'), () => toast('复制失败，请手动复制地址栏'));
    } else {
      toast('复制失败，请手动复制地址栏');
    }
  }

  function openZoom(c) {
    if (!c) return;
    const z = $('#zoom');
      $('#zoom-img').src = '../images/r6_' + c.id + '.jpg';
    $('#zoom-img').alt = c.id;
    $('#zoom-cap').textContent = c.id + ' · ' + gameZh(c.game) + ' · 标注：' + stateZh(c.label) + '）';
    z.classList.add('on');
  }

  function closeZoom() { const z = $('#zoom'); if (z) z.classList.remove('on'); }

  function resetFilters() {
    state.game = 'all'; state.label = 'all'; state.outcome = 'all'; state.focus = 'all'; state.onlyWrong = false; state.q = ''; state.sort = 'hard';
    const gs = $$('#game-seg button'); gs.forEach(b => b.classList.toggle('on', b.dataset.game === 'all'));
    const ss = $('#state-filter'); if (ss) ss.value = 'all';
    const os = $('#outcome-filter'); if (os) os.value = 'all';
    const fm = $('#focus-model'); if (fm) fm.value = 'all';
    const ow = $('#only-wrong'); if (ow) { ow.checked = false; ow.disabled = true; }
    const q = $('#case-search'); if (q) q.value = '';
    const so = $('#case-sort'); if (so) so.value = 'hard';
    state.selected = hardestId();
    renderAll(true);
  }

  function init() {
    // populate state options and focus model options
    const ss = $('#state-filter');
    if (ss) {
      D.stateOrder.forEach(s => {
        const o = document.createElement('option');
        o.value = s; o.textContent = stateZh(s);
        ss.appendChild(o);
      });
      ss.value = 'all';
    }
    const fm = $('#focus-model');
    if (fm) {
      models.forEach(m => {
        const o = document.createElement('option');
        o.value = m.key; o.textContent = m.display;
        fm.appendChild(o);
      });
      fm.value = 'all';
    }
    // hash deep link
    const m = location.hash.match(/^#case=(.+)$/);
    if (m) {
      const id = decodeURIComponent(m[1]);
      if (caseById.has(id)) state.selected = id;
    }
    if (!state.selected) state.selected = hardestId();

    const listEl = $('#case-list');
    listEl.addEventListener('click', ev => {
      const row = ev.target.closest('[data-case]');
      if (row) selectCase(row.dataset.case);
    });
    const detailEl = $('#case-detail');
    detailEl.addEventListener('click', ev => {
      const pager = ev.target.closest('[data-pager]');
      if (pager && !pager.disabled) { move(Number(pager.dataset.pager)); return; }
      if (ev.target.closest('[data-copy]')) { copyLink(); return; }
      const zoom = ev.target.closest('[data-zoom]');
      if (zoom) openZoom(caseById.get(state.selected));
      const row = ev.target.closest('tr');
      if (row && !ev.target.closest('[data-zoom]') && row.querySelector('.mid')) {
        // clicking a model row highlights that model's column / dots
        const mid = row.querySelector('.mid').textContent;
        if (modelByKey.has(mid) && state.focus !== mid) {
          state.focus = mid;
          if (fm) fm.value = mid;
          if (state.onlyWrong === false) { /* keep all cases; just highlight */ }
          renderAll();
        }
      }
    });
    $('#game-seg').addEventListener('click', ev => {
      const b = ev.target.closest('button[data-game]');
      if (!b) return;
      state.game = b.dataset.game;
      $$('#game-seg button').forEach(x => x.classList.toggle('on', x === b));
      renderAll();
    });
    ss.addEventListener('change', () => { state.label = ss.value; renderAll(); });
    $('#outcome-filter').addEventListener('change', e => { state.outcome = e.target.value; renderAll(); });
    fm.addEventListener('change', () => {
      state.focus = fm.value;
      const ow = $('#only-wrong');
      if (state.focus === 'all') { ow.checked = false; ow.disabled = true; }
      else { ow.disabled = false; }
      renderAll();
    });
    $('#only-wrong').addEventListener('change', e => { state.onlyWrong = e.target.checked; renderAll(); });
    $('#case-search').addEventListener('input', e => { state.q = e.target.value.trim().toLowerCase(); renderAll(); });
    $('#case-sort').addEventListener('change', e => { state.sort = e.target.value; renderAll(); });
    $('#case-reset').addEventListener('click', resetFilters);
    $$('[data-open-case]').forEach(b => b.addEventListener('click', () => {
      // open from hard-case cards: reset filters to make sure the case is visible
      state.game = 'all'; state.label = 'all'; state.outcome = 'all'; state.focus = 'all'; state.onlyWrong = false; state.q = '';
      $$('#game-seg button').forEach(x => x.classList.toggle('on', x.dataset.game === 'all'));
      ss.value = 'all'; $('#outcome-filter').value = 'all'; fm.value = 'all'; $('#case-search').value = '';
      $('#only-wrong').checked = false; $('#only-wrong').disabled = true;
      state.selected = b.dataset.openCase;
      renderAll(true);
      selectCase(b.dataset.openCase, {scrollPage: true});
    }));
    $('#zoom').addEventListener('click', closeZoom);
    document.addEventListener('keydown', ev => {
      const z = $('#zoom');
      if (z && z.classList.contains('on')) { if (ev.key === 'Escape') closeZoom(); return; }
      const tag = (ev.target && ev.target.tagName) || '';
      if (/INPUT|SELECT|TEXTAREA/.test(tag)) return;
      if (ev.key === 'ArrowLeft') { ev.preventDefault(); move(-1); }
      if (ev.key === 'ArrowRight') { ev.preventDefault(); move(1); }
    });
    window.addEventListener('hashchange', () => {
      const mm = location.hash.match(/^#case=(.+)$/);
      if (mm) {
        const id = decodeURIComponent(mm[1]);
        if (caseById.has(id) && state.selected !== id) selectCase(id, {scrollList: true});
      }
    });
    const hadHashOnLoad = !!location.hash;
    renderAll(false);
    if (hadHashOnLoad) {
      const row = $('#case-list .case-row.selected');
      if (row) row.scrollIntoView({block: 'nearest'});
    } else {
      // Do not let browser scroll restoration / hash replacement jump to the case list on first load.
      window.scrollTo(0, 0);
    }
  }

  window.openCase = function (id) { selectCase(id, {scrollPage: true, scrollList: true}); };
  try { history.scrollRestoration = 'manual'; } catch (e) {}
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
