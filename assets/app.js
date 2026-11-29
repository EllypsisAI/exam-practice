// Exam Practice: a small hash-routed single-page app. No build step, no server, no tracking.
// Learn first (no clock), practise with feedback, explain it back, then simulate the exam.

const $ = (sel, el = document) => el.querySelector(sel);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const app = $('#app');

let BANK, REG, SQL;                       // data, regression data, sql.js module
const DBS = {}, RESULTS = {};             // caches
const SESSION = {};                       // qid -> 'ok' | 'wrong' (this visit only; nothing is stored)

async function load() {
  [BANK, REG] = await Promise.all([fetch('data/bank.json').then(r => r.json()), fetch('data/regression.json').then(r => r.json())]);
  BANK.byId = Object.fromEntries(BANK.questions.map(q => [q.id, q]));
  REG.byId = Object.fromEntries(REG.examples.map(e => [e.id, e]));
}
async function result(qid) {
  if (!RESULTS[qid]) RESULTS[qid] = fetch(`data/results/${qid}.json`).then(r => r.json());
  return RESULTS[qid];
}
async function db(fileId) {
  if (DBS[fileId]) return DBS[fileId];
  DBS[fileId] = (async () => {
    if (!SQL) SQL = await initSqlJs({ locateFile: f => `https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.10.3/${f}` });
    const buf = await fetch(BANK.files[fileId].db).then(r => r.arrayBuffer());
    return new SQL.Database(new Uint8Array(buf));
  })();
  return DBS[fileId];
}

// ---------- routing ----------
const routes = [
  [/^$/, home],
  [/^learn$/, learnList],
  [/^q\/(Q\d+)$/, questionPage],
  [/^reg$/, regList],
  [/^reg\/(REG\d+)\/(\d)$/, regQuestion],
  [/^exam$/, examChooser],
  [/^exam\/m\/(E\d+)$/, examManip],
  [/^exam\/r\/(REG\d+)$/, examReg],
];
let currentTimer = null;
function route() {
  if (currentTimer) { clearInterval(currentTimer); currentTimer = null; }
  const [path, query] = location.hash.replace(/^#\/?/, '').split('?');
  const params = new URLSearchParams(query || '');
  document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('on', path.startsWith(a.dataset.nav) || (a.dataset.nav === 'learn' && path.startsWith('q/'))));
  for (const [re, fn] of routes) { const m = path.match(re); if (m) { fn(...m.slice(1), params); window.scrollTo(0, 0); return; } }
  app.innerHTML = '<p>Page not found. <a href="#/">Home</a></p>';
}

// ---------- home ----------
function home() {
  const n = BANK.questions.length, nc = BANK.questions.filter(q => q.checkable).length;
  app.innerHTML = `
  <section class="hero">
    <h1>Prepare for the oral exam in four steps</h1>
    <p class="lead">The exam asks you to do one data-manipulation exam (Excel + SQL, 8 minutes) and one regression-interpretation exam (5 minutes). These are the same questions. This site is built around how you actually learn them: <b>understand first, then practise with feedback, then explain it back, and only then put the clock on.</b></p>
  </section>
  <ol class="steps">
    <li><span class="n">1</span><div><b>Understand the skill.</b> ${n} questions, but only ${Object.keys(BANK.skills).length} skills behind them. Learn one skill at a time. No clock.</div></li>
    <li><span class="n">2</span><div><b>Practise with feedback.</b> Paste your Excel result or run your SQL, and it is <b>checked against a reference answer computed by code</b> (${nc} of ${n} questions). You see exactly what is off: rows, columns or order.</div></li>
    <li><span class="n">3</span><div><b>Explain it back.</b> The exam is oral. For regression you say your interpretation <i>before</i> you see the model answer, then compare.</div></li>
    <li><span class="n">4</span><div><b>Simulate the exam.</b> When you’re ready: the real format, the clock on, answers checked after time is up.</div></li>
  </ol>
  <div class="cards">
    <a class="card" href="#/learn"><h2>Excel &amp; SQL</h2><p>Learn by skill, check your answers.</p></a>
    <a class="card" href="#/reg"><h2>Regression</h2><p>See the model, say it first.</p></a>
    <a class="card alt" href="#/exam"><h2>Simulate exam</h2><p>Clock on. For when you’re ready.</p></a>
  </div>`;
}

// ---------- Learn: list by skill ----------
function learnList(params) {
  const subject = params.get('s') || 'Excel', skill = params.get('k') || '';
  const qs = BANK.questions.filter(q => q.subject === subject);
  const counts = {};
  qs.forEach(q => q.topics.forEach(t => counts[t] = (counts[t] || 0) + 1));
  const skillsHere = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
  const list = skill ? qs.filter(q => q.topics.includes(skill)) : qs;
  const sk = skill && BANK.skills[skill];
  const link = (s, k) => `#/learn?s=${s}${k ? '&k=' + k : ''}`;
  app.innerHTML = `
  <div class="learn">
    <aside>
      <div class="seg">${['Excel', 'SQL'].map(s => `<a class="${s === subject ? 'on' : ''}" href="${link(s)}">${s}</a>`).join('')}</div>
      <h3>Skills</h3>
      <a class="skill ${!skill ? 'on' : ''}" href="${link(subject)}">All skills <span>${qs.length}</span></a>
      ${skillsHere.map(t => `<a class="skill ${t === skill ? 'on' : ''}" href="${link(subject, t)}">${esc(BANK.skills[t].label)} <span>${counts[t]}</span></a>`).join('')}
    </aside>
    <section>
      ${sk ? `<div class="chunk"><h2>${esc(sk.label)}</h2><p>${esc(sk.chunk)}</p><p class="tools"><span>Excel: ${esc(sk.excel)}</span><span>SQL: <code>${esc(sk.sql)}</code></span></p><p class="muted">Do two or three of these until the check says correct without a hint, then move to the next skill. You don’t need all ${list.length}.</p></div>`
            : `<div class="chunk"><h2>${subject}: all questions</h2><p class="muted">Pick a skill on the left to learn it on its own. Questions that are near-copies of each other share a skill.</p></div>`}
      <ul class="qlist">
        ${list.map(q => `<li><a href="#/q/${q.id}?from=${encodeURIComponent(location.hash)}"><span class="qid">${q.id}</span><span class="qp">${esc(q.prompt)}</span><span class="meta">${esc(BANK.files[q.fileId].name)}${q.checkable ? '' : ' · <i>not auto-checked</i>'}${SESSION[q.id] ? ` · <b class="${SESSION[q.id]}">${SESSION[q.id] === 'ok' ? '✓' : '✗'}</b>` : ''}</span></a></li>`).join('')}
      </ul>
    </section>
  </div>`;
}

// ---------- answer widget (shared by Learn and Exam) ----------
// Renders input for one question into `host`; returns {getAttempt, check} for the caller.
function answerWidget(host, q, { exam = false } = {}) {
  const file = BANK.files[q.fileId];
  const canRun = q.subject === 'SQL' && file.db;
  host.innerHTML = `
    ${canRun ? `<div class="tabs"><button class="on" data-t="sql">Write SQL here</button><button data-t="paste">Paste result</button></div>` : ''}
    <div class="pane" data-p="sql" ${canRun ? '' : 'hidden'}>
      <textarea class="code" spellcheck="false" placeholder="SELECT …"></textarea>
      <button class="secondary run">Run query</button> <span class="muted small">Runs in your browser on ${esc(file.name)}.</span>
      <div class="out"></div>
    </div>
    <div class="pane" data-p="paste" ${canRun ? 'hidden' : ''}>
      <textarea class="paste" spellcheck="false" placeholder="Select your result in ${q.subject === 'Excel' ? 'Excel' : 'DB Browser'} (with or without the header row), copy, and paste it here."></textarea>
    </div>`;
  let mode = canRun ? 'sql' : 'paste', lastRun = null;
  host.querySelectorAll('.tabs button').forEach(b => b.onclick = () => {
    mode = b.dataset.t;
    host.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('on', x === b));
    host.querySelectorAll('.pane').forEach(p => p.hidden = p.dataset.p !== mode);
  });
  async function runSql() {
    const out = $('.out', host), sql = $('.code', host).value.trim();
    if (!sql) return null;
    out.innerHTML = '<p class="muted small">Loading the database…</p>';
    try {
      const d = await db(q.fileId);
      const res = d.exec(sql);
      lastRun = Checker.fromSql(res);
      out.innerHTML = lastRun.length ? tableHtml(lastRun[0], lastRun.slice(1), 8) : '<p class="muted small">The query returned no rows.</p>';
      return lastRun;
    } catch (e) { out.innerHTML = `<p class="bad small">SQL error: ${esc(e.message)}</p>`; lastRun = null; return 'error'; }
  }
  const runBtn = $('.run', host); if (runBtn) runBtn.onclick = runSql;
  return {
    getAttempt: () => mode === 'sql' ? $('.code', host).value.trim() : $('.paste', host).value.trim(),
    async rows() {
      if (mode === 'sql') { const r = await runSql(); return r === 'error' ? null : r; }
      return Checker.parsePaste($('.paste', host).value);
    },
  };
}

function tableHtml(cols, rows, limit = 20) {
  const more = rows.length > limit ? `<p class="muted small">… ${rows.length - limit} more rows (${rows.length} in total).</p>` : '';
  return `<div class="tablewrap"><table><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, limit).map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${more}`;
}

function verdictHtml(v, q) {
  const parts = v.parts.map(p => {
    let body = p.detail ? `<div>${esc(p.detail)}</div>` : '';
    if (p.columns) body += `<ul class="cols">${p.columns.map(c => `<li class="${c.ok ? 'ok' : 'bad'}">${c.ok ? '✓' : '✗'} <b>${esc(c.name)}</b>${c.ok ? '' : ` · ${esc(c.hint)}`}</li>`).join('')}</ul>`;
    if (p.missing) body += `${p.missing.length ? `<div class="small">In the reference but not in yours:</div><ul class="rows">${p.missing.map(r => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}${p.extra.length ? `<div class="small">In yours but not in the reference:</div><ul class="rows">${p.extra.map(r => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}`;
    return `<li class="${p.ok === false ? 'bad' : 'ok'}"><span class="mark">${p.ok === false ? '✗' : '✓'}</span><div><b>${esc(p.label)}</b>${body}</div></li>`;
  }).join('');
  const unsure = q.confidence && q.confidence !== 'high' && q.assumptions
    ? `<p class="unsure"><b>This question can be read more than one way.</b> The check uses this reading: ${esc(q.assumptions)}</p>` : '';
  return `<div class="verdict ${v.correct ? 'ok' : 'bad'}"><h3>${v.correct ? 'Correct' : 'Not yet'}</h3><ul class="parts">${parts}</ul>${v.notes.map(n => `<p class="muted small">${esc(n)}</p>`).join('')}${v.correct ? '' : unsure}</div>`;
}

function feedbackText(v) {
  if (!v) return '';
  return (v.correct ? 'Correct. ' : 'Not yet. ') + v.parts.map(p => `${p.ok === false ? 'WRONG' : 'OK'} ${p.label}${p.detail ? ': ' + p.detail : ''}${p.columns ? ' ' + p.columns.filter(c => !c.ok).map(c => c.name + ' (' + c.hint + ')').join('; ') : ''}`).join(' | ');
}

// ---------- Learn: one question ----------
async function questionPage(qid, params) {
  const q = BANK.byId[qid]; if (!q) return app.innerHTML = '<p>Unknown question.</p>';
  const file = BANK.files[q.fileId];
  const skills = q.topics.map(t => BANK.skills[t]);
  const from = params.get('from') || `#/learn?s=${q.subject}`;
  const listQs = (() => { const p = new URLSearchParams((from.split('?')[1]) || ''); const s = p.get('s') || q.subject, k = p.get('k'); return BANK.questions.filter(x => x.subject === s && (!k || x.topics.includes(k))); })();
  const i = listQs.findIndex(x => x.id === qid);
  const nav = (j) => listQs[j] ? `#/q/${listQs[j].id}?from=${encodeURIComponent(from)}` : null;
  const prereq = q.prerequisiteIds.length ? `<p class="small">Builds on ${q.prerequisiteIds.map(p => `<a href="#/q/${p}?from=${encodeURIComponent(from)}">${p}</a>`).join(', ')}: do that step first.</p>` : '';

  app.innerHTML = `
  <p class="crumb"><a href="${from}">← Back to the list</a></p>
  <div class="qpage">
    <section class="qcard">
      <p class="eyebrow">${q.id} · ${q.subject} · ${esc(q.course)} · about ${Math.round(q.seconds / 60 * 10) / 10} min in the exam</p>
      <h1 class="prompt">${esc(q.prompt)}</h1>
      ${prereq}
      <div class="skillbox">${skills.map(s => `<div><b>${esc(s.label)}</b>: ${esc(s.chunk)}<div class="small muted">Excel: ${esc(s.excel)} · SQL: <code>${esc(s.sql)}</code></div></div>`).join('')}</div>
      <div class="dataset"><b>Data:</b> <a href="${file.download}" download>${esc(file.name)}</a>${file.sheet ? ` · sheet(s): ${esc(file.sheet)}` : ''}
        ${file.context ? `<p class="small">${esc(file.context)}</p>` : ''}${file.datasetNotice ? `<p class="small muted">${esc(file.datasetNotice)}</p>` : ''}</div>
    </section>
    <section class="acard">
      ${q.checkable ? `<h2>Your answer</h2><div class="widget"></div>
        <div class="actions"><button class="primary check">Check my answer</button></div>`
        : `<h2>Your answer</h2><p>This question can’t be checked automatically${q.kind === 'not_checkable' ? ': it asks you to import or explain, not to produce a table' : ''}. Do it, say your answer out loud as you would to the examiner, then compare.</p>`}
      <div class="verdictbox"></div>
      <div class="after">
        <button class="secondary hint">${q.checkable ? 'Show a hint' : 'Show how to approach it'}</button>
        <button class="secondary ref" ${q.checkable ? 'hidden' : ''}>Show the reference answer</button>
        <button class="ghost monk">Study it with your own AI</button>
      </div>
      <div class="hintbox"></div><div class="refbox"></div><div class="teach"></div>
    </section>
  </div>
  <div class="bottombar">
    ${nav(i - 1) ? `<a href="${nav(i - 1)}">← Previous</a>` : '<span></span>'}
    <span class="muted small">${i + 1} of ${listQs.length}</span>
    ${nav(i + 1) ? `<a href="${nav(i + 1)}">Next →</a>` : '<span></span>'}
  </div>`;

  let widget = null, lastVerdict = null;
  if (q.checkable) {
    widget = answerWidget($('.widget'), q);
    $('.check').onclick = async () => {
      const box = $('.verdictbox'); box.innerHTML = '<p class="muted small">Checking…</p>';
      const rows = await widget.rows();
      if (!rows || !rows.length) { box.innerHTML = '<p class="bad small">Nothing to check yet: run a query or paste a result.</p>'; return; }
      const v = Checker.compare(await result(q.id), rows);
      lastVerdict = v; SESSION[q.id] = v.correct ? 'ok' : 'wrong';
      box.innerHTML = verdictHtml(v, q);
      $('.ref').hidden = false;
      if (v.correct) teachBack(); else if (!$('.hintbox').innerHTML) $('.hint').classList.add('nudge');
    };
  }
  $('.hint').onclick = () => {
    $('.hintbox').innerHTML = `<div class="hint-panel"><b>How to approach it</b><p>${esc(q.how_to || 'No hint available for this one yet.')}</p></div>`;
  };
  $('.ref').onclick = async () => {
    let html = '';
    if (q.checkable) { const r = await result(q.id); html += tableHtml(r.columns, r.rows, 15); }
    if (q.solution) html += `<details><summary>The code that computed it (${q.subject === 'SQL' ? 'SQL' : 'pandas: what you would do in Excel, written as code'})</summary><pre>${esc(q.solution)}</pre></details>`;
    if (q.assumptions) html += `<p class="small muted">Reading used: ${esc(q.assumptions)}</p>`;
    $('.refbox').innerHTML = `<div class="ref-panel"><b>Reference answer</b>${html}</div>`;
  };
  $('.monk').onclick = e => Monk.copy(Monk.manipulation({ q, file, skills, attempt: widget && widget.getAttempt(), feedback: feedbackText(lastVerdict) }), e.target);

  function teachBack() {
    $('.teach').innerHTML = `<div class="teach-panel"><b>Explain it back</b><p class="small">In one or two sentences, as you would say it to the examiner: why does your approach give the right answer?</p><textarea rows="3" placeholder="I used … because …"></textarea><button class="secondary cmp">Compare with the reference approach</button><div class="cmpbox"></div></div>`;
    $('.cmp').onclick = () => $('.cmpbox').innerHTML = `<p class="small"><b>Reference approach:</b> ${esc(q.how_to || '')}</p>`;
  }
}

// ---------- Regression ----------
function regList() {
  app.innerHTML = `
  <div class="chunk"><h2>Regression interpretation</h2>
  <p>Each case has four questions: a <b>prediction</b>, <b>one coefficient</b>, a <b>squared term</b> and an <b>interaction</b>. For each one you see the model as a chart, <b>say your interpretation first</b>, and only then see the model answer with a checklist of what a full answer contains.</p></div>
  <ul class="reglist">${REG.examples.map(e => `<li><a href="#/reg/${e.id}/0"><span class="qid">${e.id}</span> ${esc(e.title)}</a></li>`).join('')}</ul>`;
}

function regBlock(ex, q) {
  const vars = Object.entries(ex.variables).map(([k, v]) => `<li><b>${esc(k)}</b>: ${v.definition ? esc(v.definition) : Object.entries(v.coding).map(([c, d]) => `${c} = ${esc(d)}`).join('; ')}${v.reference_group ? ` <span class="muted">(reference group: ${esc(v.reference_group)})</span>` : ''}${v.applicable_range ? ` <span class="muted">· range ${v.applicable_range.join('–')}</span>` : ''}</li>`).join('');
  return `
    <p class="small muted">${esc(ex.context)}</p>
    <ul class="vars">${vars}</ul>
    <p class="eq">${esc(q.equation)}</p>
    ${tableHtml(['Parameter', 'Term', 'Estimate', 'p-value'], q.coefficients.map(c => [c.parameter, c.term, c.estimate, c.p_value]), 10)}`;
}

function regQuestion(exId, n) {
  const ex = REG.byId[exId]; const k = +n; const q = ex.questions[k];
  const kind = q.model_type;
  app.innerHTML = `
  <p class="crumb"><a href="#/reg">← All regression cases</a> · ${esc(ex.title)}</p>
  <div class="seg">${ex.questions.map((x, i) => `<a class="${i === k ? 'on' : ''}" href="#/reg/${ex.id}/${i}">Question ${i + 1}</a>`).join('')}</div>
  <div class="qpage">
    <section class="qcard">
      <p class="eyebrow">${q.id} · ${kind}</p>
      <h1 class="prompt">${esc(q.prompt)}</h1>
      ${regBlock(ex, q)}
    </section>
    <section class="acard">
      <h2>See the model</h2>
      <div class="chartbox"></div>
    </section>
  </div>
  <section class="say">
    <h2>Say it first</h2>
    <p class="small">The exam is oral. Write (or say out loud) your answer <i>before</i> you look. Reading a model answer is not the same as being able to say it.</p>
    <textarea rows="4" placeholder="My interpretation: …"></textarea>
    <div class="actions"><button class="primary reveal" disabled>Show the model answer</button> <button class="ghost monk">Study it with your own AI</button></div>
    <div class="revealbox"></div>
  </section>`;
  Regression.chart($('.chartbox'), ex, q);
  const ta = $('.say textarea'), btn = $('.reveal');
  ta.oninput = () => btn.disabled = ta.value.trim().length < 10;
  btn.onclick = () => {
    $('.revealbox').innerHTML = `
      <div class="compare">
        <div><h3>You said</h3><p>${esc(ta.value)}</p></div>
        <div><h3>Model answer</h3>${q.answer.map(p => `<p>${esc(p)}</p>`).join('')}</div>
      </div>
      <div class="checklist"><h3>Did your answer include…</h3>${(Regression.CHECKLIST[kind] || []).map(c => `<label><input type="checkbox"> ${esc(c)}</label>`).join('')}</div>
      ${k < 3 ? `<p><a href="#/reg/${ex.id}/${k + 1}">Next question →</a></p>` : `<p><a href="#/reg">Pick another case →</a></p>`}`;
  };
  $('.monk').onclick = e => Monk.copy(Monk.regression({ ex, q, said: ta.value }), e.target);
}

// ---------- Exam simulation ----------
function examChooser() {
  const rnd = a => a[Math.floor(Math.random() * a.length)];
  app.innerHTML = `
  <div class="chunk"><h2>Simulate the exam</h2>
  <p>For when you have understood and practised the skills. The format is the real one, the clock is on, and your answers are checked <b>after</b> you finish, as they would be judged in the exam.</p></div>
  <div class="cards">
    <div class="card"><h2>Data manipulation</h2><p>5 Excel and SQL questions, two data files, 8 minutes. ${BANK.exams.length} exams.</p>
      <button class="primary" onclick="location.hash='#/exam/m/${rnd(BANK.exams).id}'">Start a random exam</button>
      <form class="pick" onsubmit="event.preventDefault(); const v=this.e.value.trim().toUpperCase(); if(/^E\\d{3}$/.test(v)) location.hash='#/exam/m/'+v;"><input name="e" placeholder="or exam id, e.g. E352" size="14"><button class="secondary">Open</button></form></div>
    <div class="card"><h2>Regression interpretation</h2><p>4 questions on one case, 5 minutes. ${REG.examples.length} exams.</p>
      <button class="primary" onclick="location.hash='#/exam/r/${rnd(REG.examples).id}'">Start a random exam</button></div>
  </div>`;
}

function timerHtml(seconds) {
  return `<div class="timer"><span class="clock">${Math.floor(seconds / 60)}:00</span><button class="secondary start">Start the clock</button><span class="muted small">Download and open the files first: importing is part of the timed exam.</span></div>`;
}
function startTimer(seconds) {
  const clock = $('.clock'), t0 = Date.now();
  $('.start').disabled = true;
  currentTimer = setInterval(() => {
    const left = seconds - Math.floor((Date.now() - t0) / 1000);
    const s = Math.abs(left);
    clock.textContent = `${left < 0 ? '+' : ''}${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    clock.classList.toggle('over', left < 0);
  }, 250);
}

function examManip(eid) {
  const e = BANK.exams.find(x => x.id === eid); if (!e) return app.innerHTML = '<p>Unknown exam.</p>';
  const qs = e.questionIds.map(id => BANK.byId[id]);
  const files = [...new Set([e.excelFileId, e.sqlFileId])].map(f => BANK.files[f]);
  app.innerHTML = `
  <p class="crumb"><a href="#/exam">← Exams</a></p>
  <h1>Data manipulation exam ${e.id}</h1>
  <p>Files: ${files.map(f => `<a href="${f.download}" download>${esc(f.name)}</a>`).join(' · ')}</p>
  ${timerHtml(e.seconds)}
  <ol class="examqs">${qs.map((q, i) => `<li><p><b>${q.id} · ${q.subject}</b> ${esc(q.prompt)}</p>${q.checkable ? `<div class="w" data-i="${i}"></div>` : '<p class="muted small">Not auto-checked: answer it out loud.</p>'}<div class="v" data-i="${i}"></div></li>`).join('')}</ol>
  <div class="actions"><button class="primary finish">Finish and check</button></div>`;
  const widgets = qs.map((q, i) => q.checkable ? answerWidget($(`.w[data-i="${i}"]`), q, { exam: true }) : null);
  $('.start').onclick = () => startTimer(e.seconds);
  $('.finish').onclick = async () => {
    if (currentTimer) { clearInterval(currentTimer); currentTimer = null; }
    let ok = 0, n = 0;
    for (const [i, q] of qs.entries()) {
      const box = $(`.v[data-i="${i}"]`); if (!widgets[i]) continue; n++;
      const rows = await widgets[i].rows();
      if (!rows || !rows.length) { box.innerHTML = '<p class="bad small">No answer.</p>'; continue; }
      const v = Checker.compare(await result(q.id), rows); if (v.correct) ok++;
      SESSION[q.id] = v.correct ? 'ok' : 'wrong';
      box.innerHTML = verdictHtml(v, q) + `<p class="small"><a href="#/q/${q.id}">Practise this one with hints →</a></p>`;
    }
    $('.finish').insertAdjacentHTML('afterend', `<p class="score"><b>${ok} of ${n}</b> checked answers correct.</p>`);
  };
}

function examReg(exId) {
  const ex = REG.byId[exId];
  app.innerHTML = `
  <p class="crumb"><a href="#/exam">← Exams</a></p>
  <h1>Regression exam: ${esc(ex.title)}</h1>
  ${timerHtml(300)}
  <ol class="examqs">${ex.questions.map((q, i) => `<li><p><b>Question ${i + 1}</b> ${esc(q.prompt)}</p>${regBlock(ex, q)}<textarea rows="3" data-i="${i}" placeholder="Your answer…"></textarea><div class="v" data-i="${i}"></div></li>`).join('')}</ol>
  <div class="actions"><button class="primary finish">Finish and show model answers</button></div>`;
  $('.start').onclick = () => startTimer(300);
  $('.finish').onclick = () => {
    if (currentTimer) { clearInterval(currentTimer); currentTimer = null; }
    ex.questions.forEach((q, i) => {
      $(`.v[data-i="${i}"]`).innerHTML = `<div class="compare"><div><h3>You said</h3><p>${esc($(`textarea[data-i="${i}"]`).value) || '<i>nothing</i>'}</p></div><div><h3>Model answer</h3>${q.answer.map(p => `<p>${esc(p)}</p>`).join('')}</div></div><div class="checklist">${(Regression.CHECKLIST[q.model_type] || []).map(c => `<label><input type="checkbox"> ${esc(c)}</label>`).join('')}</div><p class="small"><a href="#/reg/${ex.id}/${i}">See the model for this question →</a></p>`;
    });
  };
}

// ---------- start ----------
load().then(() => { window.addEventListener('hashchange', route); route(); })
  .catch(e => app.innerHTML = `<p class="bad">Could not load the question bank: ${esc(e.message)}</p>`);
