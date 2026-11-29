// Exam Practice: a small hash-routed single-page app. No build step, no server, no tracking.
// Practise (no clock): try it → see why → reproduce it on a twin question. Exam (clock on): the real format.

const $ = (sel, el = document) => el.querySelector(sel);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const app = $('#app');

let BANK, REG, SQL;
const DBS = {}, RESULTS = {};

async function load() {
  [BANK, REG] = await Promise.all([fetch('data/bank.json').then(r => r.json()), fetch('data/regression.json').then(r => r.json())]);
  BANK.byId = Object.fromEntries(BANK.questions.map(q => [q.id, q]));
  REG.byId = Object.fromEntries(REG.examples.map(e => [e.id, e]));
}
const result = qid => (RESULTS[qid] ||= fetch(`data/results/${qid}.json`).then(r => r.json()));
function db(fileId) {
  return (DBS[fileId] ||= (async () => {
    if (!SQL) SQL = await initSqlJs({ locateFile: f => `https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.10.3/${f}` });
    const buf = await fetch(BANK.files[fileId].db).then(r => r.arrayBuffer());
    return new SQL.Database(new Uint8Array(buf));
  })());
}

// ---------- routing ----------
const routes = [
  [/^$/, home],
  [/^dm$/, dmHub],
  [/^dm\/q\/(Q\d+)$/, dmPractice],
  [/^dm\/exam\/(E\d+)$/, dmExam],
  [/^di$/, diHub],
  [/^di\/q\/(REG\d+)\/(\d)$/, diPractice],
  [/^di\/exam\/(REG\d+)$/, diExam],
];
let timer = null;
function route() {
  if (timer) { clearInterval(timer); timer = null; }
  const [path, query] = location.hash.replace(/^#\/?/, '').split('?');
  const params = new URLSearchParams(query || '');
  document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('on', path.startsWith(a.dataset.nav)));
  for (const [re, fn] of routes) { const m = path.match(re); if (m) { fn(...m.slice(1), params); window.scrollTo(0, 0); return; } }
  app.innerHTML = '<p>Page not found. <a href="#/">Home</a></p>';
}
const rnd = a => a[Math.floor(Math.random() * a.length)];

// ---------- home ----------
function home() {
  app.innerHTML = `
  <section class="intro">
    <h1>Oral exam practice</h1>
    <p class="lead">In the oral exam you get one <b>data manipulation exam</b> (Excel and SQL, 8 minutes) and one <b>data interpretation exam</b> (regression, 5 minutes). Every question here is one that can come up.</p>
    <p class="lead">Practise first, without a clock. For each question you <b>try it</b>, see <b>why</b> the answer is what it is, then <b>reproduce it</b> on a twin question on your own. When you can reproduce it, take a timed exam.</p>
  </section>
  <div class="areas">
    <section class="area">
      <h2>Data manipulation</h2>
      <p>Excel and SQL questions on the course datasets.</p>
      <div class="two">
        <a class="btn primary" href="#/dm">Practise <span>no clock</span></a>
        <a class="btn secondary" href="#/dm/exam/${rnd(BANK.exams).id}">Take a timed exam <span>8 min</span></a>
      </div>
    </section>
    <section class="area">
      <h2>Data interpretation</h2>
      <p>Read a regression output: predict, interpret, explain.</p>
      <div class="two">
        <a class="btn primary" href="#/di">Practise <span>no clock</span></a>
        <a class="btn secondary" href="#/di/exam/${rnd(REG.examples).id}">Take a timed exam <span>5 min</span></a>
      </div>
    </section>
  </div>
  <ol class="loop">
    <li><span>1</span><b>Try it</b> Do the question in Excel or SQL. Paste your result, or run your SQL right here.</li>
    <li><span>2</span><b>See why</b> The steps, the reason behind each one, and the mistake most people make.</li>
    <li><span>3</span><b>Reproduce it</b> A twin question: same skill, different detail, no help. Checked against an answer computed from the data.</li>
  </ol>`;
}

// ---------- data manipulation: list ----------
function dmHub(params) {
  const subj = params.get('s') || '', file = params.get('f') || '';
  const qs = BANK.questions.filter(q => (!subj || q.subject === subj) && (!file || q.fileId === file));
  const files = Object.entries(BANK.files).filter(([, f]) => !subj || f.subject === subj);
  const href = (s, f) => `#/dm?${new URLSearchParams({ ...(s && { s }), ...(f && { f }) })}`;
  app.innerHTML = `
  <div class="head">
    <div><h1>Data manipulation · practise</h1><p class="muted">No clock. Pick any question: you’ll try it, see why, then reproduce it.</p></div>
    <a class="btn secondary" href="#/dm/exam/${rnd(BANK.exams).id}">Take a timed exam instead</a>
  </div>
  <div class="filters">
    <div class="seg">${[['', 'All'], ['Excel', 'Excel'], ['SQL', 'SQL']].map(([v, l]) => `<a class="${v === subj ? 'on' : ''}" href="${href(v, '')}">${l}</a>`).join('')}</div>
    <select onchange="location.hash=this.value">
      <option value="${href(subj, '')}">All datasets</option>
      ${files.map(([id, f]) => `<option value="${href(subj, id)}" ${id === file ? 'selected' : ''}>${esc(f.name)}</option>`).join('')}
    </select>
    <span class="muted small">${qs.length} questions</span>
  </div>
  <ul class="qlist">${qs.map(q => `<li><a href="#/dm/q/${q.id}?${params}"><span class="qid">${q.id}</span><span class="qp">${esc(q.prompt)}</span><span class="tag">${q.subject}</span></a></li>`).join('')}</ul>`;
}

// ---------- shared: answer input + verdict ----------
function answerWidget(host, q) {
  const file = BANK.files[q.fileId];
  const canRun = q.subject === 'SQL' && file.db;
  host.innerHTML = `
    ${canRun ? `<div class="tabs"><button class="on" data-t="sql">Write SQL</button><button data-t="paste">Paste a result</button></div>` : ''}
    <div class="pane" data-p="sql" ${canRun ? '' : 'hidden'}>
      <textarea class="code" spellcheck="false" placeholder="SELECT …"></textarea>
      <div class="out"></div>
    </div>
    <div class="pane" data-p="paste" ${canRun ? 'hidden' : ''}>
      <textarea class="paste" spellcheck="false" placeholder="Select your result in ${q.subject === 'Excel' ? 'Excel' : 'DB Browser'}, copy it, and paste it here (header row or not, either is fine)."></textarea>
    </div>`;
  let mode = canRun ? 'sql' : 'paste';
  host.querySelectorAll('.tabs button').forEach(b => b.onclick = () => {
    mode = b.dataset.t;
    host.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('on', x === b));
    host.querySelectorAll('.pane').forEach(p => p.hidden = p.dataset.p !== mode);
  });
  return {
    async rows() {
      if (mode === 'paste') return Checker.parsePaste($('.paste', host).value);
      const out = $('.out', host), sql = $('.code', host).value.trim();
      if (!sql) return null;
      out.innerHTML = '<p class="muted small">Running on the database…</p>';
      try {
        const rows = Checker.fromSql((await db(q.fileId)).exec(sql));
        out.innerHTML = rows.length ? tableHtml(rows[0], rows.slice(1), 6) : '<p class="muted small">Your query returned no rows.</p>';
        return rows;
      } catch (e) { out.innerHTML = `<p class="bad small">SQL error: ${esc(e.message)}</p>`; return null; }
    },
  };
}
function tableHtml(cols, rows, limit = 10) {
  const more = rows.length > limit ? `<p class="muted small">${rows.length} rows in total, first ${limit} shown.</p>` : '';
  return `<div class="tablewrap"><table><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, limit).map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${more}`;
}
function verdictHtml(v) {
  if (v.correct) return `<div class="verdict ok"><b class="vt">Correct</b> <span>Your result matches the answer computed from the data${v.parts.some(p => p.label === 'Order') ? ', in the right order' : ''}.</span></div>`;
  const items = v.parts.map(p => {
    let body = p.detail ? ` ${esc(p.detail)}` : '';
    if (p.columns && !p.ok) body += `<ul class="cols">${p.columns.map(c => `<li class="${c.ok ? 'ok' : 'bad'}">${c.ok ? '✓' : '✗'} ${esc(c.name)}${c.ok ? '' : ` · ${esc(c.hint)}`}</li>`).join('')}</ul>`;
    if (p.missing) body += `${p.missing.length ? `<div class="small">Missing from yours:</div><ul class="rows">${p.missing.map(r => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}${p.extra.length ? `<div class="small">Not in the answer:</div><ul class="rows">${p.extra.map(r => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}`;
    return `<li class="${p.ok === false ? 'bad' : 'ok'}"><b>${p.ok === false ? '✗' : '✓'} ${esc(p.label)}.</b>${body}</li>`;
  }).join('');
  return `<div class="verdict ${v.correct ? 'ok' : 'bad'}"><b class="vt">${v.correct ? 'Correct' : 'Not quite'}</b><ul>${items}</ul></div>`;
}
async function checkInto(widget, q, box) {
  box.innerHTML = '<p class="muted small">Checking…</p>';
  const rows = await widget.rows();
  if (!rows || !rows.length) { box.innerHTML = '<p class="bad small">Nothing to check yet: write a query or paste a result.</p>'; return null; }
  const v = Checker.compare(await result(q.id), rows);
  box.innerHTML = verdictHtml(v);
  return v;
}

// ---------- data manipulation: practise one question ----------
async function dmPractice(qid, params) {
  const q = BANK.byId[qid]; if (!q) return app.innerHTML = '<p>Unknown question.</p>';
  const file = BANK.files[q.fileId], twin = q.twin && BANK.byId[q.twin];
  const back = `#/dm?${new URLSearchParams([...params].filter(([k]) => k === 's' || k === 'f'))}`;
  const list = BANK.questions.filter(x => (!params.get('s') || x.subject === params.get('s')) && (!params.get('f') || x.fileId === params.get('f')));
  const i = list.findIndex(x => x.id === qid);
  const go = j => list[j] ? `#/dm/q/${list[j].id}?${params}` : '';
  const dataLine = f => `<p class="data">Data: <a href="${f.download}" download>${esc(f.name)}</a>${f.sheet ? ` · sheets: ${esc(f.sheet)}` : ''}</p>${f.context ? `<p class="small muted">${esc(f.context)}</p>` : ''}`;

  app.innerHTML = `
  <p class="crumb"><a href="${back}">← All questions</a></p>
  <header class="qhead">
    <p class="eyebrow">${q.id} · ${q.subject} · about ${Math.max(1, Math.round(q.seconds / 60))} min in the exam</p>
    <h1>${esc(q.prompt)}</h1>
    ${dataLine(file)}
    ${q.prerequisiteIds.length ? `<p class="small">This builds on ${q.prerequisiteIds.map(p => `<a href="#/dm/q/${p}?${params}">${p}</a>`).join(', ')}.</p>` : ''}
  </header>

  <section class="stage" id="s1">
    <h2><span>1</span>Try it</h2>
    ${q.checkable ? `<div class="w1"></div>
      <div class="actions"><button class="primary c1">Check my answer</button><button class="ghost stuck">I’m stuck, show me why</button></div>
      <div class="v1"></div>`
      : `<p>Do it, and say out loud how you did it, as you would to the examiner. This one can’t be checked automatically.</p><div class="actions"><button class="primary stuck">Show me why</button></div>`}
  </section>

  <section class="stage locked" id="s2">
    <h2><span>2</span>Why this is the answer</h2>
    <p class="lockmsg muted">Opens when you’ve checked an answer, or pressed “I’m stuck”.</p>
    <div class="body" hidden>
      ${q.steps?.length ? `<ol class="steps">${q.steps.map(s => { const [a, b] = s.split(/\s+[-–—]\s+(.+)/); return `<li><b>${esc(a)}</b>${b ? `<span>${esc(b)}</span>` : ''}</li>`; }).join('')}</ol>` : `<p>${esc(q.how_to || '')}</p>`}
      ${q.pitfall ? `<p class="pitfall"><b>The common mistake:</b> ${esc(q.pitfall)}</p>` : ''}
      ${q.checkable ? `<details class="refres"><summary>See the correct result (${q.row_count} row${q.row_count === 1 ? '' : 's'})</summary><div class="ref"></div></details>` : ''}
      ${q.subject === 'SQL' && q.solution ? `<details><summary>See the SQL</summary><pre>${esc(q.solution)}</pre></details>` : ''}
      ${q.confidence && q.confidence !== 'high' && q.assumptions ? `<p class="unsure small"><b>Can be read more than one way.</b> ${esc(q.assumptions)}</p>` : ''}
    </div>
  </section>

  <section class="stage locked" id="s3">
    <h2><span>3</span>Now reproduce it</h2>
    <p class="lockmsg muted">Opens after step 2.</p>
    <div class="body" hidden>
      ${twin ? `<p class="muted small">Same skill, different detail. No hints this time.</p>
        <p class="twinq">${esc(twin.prompt)}</p>
        ${twin.fileId !== q.fileId ? dataLine(BANK.files[twin.fileId]) : ''}
        <div class="w3"></div>
        <div class="actions"><button class="primary c3">Check</button></div>
        <div class="v3"></div>`
      : `<p>There is no twin for this question. Try the next one.</p>`}
    </div>
  </section>

  <nav class="pager">${go(i - 1) ? `<a href="${go(i - 1)}">← Previous</a>` : '<span></span>'}<span class="muted small">${i + 1} of ${list.length}</span>${go(i + 1) ? `<a href="${go(i + 1)}">Next →</a>` : '<span></span>'}</nav>`;

  const open = id => { const s = $(id); if (!s.classList.contains('locked')) return; s.classList.remove('locked'); $('.lockmsg', s).remove(); $('.body', s).hidden = false; };
  const openWhy = () => { open('#s2'); open('#s3'); };
  if (q.checkable) {
    const w1 = answerWidget($('.w1'), q);
    $('.c1').onclick = async () => { if (await checkInto(w1, q, $('.v1'))) openWhy(); };
  }
  $('.stuck').onclick = () => { openWhy(); $('#s2').scrollIntoView({ behavior: 'smooth' }); };
  const det = $('.refres'); if (det) det.ontoggle = async () => { if (det.open && !$('.ref').innerHTML) { const r = await result(q.id); $('.ref').innerHTML = tableHtml(r.columns, r.rows, 10); } };
  if (twin) {
    const w3 = answerWidget($('.w3'), twin); let fails = 0;
    $('.c3').onclick = async () => {
      const v = await checkInto(w3, twin, $('.v3')); if (!v) return;
      if (v.correct) $('.v3').insertAdjacentHTML('beforeend', `<p class="win">You reproduced it on your own. That skill is yours. ${go(i + 1) ? `<a href="${go(i + 1)}">Next question →</a>` : ''}</p>`);
      else if (++fails >= 2) $('.v3').insertAdjacentHTML('beforeend', `<p class="small">Still stuck? Re-read step 2, or <a href="#/dm/q/${twin.id}">open this twin as its own question</a> to see its why.</p>`);
      else $('.v3').insertAdjacentHTML('beforeend', `<p class="small">Re-read step 2 above and try again.</p>`);
    };
  }
}

// ---------- data manipulation: timed exam ----------
function timerHtml(seconds) {
  return `<div class="timer"><span class="clock">${Math.floor(seconds / 60)}:00</span><button class="secondary start">Start the clock</button><span class="muted small">Download and open the files first: importing is part of the timed exam.</span></div>`;
}
function startTimer(seconds) {
  const clock = $('.clock'), t0 = Date.now(); $('.start').disabled = true;
  timer = setInterval(() => {
    const left = seconds - Math.floor((Date.now() - t0) / 1000), s = Math.abs(left);
    clock.textContent = `${left < 0 ? '+' : ''}${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    clock.classList.toggle('over', left < 0);
  }, 250);
}
function dmExam(eid) {
  const e = BANK.exams.find(x => x.id === eid); if (!e) return app.innerHTML = '<p>Unknown exam.</p>';
  const qs = e.questionIds.map(id => BANK.byId[id]);
  const files = [...new Set([e.excelFileId, e.sqlFileId])].map(f => BANK.files[f]);
  app.innerHTML = `
  <div class="head"><div><p class="eyebrow">Timed exam · ${e.id}</p><h1>Data manipulation exam</h1>
  <p>Files: ${files.map(f => `<a href="${f.download}" download>${esc(f.name)}</a>`).join(' · ')}</p></div>
  <a class="btn secondary" href="#/dm/exam/${rnd(BANK.exams).id}">Another exam</a></div>
  ${timerHtml(e.seconds)}
  <ol class="examqs">${qs.map((q, i) => `<li><p><span class="tag">${q.subject}</span> ${esc(q.prompt)}</p>${q.checkable ? `<div class="w" data-i="${i}"></div>` : '<p class="muted small">Answer this one out loud.</p>'}<div class="v" data-i="${i}"></div></li>`).join('')}</ol>
  <div class="actions"><button class="primary finish">Finish and check</button></div>`;
  const widgets = qs.map((q, i) => q.checkable ? answerWidget($(`.w[data-i="${i}"]`), q) : null);
  $('.start').onclick = () => startTimer(e.seconds);
  $('.finish').onclick = async () => {
    if (timer) { clearInterval(timer); timer = null; }
    let ok = 0, n = 0;
    for (const [i, q] of qs.entries()) {
      if (!widgets[i]) continue; n++;
      const box = $(`.v[data-i="${i}"]`), v = await checkInto(widgets[i], q, box);
      if (v?.correct) ok++;
      box.insertAdjacentHTML('beforeend', `<p class="small"><a href="#/dm/q/${q.id}">Practise this one: see why, then reproduce it →</a></p>`);
    }
    $('.finish').insertAdjacentHTML('afterend', `<p class="score"><b>${ok} of ${n}</b> correct.</p>`);
  };
}

// ---------- data interpretation ----------
function regBlock(ex, q) {
  const vars = Object.entries(ex.variables).map(([k, v]) => `<li><b>${esc(k)}</b>: ${v.definition ? esc(v.definition) : Object.entries(v.coding).map(([c, d]) => `${c} = ${esc(d)}`).join('; ')}${v.reference_group ? ` <span class="muted">(reference: ${esc(v.reference_group)})</span>` : ''}${v.applicable_range ? ` <span class="muted">· range ${v.applicable_range.join('–')}</span>` : ''}</li>`).join('');
  return `<ul class="vars">${vars}</ul><p class="eq">${esc(q.equation)}</p>${tableHtml(['', 'Term', 'Estimate', 'p-value'], q.coefficients.map(c => [c.parameter, c.term, c.estimate, c.p_value]), 10)}`;
}
const KIND = { prediction: 'Prediction', continuous: 'One coefficient', dummy: 'One coefficient', quadratic: 'Squared term', interaction: 'Interaction' };

function diHub() {
  app.innerHTML = `
  <div class="head">
    <div><h1>Data interpretation · practise</h1><p class="muted">No clock. Each case has four questions. Say your answer first, see why, then reproduce it on the same kind of question in another case.</p></div>
    <a class="btn secondary" href="#/di/exam/${rnd(REG.examples).id}">Take a timed exam instead</a>
  </div>
  <ul class="qlist">${REG.examples.map(e => `<li><a href="#/di/q/${e.id}/0"><span class="qid">${e.id}</span><span class="qp">${esc(e.title)}</span><span class="tag">4 questions</span></a></li>`).join('')}</ul>`;
}

function diPractice(exId, n) {
  const ex = REG.byId[exId]; if (!ex) return app.innerHTML = '<p>Unknown case.</p>';
  const k = +n, q = ex.questions[k];
  const idx = REG.examples.indexOf(ex), tex = REG.examples[(idx + 1) % REG.examples.length], tq = tex.questions[k];
  const check = kind => `<div class="checklist"><b>Did you say…</b>${(Regression.CHECKLIST[kind] || []).map(c => `<label><input type="checkbox"> ${esc(c)}</label>`).join('')}</div>`;
  app.innerHTML = `
  <p class="crumb"><a href="#/di">← All cases</a> · ${esc(ex.title)}</p>
  <div class="seg">${ex.questions.map((x, i) => `<a class="${i === k ? 'on' : ''}" href="#/di/q/${ex.id}/${i}">${i + 1}. ${KIND[x.model_type]}</a>`).join('')}</div>
  <header class="qhead">
    <p class="eyebrow">${q.id} · ${KIND[q.model_type]} · ${esc(ex.context)}</p>
    <h1>${esc(q.prompt)}</h1>
    ${regBlock(ex, q)}
  </header>

  <section class="stage" id="s1">
    <h2><span>1</span>Try it: say it first</h2>
    <p class="muted small">The exam is oral. Write (or say out loud) your answer before you look.</p>
    <textarea class="say" rows="4" placeholder="My answer: …"></textarea>
    <div class="actions"><button class="primary c1" disabled>Show me why</button><button class="ghost stuck">I’m stuck</button></div>
  </section>

  <section class="stage locked" id="s2">
    <h2><span>2</span>Why this is the answer</h2>
    <p class="lockmsg muted">Opens when you’ve written your answer, or pressed “I’m stuck”.</p>
    <div class="body" hidden>
      <div class="said" hidden><b>You said:</b> <span></span></div>
      ${q.answer.map(p => `<p>${esc(p)}</p>`).join('')}
      <div class="chartbox"></div>
      ${check(q.model_type)}
    </div>
  </section>

  <section class="stage locked" id="s3">
    <h2><span>3</span>Now reproduce it</h2>
    <p class="lockmsg muted">Opens after step 2.</p>
    <div class="body" hidden>
      <p class="muted small">The same kind of question in another case (${esc(tex.title)}). No hints this time.</p>
      <p class="twinq">${esc(tq.prompt)}</p>
      ${regBlock(tex, tq)}
      <textarea class="say2" rows="4" placeholder="My answer: …"></textarea>
      <div class="actions"><button class="primary c3" disabled>Compare with the model answer</button></div>
      <div class="v3"></div>
    </div>
  </section>
  <nav class="pager">${k > 0 ? `<a href="#/di/q/${ex.id}/${k - 1}">← Previous question</a>` : '<span></span>'}<span></span>${k < 3 ? `<a href="#/di/q/${ex.id}/${k + 1}">Next question →</a>` : `<a href="#/di/q/${tex.id}/0">Next case →</a>`}</nav>`;

  const open = id => { const s = $(id); if (!s.classList.contains('locked')) return; s.classList.remove('locked'); $('.lockmsg', s).remove(); $('.body', s).hidden = false; };
  let drawn = false;
  const openWhy = () => {
    open('#s2'); open('#s3');
    const said = $('.say').value.trim(); if (said) { $('.said').hidden = false; $('.said span').textContent = said; }
    if (!drawn) { Regression.chart($('.chartbox'), ex, q); drawn = true; }
    $('#s2').scrollIntoView({ behavior: 'smooth' });
  };
  $('.say').oninput = () => $('.c1').disabled = $('.say').value.trim().length < 10;
  $('.c1').onclick = openWhy; $('.stuck').onclick = openWhy;
  $('.say2').oninput = () => $('.c3').disabled = $('.say2').value.trim().length < 10;
  $('.c3').onclick = () => {
    $('.v3').innerHTML = `<div class="compare"><div><b>You said</b><p>${esc($('.say2').value)}</p></div><div><b>Model answer</b>${tq.answer.map(p => `<p>${esc(p)}</p>`).join('')}</div></div>${check(tq.model_type)}<p class="small">If your answer covers the checklist, you’ve reproduced it.</p>`;
  };
}

function diExam(exId) {
  const ex = REG.byId[exId]; if (!ex) return app.innerHTML = '<p>Unknown case.</p>';
  app.innerHTML = `
  <div class="head"><div><p class="eyebrow">Timed exam · ${ex.id}</p><h1>Data interpretation exam: ${esc(ex.title)}</h1><p class="muted small">${esc(ex.context)}</p></div>
  <a class="btn secondary" href="#/di/exam/${rnd(REG.examples).id}">Another exam</a></div>
  ${timerHtml(300)}
  <ol class="examqs">${ex.questions.map((q, i) => `<li><p><b>${esc(q.prompt)}</b></p>${regBlock(ex, q)}<textarea rows="3" data-i="${i}" placeholder="Your answer…"></textarea><div class="v" data-i="${i}"></div></li>`).join('')}</ol>
  <div class="actions"><button class="primary finish">Finish and show the answers</button></div>`;
  $('.start').onclick = () => startTimer(300);
  $('.finish').onclick = () => {
    if (timer) { clearInterval(timer); timer = null; }
    ex.questions.forEach((q, i) => {
      $(`.v[data-i="${i}"]`).innerHTML = `<div class="compare"><div><b>You said</b><p>${esc($(`textarea[data-i="${i}"]`).value) || '<i>nothing</i>'}</p></div><div><b>Model answer</b>${q.answer.map(p => `<p>${esc(p)}</p>`).join('')}</div></div><p class="small"><a href="#/di/q/${ex.id}/${i}">Practise this one: see why, then reproduce it →</a></p>`;
    });
  };
}

load().then(() => { window.addEventListener('hashchange', route); route(); })
  .catch(e => app.innerHTML = `<p class="bad">Could not load the questions: ${esc(e.message)}</p>`);
