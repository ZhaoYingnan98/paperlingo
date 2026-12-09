/* PaperLingo front-end */
(function () {
  'use strict';

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  const S = {
    doc: null,
    lib: [],
    tab: 'vocab',
    known: new Set(JSON.parse(localStorage.getItem('pl_known') || '[]')),
    marks: {},
    filter: 'all',
    q: '',
    activeSent: null,
    lastId: localStorage.getItem('pl_last') || '',
    rate: parseFloat(localStorage.getItem('pl_rate') || '0.92'),
    voice: localStorage.getItem('pl_voice') || '',
    eudic: { configured: false, lists: [] },
  };

  function jslog(m) {
    try { fetch('/api/jslog?msg=' + encodeURIComponent(m)); } catch (e) {}
  }
  window.addEventListener('error', function (e) {
    jslog('ERROR ' + e.message + ' @' + String(e.filename || '').split('/').pop() + ':' + e.lineno);
  });

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function el(tag, cls, txt) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }
  function toast(msg, ms) {
    const t = $('#toast');
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { t.hidden = true; }, ms || 2200);
  }
  async function api(path, opts) {
    const res = await fetch(path, opts);
    const ct = res.headers.get('content-type') || '';
    if (!res.ok) {
      let msg = res.status + '';
      try { const j = await res.json(); msg = j.error || msg; } catch (e) {}
      throw new Error(msg);
    }
    return ct.includes('json') ? res.json() : res.text();
  }

  /* ---------------- speech ---------------- */
  let voices = [];
  function loadVoices() { voices = window.speechSynthesis ? speechSynthesis.getVoices() : []; }
  if (window.speechSynthesis) {
    loadVoices();
    speechSynthesis.onvoiceschanged = loadVoices;
  }
  function pickVoice() {
    if (!voices.length) loadVoices();
    if (S.voice) {
      const v = voices.find(x => x.name === S.voice);
      if (v) return v;
    }
    const us = voices.filter(v => /en[-_]US/i.test(v.lang));
    return us.find(v => /Samantha|Aria|Jenny|Guy|Google US English|Microsoft.*(Aria|Jenny|Guy)/i.test(v.name)) || us[0] || null;
  }
  function speak(text, rate) {
    if (!window.speechSynthesis) { toast('当前浏览器不支持语音合成'); return; }
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-US';
    const v = pickVoice();
    if (v) u.voice = v;
    u.rate = rate || S.rate;
    u.pitch = 1;
    speechSynthesis.speak(u);
  }

  /* ---------------- library ---------------- */
  async function loadLibrary() {
    try {
      S.lib = await api('/api/library');
    } catch (e) { S.lib = []; }
    renderLibrary();
  }
  function renderLibrary() {
    const list = $('#libList');
    list.innerHTML = '';
    $('#libCount').textContent = S.lib.length ? '(' + S.lib.length + ')' : '';
    S.lib.forEach(item => {
      const li = el('li');
      li.appendChild(el('span', 'lib-title', item.title || item.filename));
      li.appendChild(el('span', 'lib-meta', `${item.words} 词 · ${item.level || ''}`));
      if (S.doc && S.doc.id === item.id) li.classList.add('active');
      li.onclick = () => openDoc(item.id);
      list.appendChild(li);
    });
  }

  /* ---------------- open / render ---------------- */
  async function openDoc(id) {
    jslog('openDoc ' + id);
    showOverlay('正在载入…');
    try {
      const doc = await api('/api/doc/' + id);
      S.doc = doc;
      S.lastId = id;
      localStorage.setItem('pl_last', id);
      S.marks = JSON.parse(localStorage.getItem('pl_marks_' + id) || '{}');
      renderAll();
    } catch (e) {
      toast('载入失败：' + e.message);
    } finally { hideOverlay(); }
  }

  function renderAll() {
    const doc = S.doc;
    $('#docTitle').textContent = doc.title || doc.filename;
    $('.layout').classList.remove('no-doc');
    $('#empty').hidden = true;
    $('#paper').hidden = false;
    $('#metaLine').textContent = `${doc.pages} 页 · ${doc.meta.words} 词 · 约 ${doc.meta.read_min} 分钟 · ${doc.style.level || ''}`;
    jslog('render start');
    renderPaper();
    jslog('paper ok');
    renderOutline();
    renderLibrary();
    jslog('outline ok');
    renderPanel();
    jslog('panel ok');
    if (doc.warnings && doc.warnings.length) toast(doc.warnings[0], 6000);
  }

  function renderPaper() {
    const paper = $('#paper');
    paper.innerHTML = '';
    const h1 = el('h1', 'doc-h1', S.doc.title || S.doc.filename);
    paper.appendChild(h1);
    paper.appendChild(el('div', 'doc-sub', `${S.doc.filename} · 由 PaperLingo 拆分`));

    S.doc.sections.forEach(sec => {
      if (!sec.paragraphs || !sec.paragraphs.length) return;
      const h = el('h2', 'sec-h');
      h.id = 'sec-' + sec.id;
      h.textContent = sec.heading || '正文';
      const words = sec.paragraphs.reduce((n, p) => n + p.sentences.reduce((m, s) => m + s.text.split(/\s+/).length, 0), 0);
      const meta = el('span', 'sec-meta', words + ' 词');
      h.appendChild(meta);
      paper.appendChild(h);

      sec.paragraphs.forEach(p => {
        const para = el('p', 'para');
        p.sentences.forEach((s, i) => {
          if (i) para.appendChild(document.createTextNode(' '));
          para.appendChild(renderSentence(s));
        });
        paper.appendChild(para);
      });
    });
  }

  const TOKEN_RE = /[A-Za-z][A-Za-z'’\-]*/g;

  function renderSentence(s) {
    const span = el('span', 'sent');
    span.dataset.sid = s.id;
    let last = 0, m;
    const text = s.text;
    TOKEN_RE.lastIndex = 0;
    while ((m = TOKEN_RE.exec(text))) {
      if (m.index > last) span.appendChild(document.createTextNode(text.slice(last, m.index)));
      const w = el('span', 'w', m[0]);
      const key = m[0].toLowerCase();
      w.dataset.w = key;
      if (S.known.has(key)) w.classList.add('known');
      span.appendChild(w);
      last = m.index + m[0].length;
    }
    if (last < text.length) span.appendChild(document.createTextNode(text.slice(last)));
    return span;
  }

  function renderOutline() {
    const ul = $('#outline');
    ul.innerHTML = '';
    (S.doc.structure.outline || []).forEach(sec => {
      const li = el('li', sec.level > 1 ? 'lvl2' : '');
      li.textContent = sec.heading;
      li.appendChild(el('span', 'ow', sec.words + 'w'));
      li.onclick = () => scrollToSection(sec.id);
      ul.appendChild(li);
    });
  }

  function scrollToSection(id) {
    const h = document.getElementById('sec-' + id);
    if (h) h.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function scrollToSentence(sid) {
    const sp = document.querySelector(`.sent[data-sid="${sid}"]`);
    if (!sp) return;
    sp.scrollIntoView({ behavior: 'smooth', block: 'center' });
    selectSentence(sp);
  }

  /* ---------------- sentence selection ---------------- */
  function selectSentence(span) {
    $$('.sent.active').forEach(x => x.classList.remove('active'));
    span.classList.add('active');
    S.activeSent = span;
    const dock = $('#sentenceDock');
    dock.hidden = false;
    $('#dockText').textContent = span.textContent;
    speak(span.textContent);
  }
  $('#dockSpeak').onclick = () => { if (S.activeSent) speak(S.activeSent.textContent); };
  $('#dockCopy').onclick = () => {
    if (!S.activeSent) return;
    navigator.clipboard.writeText(S.activeSent.textContent).then(() => toast('已复制句子'));
  };
  $('#dockClose').onclick = () => {
    $('#sentenceDock').hidden = true;
    if (S.activeSent) S.activeSent.classList.remove('active');
    S.activeSent = null;
  };

  /* ---------------- word popover ---------------- */
  let popWord = null;
  function showPopover(word, target) {
    const info = (S.doc.lexicon && S.doc.lexicon[word]) || {};
    const pop = $('#popover');
    pop.innerHTML = '';
    pop.appendChild(el('div', 'pw', word));
    const ipa = info.ipa ? '/' + info.ipa + '/' : '';
    pop.appendChild(el('div', 'pp', ipa + (info.level ? '  ·  ' + info.level : '')));
    pop.appendChild(el('div', 'pz', info.zh || '离线词典暂未收录，试试上下文或右侧例句。'));

    const row = el('div', 'prow');
    const bSpeak = el('button', 'mini', '🔊 美音');
    bSpeak.onclick = e => { e.stopPropagation(); speak(word, 0.85); };
    const bMark = el('button', 'mini', S.known.has(word) ? '✓ 已掌握' : '标记已掌握');
    bMark.onclick = e => {
      e.stopPropagation();
      if (S.known.has(word)) S.known.delete(word); else S.known.add(word);
      localStorage.setItem('pl_known', JSON.stringify(Array.from(S.known)));
      wbSet(word, S.known.has(word) ? 'known' : null);
      $$('.w[data-w="' + cssEscape(word) + '"]').forEach(x => x.classList.toggle('known', S.known.has(word)));
      bMark.textContent = S.known.has(word) ? '✓ 已掌握' : '标记已掌握';
      renderPanel();
    };
    const bStar = el('button', 'mini', '⭐ 收藏');
    bStar.onclick = e => { e.stopPropagation(); toggleBookmark(word); };
    const aYou = el('a', 'mini', 'YouGlish');
    aYou.href = 'https://youglish.com/pronounce/' + encodeURIComponent(word) + '/english/us';
    aYou.target = '_blank';
    aYou.rel = 'noopener';
    aYou.style.textDecoration = 'none';
    aYou.style.display = 'inline-block';
    row.append(bSpeak, bMark, bStar, aYou);
    if (S.eudic.configured) {
      const bEu = el('button', 'mini', '加入欧路');
      bEu.onclick = e => { e.stopPropagation(); addToEudic([{ word: word }]); };
      row.appendChild(bEu);
    }
    pop.appendChild(row);
    pop.hidden = false;
    const r = target.getBoundingClientRect();
    const w = 292;
    let left = Math.min(window.innerWidth - w - 12, Math.max(12, r.left - 30));
    let top = r.bottom + 8;
    if (top + 220 > window.innerHeight) top = Math.max(12, r.top - 214);
    pop.style.left = left + 'px';
    pop.style.top = top + 'px';
    popWord = word;
  }
  function cssEscape(s) { return s.replace(/"/g, '\\"'); }
  function hidePopover() { $('#popover').hidden = true; popWord = null; }

  function wbLoad() {
    try { return JSON.parse(localStorage.getItem('pl_wordbook') || '{}'); } catch (e) { return {}; }
  }
  function wbSave(o) { localStorage.setItem('pl_wordbook', JSON.stringify(o)); }
  function wbInfo(word) {
    return (S.doc && S.doc.lexicon && S.doc.lexicon[word]) || {};
  }
  function wbSet(word, state) {
    const o = wbLoad();
    if (!state) { delete o[word]; wbSave(o); return; }
    const info = wbInfo(word);
    o[word] = {
      word: word,
      state: state,
      ts: Date.now(),
      ipa: info.ipa || '',
      zh: info.zh || '',
      level: info.level || '',
      docId: S.doc ? S.doc.id : '',
      doc: S.doc ? S.doc.title : '',
    };
    wbSave(o);
  }
  function wbCount(state) {
    return Object.values(wbLoad()).filter(x => x.state === state).length;
  }
  function migrateWordbook() {
    const o = wbLoad();
    Array.from(S.known).forEach(w => { if (!o[w]) o[w] = { word: w, state: 'known', ts: Date.now() }; });
    Object.keys(localStorage).filter(k => k.indexOf('pl_bm_') === 0).forEach(k => {
      let arr = [];
      try { arr = JSON.parse(localStorage.getItem(k) || '[]'); } catch (e) {}
      arr.forEach(w => { if (!o[w]) o[w] = { word: w, state: 'bm', ts: Date.now(), docId: k.slice(6) }; });
    });
    wbSave(o);
  }

  function openWordbook(initial) {
    let tab = initial || 'bm';
    const render = () => {
      const o = wbLoad();
      const all = Object.values(o);
      const items = all.filter(x => x.state === tab).sort((a, b) => (b.ts || 0) - (a.ts || 0));
      const q = (S.wbQuery || '').toLowerCase();
      const shown = items.filter(x => !q || x.word.includes(q) || (x.zh || '').toLowerCase().includes(q));
      const parts = [];
      parts.push('<h2>我的生词本</h2>');
      parts.push('<div class="wb-tabs">');
      parts.push('<button class="chip ' + (tab === 'bm' ? 'active' : '') + '" data-wbt="bm">收藏 ' + all.filter(x => x.state === 'bm').length + '</button>');
      parts.push('<button class="chip ' + (tab === 'known' ? 'active' : '') + '" data-wbt="known">已掌握 ' + all.filter(x => x.state === 'known').length + '</button>');
      parts.push('</div>');
      parts.push('<input class="search" id="wbSearch" placeholder="搜索单词 / 释义…" value="' + esc(S.wbQuery || '') + '">');
      parts.push('<div class="wb-list">');
      if (!shown.length) parts.push('<p class="muted small">这里还是空的。读论文时点单词，选「收藏」或「标记已掌握」。</p>');
      shown.forEach(x => {
        parts.push('<div class="wb-row" data-w="' + esc(x.word) + '">');
        parts.push('<div class="wb-main"><span class="wb-w">' + esc(x.word) + '</span>');
        if (x.ipa) parts.push('<span class="wb-p">/' + esc(x.ipa) + '/</span>');
        if (x.zh) parts.push('<div class="wb-z">' + esc(x.zh.slice(0, 60)) + '</div>');
        if (x.doc) parts.push('<div class="wb-d">' + esc(x.doc) + '</div>');
        parts.push('</div>');
        parts.push('<div class="wb-acts"><button class="mini" data-act="speak">🔊</button><button class="mini" data-act="del">移除</button></div>');
        parts.push('</div>');
      });
      parts.push('</div>');
      parts.push('<div class="vbtns" style="margin-top:12px"><button class="btn" id="wbExport">导出 CSV</button></div>');
      $('#modalBody').innerHTML = parts.join('');
      $$('#modalBody .wb-tabs .chip').forEach(b => { b.onclick = () => { tab = b.dataset.wbt; S.wbQuery = ''; render(); }; });
      const inp = $('#wbSearch');
      if (inp) { inp.oninput = () => { S.wbQuery = inp.value; const pos = inp.selectionStart; render(); const again = $('#wbSearch'); if (again) { again.focus(); again.setSelectionRange(pos, pos); } }; }
      $$('#modalBody .wb-row').forEach(row => {
        const w = row.dataset.w;
        row.querySelector('[data-act="speak"]').onclick = () => speak(w, 0.85);
        row.querySelector('[data-act="del"]').onclick = () => { wbSet(w, null); render(); };
      });
      const ex = $('#wbExport');
      if (ex) ex.onclick = () => {
        const rows = [['word', 'ipa', 'zh', 'state', 'doc']].concat(items.map(x => [x.word, x.ipa || '', (x.zh || '').replace(/"/g, '""'), x.state, x.doc || '']));
        const csv = rows.map(r => r.map(v => '"' + String(v) + '"').join(',')).join('\n');
        const a = document.createElement('a');
        a.href = 'data:text/csv;charset=utf-8,\ufeff' + encodeURIComponent(csv);
        a.download = 'paperlingo-wordbook-' + tab + '.csv';
        a.click();
      };
    };
    $('#modal').hidden = false;
    render();
  }

  function toggleBookmark(word) {
    const key = 'pl_bm_' + S.doc.id;
    const arr = JSON.parse(localStorage.getItem(key) || '[]');
    const i = arr.indexOf(word);
    if (i >= 0) { arr.splice(i, 1); toast('已取消收藏'); wbSet(word, null); }
    else { arr.push(word); toast('已收藏'); wbSet(word, 'bm'); }
    localStorage.setItem(key, JSON.stringify(arr));
    renderPanel();
  }
  function bookmarks() {
    return JSON.parse(localStorage.getItem('pl_bm_' + (S.doc ? S.doc.id : '')) || '[]');
  }

  /* ---------------- events on paper ---------------- */
  $('#paper').addEventListener('click', e => {
    const w = e.target.closest('.w');
    if (w) {
      e.stopPropagation();
      showPopover(w.dataset.w, w);
      return;
    }
    const s = e.target.closest('.sent');
    if (s) { hidePopover(); selectSentence(s); }
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('#popover') && !e.target.closest('.w')) hidePopover();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { hidePopover(); closeModal(); }
  });
  window.addEventListener('scroll', hidePopover, true);

  /* ---------------- tabs ---------------- */
  $('#tabs').addEventListener('click', e => {
    const b = e.target.closest('.tab');
    if (!b) return;
    S.tab = b.dataset.tab;
    $$('.tab').forEach(t => t.classList.toggle('active', t === b));
    $$('.panel').forEach(p => p.classList.toggle('active', p.dataset.panel === S.tab));
    renderPanel();
  });

  function panelBox(name) { return $('.panel[data-panel="' + name + '"]'); }
  function renderTab() {
    $$('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === S.tab));
    $$('.panel').forEach(p => p.classList.toggle('active', p.dataset.panel === S.tab));
    renderPanel();
  }

  function renderPanel() {
    if (!S.doc) return;
    if (S.tab === 'vocab') renderVocab();
    else if (S.tab === 'chunks') renderChunks();
    else if (S.tab === 'patterns') renderPatterns();
    else if (S.tab === 'structure') renderStructure();
    else if (S.tab === 'style') renderStyle();
    else if (S.tab === 'export') renderExport();
  }

  /* ---------------- vocabulary panel ---------------- */
  function renderVocab() {
    const box = panelBox('vocab');
    box.innerHTML = '';
    const bar = el('div', 'panel-bar');
    const filters = [['all', '全部'], ['high', '高频'], ['kaoyan', '考研'], ['toefl', '托福'], ['gre', 'GRE'], ['bm', '收藏'], ['known', '已掌握']];
    filters.forEach(([k, label]) => {
      const c = el('button', 'chip' + (S.filter === k ? ' active' : ''), label);
      c.onclick = () => { S.filter = k; renderVocab(); };
      bar.appendChild(c);
    });
    const search = el('input', 'search');
    search.placeholder = '搜索词 / 释义…';
    search.value = S.q;
    search.oninput = () => {
      S.q = search.value.trim().toLowerCase();
      S.searchFocus = true;
      renderVocab();
    };

    const list = el('div');
    const bms = new Set(bookmarks());
    (S.doc.vocab || []).forEach((v, idx) => {
      if (S.filter === 'high' && v.count < 5) return;
      if (S.filter === 'bm' && !bms.has(v.w)) return;
      if (S.filter === 'known' && !S.known.has(v.w)) return;
      if (['kaoyan', 'toefl', 'gre'].includes(S.filter) && !(v.tags || []).includes(S.filter)) return;
      if (S.q && !(v.w.includes(S.q) || (v.zh || '').toLowerCase().includes(S.q))) return;

      const item = el('div', 'vocab-item');
      item.id = 'voc-' + idx;
      const left = el('div');
      const line = el('div');
      line.appendChild(el('span', 'vw', v.w));
      line.appendChild(document.createTextNode(' '));
      if (v.ipa) line.appendChild(el('span', 'vp', '/' + v.ipa + '/'));
      left.appendChild(line);
      const zh = el('div', 'muted small', (v.zh || '').slice(0, 46));
      left.appendChild(zh);
      item.appendChild(left);
      const lvl = el('span', 'level ' + (v.tags && v.tags[0] ? v.tags[0] : ''), v.level || '');
      item.appendChild(lvl);
      item.appendChild(el('span', 'vc', '×' + v.count));

      item.onclick = () => {
        if (item.classList.contains('open')) { item.classList.remove('open'); const d = item.nextElementSibling; if (d && d.classList.contains('vdetail')) d.remove(); return; }
        item.classList.add('open');
        const d = buildVocabDetail(v);
        item.after(d);
        speak(v.w, 0.85);
      };
      list.appendChild(item);
    });
    if (!list.children.length) list.appendChild(el('p', 'muted small', '没有符合条件的词。'));
    box.append(bar, search, list);
    if (S.searchFocus) {
      S.searchFocus = false;
      search.focus();
      search.setSelectionRange(search.value.length, search.value.length);
    }
  }

  function buildVocabDetail(v) {
    const d = el('div', 'vdetail');
    const ipa = v.ipa ? '/' + v.ipa + '/' : '（无音标）';
    d.appendChild(el('div', 'pp', ipa + '   ' + (v.level || '')));
    d.appendChild(el('div', 'zh', v.zh || '离线词典暂无中文释义'));
    if (v.ex) {
      const ex = el('div', 'ex');
      ex.textContent = v.ex.text;
      ex.onclick = () => scrollToSentence(v.ex.sid);
      d.appendChild(ex);
    }
    const btns = el('div', 'vbtns');
    const b1 = el('button', 'mini', '🔊 美音');
    b1.onclick = e => { e.stopPropagation(); speak(v.w, 0.85); };
    const b2 = el('button', 'mini', '🔊 例句');
    b2.onclick = e => { e.stopPropagation(); if (v.ex) speak(v.ex.text); };
    const b3 = el('button', 'mini', S.known.has(v.w) ? '✓ 已掌握' : '标记已掌握');
    b3.onclick = e => {
      e.stopPropagation();
      if (S.known.has(v.w)) S.known.delete(v.w); else S.known.add(v.w);
      localStorage.setItem('pl_known', JSON.stringify(Array.from(S.known)));
      wbSet(v.w, S.known.has(v.w) ? 'known' : null);
      b3.textContent = S.known.has(v.w) ? '✓ 已掌握' : '标记已掌握';
      $$('.w[data-w="' + cssEscape(v.w) + '"]').forEach(x => x.classList.toggle('known', S.known.has(v.w)));
    };
    const b4 = el('button', 'mini', '⭐ 收藏');
    b4.onclick = e => { e.stopPropagation(); toggleBookmark(v.w); };
    btns.append(b1, b2, b3, b4);
    if (S.eudic.configured) {
      const b5 = el('button', 'mini', '加入欧路生词本');
      b5.onclick = e => { e.stopPropagation(); addToEudic([{ word: v.w, exp: (v.zh || '') + (v.ex ? '\n' + v.ex.text : '') }]); };
      btns.appendChild(b5);
    }
    d.appendChild(btns);
    return d;
  }

  /* ---------------- chunks ---------------- */
  function renderChunks() {
    const box = panelBox('chunks');
    box.innerHTML = '';
    box.appendChild(el('p', 'muted small', '点任意词伙，原文中的例句会跳到眼前。'));

    const groups = [
      ['高频语块（3–5 词）', S.doc.chunks.bundles, '这是母语者成块调用的表达，直接背整块，不要拆。'],
      ['动词 + 介词', S.doc.chunks.verbs, '介词决定意思：account for ≠ account of。'],
      ['形容词 + 名词', S.doc.chunks.adjnoun, '学术写作的“评价性搭配”，换掉形容词就换了立场。'],
    ];
    groups.forEach(([title, items, hint]) => {
      box.appendChild(el('div', 'sec-label', title));
      box.appendChild(el('p', 'muted small', hint));
      (items || []).forEach(it => {
        const row = el('div', 'chunk-row');
        row.appendChild(el('span', 'chunk-text', it.text));
        row.appendChild(el('span', 'chunk-count', '×' + it.count));
        row.onclick = () => { if (it.sids && it.sids[0]) scrollToSentence(it.sids[0]); speak(it.text, 0.85); };
        box.appendChild(row);
      });
    });
  }

  /* ---------------- patterns ---------------- */
  function renderPatterns() {
    const box = panelBox('patterns');
    box.innerHTML = '';
    const intro = el('p', 'muted small', '句型不是模板，是“论证动作”。先看它在做什么，再看骨架，最后换掉内容。');
    box.appendChild(intro);
    (S.doc.patterns || []).forEach(p => {
      const card = el('div', 'pattern-card');
      const top = el('div', 'pattern-top');
      top.appendChild(el('span', 'cat', p.cat));
      top.appendChild(el('span', 'pname', p.name));
      card.appendChild(top);
      card.appendChild(el('div', 'skel', p.skeleton));
      card.appendChild(el('div', 'note', p.note));
      (p.hits || []).slice(0, 2).forEach(h => {
        const hit = el('div', 'hit', h.text);
        hit.onclick = () => scrollToSentence(h.sid);
        card.appendChild(hit);
      });
      const btn = el('button', 'mini', '🔊 读例句');
      btn.style.marginTop = '8px';
      btn.onclick = () => { if (p.hits[0]) speak(p.hits[0].text); };
      card.appendChild(btn);
      box.appendChild(card);
    });
    if (!(S.doc.patterns || []).length) box.appendChild(el('p', 'muted small', '这篇没有匹配到内置句型库，可到“词伙”里看表达。'));
  }

  /* ---------------- structure ---------------- */
  function renderStructure() {
    const box = panelBox('structure');
    box.innerHTML = '';
    const st = S.doc.structure;
    const tree = st.tree || [];

    const hero = el('div', 'st-hero');
    hero.appendChild(el('div', 'sec-label', '一句话看懂这篇论文'));
    if (st.thesis) {
      const p = el('p', 'st-thesis', st.thesis.text);
      p.onclick = () => scrollToSentence(st.thesis.id);
      hero.appendChild(p);
    }
    const terms = el('div', 'st-terms');
    (S.doc.vocab || []).slice(0, 8).forEach(v => {
      const c = el('button', 'pill', v.w);
      c.onclick = () => { S.tab = 'vocab'; renderTab(); showPopover(v.w, c); };
      terms.appendChild(c);
    });
    hero.appendChild(terms);
    box.appendChild(hero);

    box.appendChild(el('div', 'sec-label', '章节结构 · 点标题展开 / 收起'));
    const wrap = el('div', 'tree');
    tree.forEach((node, i) => wrap.appendChild(renderNode(node, String(i + 1), 1)));
    box.appendChild(wrap);

    box.appendChild(el('div', 'sec-label', '全文逻辑分布'));
    const moves = st.moves || [];
    const total = moves.reduce((n, m) => n + m.count, 0) || 1;
    const bar = el('div', 'moves');
    moves.forEach(m => {
      const seg = el('span');
      seg.style.background = m.color;
      seg.style.width = (m.count / total * 100) + '%';
      seg.title = m.label + ' ' + m.count;
      bar.appendChild(seg);
    });
    box.appendChild(bar);
    const legend = el('div', 'legend');
    moves.forEach(m => {
      const sp = el('span');
      const i = el('i'); i.style.background = m.color;
      sp.appendChild(i);
      sp.appendChild(document.createTextNode(`${m.label} ${m.count}`));
      legend.appendChild(sp);
    });
    box.appendChild(legend);

    const details = el('details', 'st-more');
    details.appendChild(el('summary', null, '连接词与每节首尾句'));
    (st.skeleton || []).forEach(sk => {
      const d = el('div', 'skel-item');
      d.appendChild(el('h4', null, sk.heading));
      const o = el('p', null, '开：' + sk.open.text);
      o.style.cursor = 'pointer'; o.onclick = () => scrollToSentence(sk.open.sid);
      const c = el('p', null, '收：' + sk.close.text);
      c.style.cursor = 'pointer'; c.style.marginTop = '5px'; c.onclick = () => scrollToSentence(sk.close.sid);
      d.appendChild(o); d.appendChild(c);
      details.appendChild(d);
    });
    (st.connectives || []).forEach(c => {
      const row = el('div', 'chunk-row');
      row.appendChild(el('span', 'chunk-text', c.text));
      row.appendChild(el('span', 'level', c.func));
      row.appendChild(el('span', 'muted small', c.zh));
      row.appendChild(el('span', 'chunk-count', '×' + c.count));
      row.onclick = () => scrollToSentence(c.sid);
      details.appendChild(row);
    });
    box.appendChild(details);
  }

  function renderNode(node, num, depth) {
    const d = el('div', 'tnode depth-' + depth);
    const row = el('div', 'trow');
    const caret = el('span', 'tcaret', '▸');
    row.appendChild(caret);
    row.appendChild(el('span', 'tnum', num));
    row.appendChild(el('span', 'thead', node.heading));
    row.appendChild(el('span', 'tmeta', node.words + ' 词 · ' + node.sentences + ' 句'));
    d.appendChild(row);

    const body = el('div', 'tbody');
    body.hidden = depth > 1;

    if (node.claim) {
      const c = el('div', 'tclaim');
      c.appendChild(el('span', 'ckind', '核心观点'));
      const t = el('span', 'ctext', node.claim.text);
      t.onclick = e => { e.stopPropagation(); scrollToSentence(node.claim.sid); };
      c.appendChild(t);
      body.appendChild(c);
    }
    if (node.terms && node.terms.length) {
      const ts = el('div', 'tterms');
      node.terms.forEach(w => {
        const c = el('span', 'ttag', w);
        c.onclick = e => { e.stopPropagation(); showPopover(w, c); };
        ts.appendChild(c);
      });
      body.appendChild(ts);
    }
    if (node.points && node.points.length) {
      const ul = el('ul', 'tpoints');
      node.points.forEach(p => {
        const li = el('li');
        li.appendChild(el('span', 'pkind ' + p.kind, p.label));
        const t = el('span', 'ptext', p.text);
        t.onclick = e => { e.stopPropagation(); scrollToSentence(p.sid); };
        li.appendChild(t);
        ul.appendChild(li);
      });
      body.appendChild(ul);
    }
    if (node.children && node.children.length) {
      const kids = el('div', 'tchildren');
      node.children.forEach((c, i) => kids.appendChild(renderNode(c, num + '.' + (i + 1), depth + 1)));
      body.appendChild(kids);
    }
    d.appendChild(body);
    row.onclick = () => {
      body.hidden = !body.hidden;
      caret.textContent = body.hidden ? '▸' : '▾';
    };
    caret.textContent = body.hidden ? '▸' : '▾';
    return d;
  }

  /* ---------------- style ---------------- */
  function renderStyle() {
    const box = panelBox('style');
    box.innerHTML = '';
    const st = S.doc.style;

    const card = el('div', 'diff-card');
    card.appendChild(el('div', 'muted small', '阅读难度'));
    card.appendChild(el('div', 'diff-num', (st.level || '') + '  ' + Math.round((st.difficulty || 0) * 100) + '%'));
    const bar = el('div', 'diff-bar');
    const fill = el('i');
    fill.style.width = Math.round((st.difficulty || 0) * 100) + '%';
    bar.appendChild(fill);
    card.appendChild(bar);
    const tags = el('div', 'tags');
    (st.labels || []).forEach(l => tags.appendChild(el('span', 'tag', l)));
    card.appendChild(tags);
    box.appendChild(card);

    box.appendChild(el('div', 'sec-label', '风格指纹'));
    const table = el('table', 'fp');
    (st.fingerprint || []).forEach(f => {
      const tr = el('tr');
      tr.appendChild(el('td', null, f.name)).appendChild(el('div', 'h', f.hint));
      tr.appendChild(el('td', 'v', f.value));
      table.appendChild(tr);
    });
    box.appendChild(table);

    box.appendChild(el('div', 'sec-label', '代表句：模仿节奏，不要照抄'));
    (st.reps || []).forEach(r => {
      const d = el('div', 'rep');
      d.appendChild(el('div', 'lab', r.label));
      const p = el('p', null, r.text);
      p.style.cursor = 'pointer';
      p.onclick = () => { scrollToSentence(r.sid); speak(r.text); };
      d.appendChild(p);
      box.appendChild(d);
    });

    box.appendChild(el('div', 'sec-label', 'AI 风格复刻提示词'));
    box.appendChild(el('p', 'muted small', '复制到任意 AI（ChatGPT / Claude / DeepSeek），让它按这篇的风格写你自己的内容。'));
    const pre = el('pre', 'prompt', st.prompt || '');
    box.appendChild(pre);
    const btns = el('div', 'vbtns');
    const copy = el('button', 'btn primary', '复制提示词');
    copy.onclick = () => { navigator.clipboard.writeText(st.prompt || '').then(() => toast('已复制，去粘贴给 AI 吧')); };
    const dl = el('a', 'btn', '下载 .md');
    dl.href = '/api/export/' + S.doc.id + '/style.md';
    dl.style.textDecoration = 'none';
    btns.append(copy, dl);
    box.appendChild(btns);
  }

  /* ---------------- export ---------------- */
  function renderExport() {
    const box = panelBox('export');
    box.innerHTML = '';
    box.appendChild(el('p', 'muted small', '导出后可以直接进 Anki / Obsidian 复习，也可以发给 AI 继续加工。'));

    const items = [
      ['Anki 卡片（CSV）', '正面：单词 + 音标；背面：中文释义 + 原文例句。导入 Anki 时选 UTF-8。', '/api/export/' + S.doc.id + '/anki.csv', '下载 CSV'],
      ['精读笔记（Markdown）', '词汇表、词伙、句型、段落功能、风格提示词，一份完整学习单。', '/api/export/' + S.doc.id + '/notes.md', '下载 MD'],
      ['风格复刻提示词', '只包含风格指纹 + 词伙 + 句型 + 仿写任务。', '/api/export/' + S.doc.id + '/style.md', '下载 MD'],
    ];
    items.forEach(([t, d, href, label]) => {
      const c = el('div', 'export-card');
      c.appendChild(el('h4', null, t));
      c.appendChild(el('p', null, d));
      const a = el('a', 'btn primary', label);
      a.href = href;
      a.style.textDecoration = 'none';
      a.style.display = 'inline-block';
      c.appendChild(a);
      box.appendChild(c);
    });

    if (S.eudic.configured) {
      const c = el('div', 'export-card');
      c.appendChild(el('h4', null, '欧路词典生词本'));
      c.appendChild(el('p', null, '把当前这篇的 ' + (S.doc.vocab || []).length + ' 个重点词一次性加入欧路生词本（需先在设置里填 Token）。'));
      const b = el('button', 'btn primary', '全部加入欧路生词本');
      b.onclick = () => addToEudic((S.doc.vocab || []).map(v => ({ word: v.w, exp: (v.zh || '') + (v.ex ? '\n' + v.ex.text : '') })));
      c.appendChild(b);
      box.appendChild(c);
    } else {
      const c = el('div', 'export-card');
      c.appendChild(el('h4', null, '欧路词典生词本（可选）'));
      c.appendChild(el('p', null, '欧路有 OpenAPI：填入个人 Token 后，可以把词一键同步到欧路生词本，手机端直接背。'));
      const b = el('button', 'btn', '去设置 Token');
      b.onclick = openSettings;
      c.appendChild(b);
      box.appendChild(c);
    }
  }

  /* ---------------- upload ---------------- */
  async function uploadFiles(files) {
    const pdfs = Array.from(files).filter(f => /\.pdf$/i.test(f.name));
    if (!pdfs.length) { toast('请选择 PDF 文件'); return; }
    for (const f of pdfs) {
      showOverlay('正在解析：' + f.name);
      try {
        const fd = new FormData();
        fd.append('file', f, f.name);
        const res = await fetch('/api/upload', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || '上传失败');
        await loadLibrary();
        await openDoc(data.id);
        if (data.warnings && data.warnings.length) toast(data.warnings[0], 6000);
      } catch (e) {
        toast('解析失败：' + e.message, 5000);
      } finally { hideOverlay(); }
    }
  }
  $('#btnUpload').onclick = () => $('#fileInput').click();
  $('#fileInput').onchange = e => { uploadFiles(e.target.files); e.target.value = ''; };
  $('#drop').onclick = () => $('#fileInput').click();

  let dragDepth = 0;
  window.addEventListener('dragenter', e => { e.preventDefault(); dragDepth++; document.body.classList.add('dragging'); if (!S.doc) $('#drop') && $('#drop').classList.add('over'); });
  window.addEventListener('dragover', e => { e.preventDefault(); });
  window.addEventListener('dragleave', e => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) document.body.classList.remove('dragging'); });
  window.addEventListener('drop', e => {
    e.preventDefault();
    dragDepth = 0;
    document.body.classList.remove('dragging');
    if ($('#drop')) $('#drop').classList.remove('over');
    if (e.dataTransfer && e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
  });

  /* ---------------- theme / help / settings ---------------- */
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t === 'dark' ? 'dark' : 'light');
    localStorage.setItem('pl_theme', t);
  }
  applyTheme(localStorage.getItem('pl_theme') || 'light');
  $('#btnTheme').onclick = () => applyTheme((localStorage.getItem('pl_theme') || 'light') === 'dark' ? 'light' : 'dark');

  function openModal(html) {
    $('#modalBody').innerHTML = html;
    $('#modal').hidden = false;
  }
  function closeModal() { $('#modal').hidden = true; }
  $('#modalClose').onclick = closeModal;
  $('#modal').addEventListener('click', e => { if (e.target === $('#modal')) closeModal(); });

  $('#btnWords').onclick = () => openWordbook();

  $('#btnHelp').onclick = () => openModal(`
    <h2>怎么用</h2>
    <ol>
      <li><b>导入 PDF</b>：拖进来或点左上角。解析在本机完成，不上传云端。</li>
      <li><b>读原文</b>：点任意单词看音标 / 释义 / 发音；点句子会朗读并出现在右上角。</li>
      <li><b>四条学习线</b>：
        <ul>
          <li><b>词汇</b>：按“学习价值”排序，不是按出现次数。</li>
          <li><b>词伙</b>：语块、动词+介词、形容词+名词。</li>
          <li><b>句型</b>：每张卡是“论证动作 + 骨架 + 原文实例”。</li>
          <li><b>结构</b>：段落功能地图、连接词、每节的开头与收尾。</li>
        </ul>
      </li>
      <li><b>风格</b>：一键复制提示词，让 AI 按这篇的语感写你的内容。</li>
      <li><b>复习</b>：导出 Anki CSV / Markdown；已掌握的词会在原文里变淡。</li>
    </ol>
    <h3>美式发音</h3>
    <p>默认用系统英文语音（en-US）。想听真人发音，点单词卡里的 YouGlish。</p>
    <h3>欧路词典（可选）</h3>
    <p>在设置里填入欧路 OpenAPI Token，就能把生词一键同步到欧路生词本。Token 只保存在本机 <code>config.json</code>。</p>
  `);

  async function openSettings() {
    let status = { configured: false, error: '' };
    try { status = await api('/api/eudic/status'); } catch (e) {}
    openModal(`
      <h2>设置</h2>
      <h3>朗读</h3>
      <p>语速 <input type="range" id="rate" min="0.6" max="1.2" step="0.02" value="${S.rate}"> <span id="rateVal">${S.rate.toFixed(2)}</span></p>
      <h3>欧路词典 OpenAPI</h3>
      <p>${status.configured ? '已配置。' : '未配置。'} Token 在 <a href="https://my.eudic.net/OpenAPI/Authorization" target="_blank" rel="noopener">欧路开放平台</a> 获取，格式 <code>NIS xxxx</code>。</p>
      <div class="field"><input id="eudicToken" placeholder="NIS ..." value=""><button class="btn primary" id="eudicSave">保存并测试</button></div>
      <p class="muted small" id="eudicMsg">${status.error ? esc(status.error) : ''}</p>
      <p class="muted small">说明：欧路 API 只支持生词本与笔记同步，不提供整篇论文的释义。词义与音标仍来自本机离线词典。</p>
    `);
    const rate = $('#rate');
    rate.oninput = () => { S.rate = parseFloat(rate.value); localStorage.setItem('pl_rate', String(S.rate)); $('#rateVal').textContent = S.rate.toFixed(2); };
    $('#eudicSave').onclick = async () => {
      const token = $('#eudicToken').value.trim();
      if (!token) return;
      $('#eudicMsg').textContent = '正在测试…';
      try {
        const r = await api('/api/eudic/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token }) });
        $('#eudicMsg').textContent = r.ok ? '连接成功，已保存。' : ('失败：' + (r.error || ''));
        if (r.ok) { S.eudic.configured = true; toast('欧路已连接'); }
      } catch (e) { $('#eudicMsg').textContent = '失败：' + e.message; }
    };
  }
  $('#btnSettings') && ($('#btnSettings').onclick = openSettings);

  async function addToEudic(words) {
    try {
      const r = await api('/api/eudic/add', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ words }) });
      toast(r.ok ? `已加入欧路：${r.added} 个词` : ('欧路同步失败：' + (r.error || '')));
    } catch (e) { toast('欧路同步失败：' + e.message); }
  }

  /* ---------------- overlay ---------------- */
  function showOverlay(text) { $('#overlayText').textContent = text || '处理中…'; $('#overlay').hidden = false; }
  function hideOverlay() { $('#overlay').hidden = true; }

  /* ---------------- boot ---------------- */
  (async function boot() {
    jslog('boot');
    await loadLibrary();
    migrateWordbook();
    try { S.eudic = await api('/api/eudic/status'); } catch (e) {}
    if (S.lib.length) {
      const id = S.lib.find(x => x.id === S.lastId) ? S.lastId : S.lib[0].id;
      await openDoc(id);
    } else {
      $('.layout').classList.add('no-doc');
    }
  })();
})();
