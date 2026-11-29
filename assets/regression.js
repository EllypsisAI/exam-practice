// "See the model": draws each regression question's model from its own coefficients,
// so a student can see what an intercept, a dummy, a squared term or an interaction does.

const Regression = (() => {
  const roles = ex => {
    const v = ex.variables, out = { outcome: null, cont: null, dummy: null };
    for (const [name, d] of Object.entries(v)) {
      if (d.role === 'outcome') out.outcome = name;
      else if (d.role === 'continuous_predictor') out.cont = name;
      else if (d.role === 'dummy_predictor') out.dummy = name;
    }
    return out;
  };

  // value of one term for given predictor values
  function termValue(term, vals) {
    if (term === 'Intercept') return 1;
    if (term.includes('×')) return term.split('×').map(t => termValue(t.trim(), vals)).reduce((a, b) => a * b, 1);
    if (term.endsWith('²')) { const x = vals[term.slice(0, -1).trim()]; return x * x; }
    return vals[term] ?? 0;
  }
  function predict(q, vals) {
    return q.coefficients.reduce((s, c) => s + c.estimate * termValue(c.term, vals), 0);
  }
  const usesTerm = (q, name) => q.coefficients.some(c => c.term !== 'Intercept' && c.term.replace('²', '').split('×').map(s => s.trim()).includes(name));
  const fmt = v => (Math.abs(v) >= 100 ? Math.round(v * 10) / 10 : Math.round(v * 100) / 100).toLocaleString('en-US');
  const unitOf = def => (def.match(/\(([^)]*)\)\s*$/) || [, ''])[1];

  // Build an SVG chart + slider into `host`.
  function chart(host, ex, q) {
    const r = roles(ex);
    const contUsed = r.cont && usesTerm(q, r.cont);
    const dummyUsed = r.dummy && usesTerm(q, r.dummy);
    const outDef = ex.variables[r.outcome].definition;
    const groups = dummyUsed ? [0, 1] : [null];
    const groupName = g => g === null ? '' : ex.variables[r.dummy].coding[String(g)];
    const W = 560, H = 300, P = { l: 56, r: 16, t: 16, b: 44 };
    host.innerHTML = '';

    if (!contUsed) {
      // dummy-only model: two bars
      const vals = groups.map(g => predict(q, { [r.dummy]: g }));
      const max = Math.max(...vals, 0) * 1.15 || 1, min = Math.min(...vals, 0);
      const y = v => P.t + (H - P.t - P.b) * (1 - (v - min) / (max - min));
      const bw = 120, xs = [W * 0.32, W * 0.68];
      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Predicted ${outDef} by group">`;
      svg += `<line x1="${P.l}" y1="${y(0)}" x2="${W - P.r}" y2="${y(0)}" class="axis"/>`;
      vals.forEach((v, i) => {
        svg += `<rect x="${xs[i] - bw / 2}" y="${Math.min(y(v), y(0))}" width="${bw}" height="${Math.abs(y(0) - y(v))}" class="bar g${i}"/>`;
        svg += `<text x="${xs[i]}" y="${y(v) - 6}" text-anchor="middle" class="val">${fmt(v)}</text>`;
        svg += `<text x="${xs[i]}" y="${H - 22}" text-anchor="middle" class="lab">${groupName(i)}</text>`;
        svg += `<text x="${xs[i]}" y="${H - 8}" text-anchor="middle" class="lab muted">${r.dummy} = ${i}${i === 0 ? ' (reference)' : ''}</text>`;
      });
      const gap = vals[1] - vals[0];
      svg += `<text x="${W / 2}" y="${P.t + 12}" text-anchor="middle" class="lab">gap = ${fmt(gap)} = the dummy coefficient</text></svg>`;
      host.innerHTML = `<div class="chart">${svg}</div><p class="chart-cap">Predicted ${outDef}. The difference between the bars is exactly the coefficient on ${r.dummy}.</p>`;
      return;
    }

    const cdef = ex.variables[r.cont];
    let [x0, x1] = cdef.applicable_range || [0, 10];
    const sample = g => { const pts = []; for (let i = 0; i <= 60; i++) { const x = x0 + (x1 - x0) * i / 60; pts.push([x, predict(q, { [r.cont]: x, [r.dummy]: g ?? 0 })]); } return pts; };
    const lines = groups.map(sample);
    const all = lines.flat().map(p => p[1]);
    let ymin = Math.min(...all), ymax = Math.max(...all);
    const pad = (ymax - ymin) * 0.12 || 1; ymin -= pad; ymax += pad;
    const X = x => P.l + (W - P.l - P.r) * (x - x0) / (x1 - x0);
    const Y = v => P.t + (H - P.t - P.b) * (1 - (v - ymin) / (ymax - ymin));
    const start = q.inputs && q.inputs[r.cont] !== undefined ? q.inputs[r.cont] : Math.round((x0 + x1) / 2);
    const step = (x1 - x0) > 50 ? 1 : (x1 - x0) > 5 ? 0.5 : 0.1;

    host.innerHTML = `
      <div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Model of ${outDef} against ${r.cont}"></svg></div>
      <label class="slider">${r.cont}: <input type="range" min="${x0}" max="${x1}" step="${step}" value="${start}"> <output></output> ${unitOf(cdef.definition)}</label>
      <div class="readout"></div>
      <p class="chart-cap">Drawn from this question's own coefficients over the stated range of ${r.cont} (${x0}–${x1}). Move the slider and watch the prediction.</p>`;
    const svgEl = host.querySelector('svg'), slider = host.querySelector('input'), out = host.querySelector('output'), readout = host.querySelector('.readout');

    function draw() {
      const xv = +slider.value; out.textContent = xv;
      let s = '';
      // axes + ticks
      s += `<line x1="${P.l}" y1="${H - P.b}" x2="${W - P.r}" y2="${H - P.b}" class="axis"/><line x1="${P.l}" y1="${P.t}" x2="${P.l}" y2="${H - P.b}" class="axis"/>`;
      for (let i = 0; i <= 4; i++) {
        const xv2 = x0 + (x1 - x0) * i / 4, yv = ymin + (ymax - ymin) * i / 4;
        s += `<text x="${X(xv2)}" y="${H - P.b + 16}" text-anchor="middle" class="tick">${fmt(xv2)}</text>`;
        s += `<text x="${P.l - 6}" y="${Y(yv) + 4}" text-anchor="end" class="tick">${fmt(yv)}</text>`;
        s += `<line x1="${P.l}" y1="${Y(yv)}" x2="${W - P.r}" y2="${Y(yv)}" class="grid"/>`;
      }
      s += `<text x="${(P.l + W - P.r) / 2}" y="${H - 6}" text-anchor="middle" class="lab">${cdef.definition}</text>`;
      lines.forEach((pts, i) => {
        s += `<polyline class="line g${i}" points="${pts.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}"/>`;
        const g = groups[i];
        const yv = predict(q, { [r.cont]: xv, [r.dummy]: g ?? 0 });
        s += `<circle cx="${X(xv)}" cy="${Y(yv)}" r="5" class="dot g${i}"/>`;
        if (g !== null) { const last = pts[pts.length - 1]; s += `<text x="${X(last[0]) - 4}" y="${Y(last[1]) - 8}" text-anchor="end" class="lab g${i}t">${groupName(g)}</text>`; }
      });
      s += `<line x1="${X(xv)}" y1="${P.t}" x2="${X(xv)}" y2="${H - P.b}" class="cursor"/>`;
      svgEl.innerHTML = s;
      readout.innerHTML = groups.map((g, i) => {
        const yv = predict(q, { [r.cont]: xv, [r.dummy]: g ?? 0 });
        const yv1 = predict(q, { [r.cont]: xv + 1, [r.dummy]: g ?? 0 });
        return `<span class="pill g${i}">${g === null ? '' : groupName(g) + ': '}predicted ${fmt(yv)} · one more unit → ${yv1 - yv >= 0 ? '+' : ''}${fmt(yv1 - yv)}</span>`;
      }).join(' ');
    }
    slider.addEventListener('input', draw);
    draw();
  }

  // What a complete spoken answer contains, per model type (for "Say it first").
  const CHECKLIST = {
    prediction: ['Plugged every predictor value into the equation (including the 0/1 dummy)', 'Did the arithmetic: intercept + each coefficient × value', 'Stated the result in the outcome’s units'],
    continuous: ['Direction: higher or lower', 'Size: by how much, per one unit of the predictor', 'Units of both the predictor and the outcome', '“On average” / associated with, not causes'],
    dummy: ['Named the reference group (dummy = 0)', 'Size and direction of the difference between the groups', 'Units of the outcome', '“On average” / associated with, not causes'],
    quadratic: ['Compared the p-value with 0.05', 'Said whether the squared term is statistically significant', 'What that means: evidence of a curved (nonlinear) relationship, or not enough evidence'],
    interaction: ['Intercept: prediction for the reference group when the predictor is 0', 'Predictor slope: applies to the reference group only', 'Dummy coefficient: group gap when the predictor is 0', 'Interaction: how much the slope differs for the other group (and that group’s slope)', 'Whether 0 is inside the stated range (does the intercept mean anything?)'],
  };

  return { chart, predict, CHECKLIST, roles };
})();
