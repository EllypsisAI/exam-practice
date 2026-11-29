// "Check my answer": compares a student's result table with a reference table computed by code.
// No AI is involved. Both sides go through the same normalisation, so formatting differences
// (thousands separators, trailing zeros, capitalisation, a header row or no header row) don't count as errors.

const Checker = (() => {
  const MONTHS = { jan:1,feb:2,mar:3,apr:4,may:5,jun:6,jul:7,aug:8,sep:9,oct:10,nov:11,dec:12 };
  const pad = n => String(n).padStart(2, '0');

  // Turn one cell into a canonical string.
  function norm(cell) {
    if (cell === null || cell === undefined) return '';
    let s = String(cell).trim().replace(/^"(.*)"$/s, '$1').trim();
    if (s === '' || /^(null|none|nan|n\/a|#n\/a)$/i.test(s)) return '';
    // dates: 2015-01-31, 2015-01-31 00:00:00, 1/31/2015, 31-01-2015 ...
    let m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?/);
    if (m) return dateKey(+m[1], +m[2], +m[3], m[4], m[5], m[6]);
    m = s.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM)?)?$/i);
    if (m) {
      let a = +m[1], b = +m[2];
      let month = a, day = b;             // assume month/day (US, as in the source files)
      if (a > 12) { day = a; month = b; } // unless it can only be day/month
      let h = m[4] ? +m[4] : undefined;
      if (h !== undefined && m[7]) { if (/pm/i.test(m[7]) && h < 12) h += 12; if (/am/i.test(m[7]) && h === 12) h = 0; }
      return dateKey(+m[3], month, day, h, m[5], m[6]);
    }
    m = s.match(/^(\d{1,2})[- ]([A-Za-z]{3})[a-z]*[- ](\d{2,4})$/);
    if (m && MONTHS[m[2].toLowerCase()]) {
      let y = +m[3]; if (y < 100) y += 2000;
      return dateKey(y, MONTHS[m[2].toLowerCase()], +m[1]);
    }
    // numbers: 1,234.50  $1,234  (1,234)  12%  -0.5
    let t = s.replace(/[$€£\s]/g, '');
    let neg = false;
    if (/^\(.*\)$/.test(t)) { neg = true; t = t.slice(1, -1); }
    let pct = false;
    if (/%$/.test(t)) { pct = true; t = t.slice(0, -1); }
    if (/^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(t)) t = t.replace(/,/g, '');
    if (/^-?(\d+\.?\d*|\.\d+)(e-?\d+)?$/i.test(t)) {
      let v = parseFloat(t);
      if (pct) v = v / 100;
      if (neg) v = -v;
      return numKey(v);
    }
    return s.toLowerCase().replace(/[–—]/g, '-').replace(/\s+/g, ' ');
  }
  function numKey(v) {
    const r = Math.round(v * 100) / 100;
    return 'n:' + (Object.is(r, -0) ? 0 : r);
  }
  function dateKey(y, mo, d, h, mi, se) {
    let k = `d:${y}-${pad(mo)}-${pad(d)}`;
    if (h !== undefined && (+h || +mi || +(se || 0))) k += ` ${pad(+h)}:${pad(+mi)}:${pad(+(se || 0))}`;
    return k;
  }
  const show = k => k.replace(/^[nd]:/, '');

  // Parse what the student pasted (Excel and DB Browser both copy as tab-separated text).
  function parsePaste(text) {
    const lines = text.replace(/\r/g, '').split('\n').filter(l => l.trim() !== '');
    if (!lines.length) return [];
    // Tabs (Excel, DB Browser) win. Commas/semicolons count as separators only if every line has the same
    // number of them, so "4,818" stays one number.
    const consistent = ch => { const n = lines.map(l => l.split(ch).length - 1); return n[0] > 0 && n.every(x => x === n[0]); };
    const sep = lines.some(l => l.includes('\t')) ? '\t' : consistent(';') ? ';' : (lines.length > 1 && consistent(',')) ? ',' : '\t';
    return lines.map(l => l.split(sep));
  }

  function multiset(arr) {
    const m = new Map();
    for (const x of arr) m.set(x, (m.get(x) || 0) + 1);
    return m;
  }
  // Rounding: Excel shows 2 decimals, so 76.925 may appear as 76.92 or 76.93. Two numbers count as equal
  // within 0.011. Sorting is monotone under rounding, so sorted lists can be compared element by element.
  const isNum = k => k.startsWith('n:');
  function cellCmp(a, b) {
    if (isNum(a) && isNum(b)) return +show(a) - +show(b);
    return a < b ? -1 : a > b ? 1 : 0;
  }
  function cellEq(a, b) { return a === b || (isNum(a) && isNum(b) && Math.abs(+show(a) - +show(b)) <= 0.011); }
  function sameMultiset(a, b) {
    if (a.length !== b.length) return false;
    const x = [...a].sort(cellCmp), y = [...b].sort(cellCmp);
    return x.every((v, i) => cellEq(v, y[i]));
  }
  function sameRows(a, b) { // arrays of row arrays
    if (a.length !== b.length) return false;
    const rc = (r, s) => { for (let i = 0; i < r.length; i++) { const c = cellEq(r[i], s[i]) ? 0 : cellCmp(r[i], s[i]); if (c) return c; } return 0; };
    const x = [...a].sort(rc), y = [...b].sort(rc);
    return x.every((r, i) => r.every((v, j) => cellEq(v, y[i][j])));
  }
  function overlap(a, b) { // share of b's values found in a
    const m = multiset(a); let hit = 0;
    for (const x of b) { const c = m.get(x); if (c) { hit++; m.set(x, c - 1); } }
    return b.length ? hit / b.length : 0;
  }

  // expected = {columns:[...], rows:[[...]...], order_matters:bool}
  // studentRows = array of arrays of raw cells (may include a header row)
  function compare(expected, studentRows) {
    const exCols = expected.columns;
    const ex = expected.rows.map(r => r.map(norm));
    let st = studentRows.map(r => r.map(norm));
    const notes = [];

    // Header row? Drop the first row if it looks like column names.
    if (st.length) {
      const first = studentRows[0].map(c => String(c).trim().toLowerCase());
      const names = exCols.map(c => c.toLowerCase());
      const looksLikeHeader = first.some(c => names.includes(c)) ||
        (st.length === ex.length + 1 && st[0].every(k => !k.startsWith('n:') && !k.startsWith('d:')) && ex.length > 0 && ex[0].some(k => k.startsWith('n:')));
      if (looksLikeHeader) { st = st.slice(1); notes.push('Header row recognised and ignored.'); }
    }
    // drop fully empty columns (e.g. trailing tabs)
    const width = Math.max(0, ...st.map(r => r.length));
    let keep = [];
    for (let j = 0; j < width; j++) if (st.some(r => (r[j] || '') !== '')) keep.push(j);
    st = st.map(r => keep.map(j => r[j] || ''));

    const parts = [];
    // 1. rows
    const rowsOk = st.length === ex.length;
    parts.push({ label: 'Number of rows', ok: rowsOk,
      detail: rowsOk ? `${ex.length} rows, as expected.` : `You have ${st.length} rows; the reference has ${ex.length}. ${st.length > ex.length ? 'Too many: check your filter or a missing condition.' : 'Too few: check whether a filter is too strict or a join drops rows.'}` });

    // 2. columns, matched by content (so your column names and order don't matter)
    const stCols = st.length ? st[0].map((_, j) => st.map(r => r[j])) : [];
    const exColVals = exCols.map((_, j) => ex.map(r => r[j]));
    const used = new Set(); const map = [];
    exColVals.forEach((vals, j) => {
      let found = -1;
      for (let i = 0; i < stCols.length; i++) if (!used.has(i) && sameMultiset(stCols[i], vals)) { found = i; break; }
      if (found >= 0) used.add(found);
      map.push(found);
    });
    const colResults = exCols.map((name, j) => {
      if (map[j] >= 0) return { name, ok: true };
      // best partial match, to say something useful
      let best = -1, score = 0;
      stCols.forEach((col, i) => { if (used.has(i)) return; const s = overlap(col, exColVals[j]); if (s > score) { score = s; best = i; } });
      let hint = 'No column of yours contains these values.';
      if (best >= 0 && score > 0) {
        hint = `Your column ${best + 1} matches ${Math.round(score * 100)}% of the values.`;
        const exS = exColVals[j].filter(v => v.startsWith('n:')).map(v => +show(v));
        const stS = stCols[best].filter(v => v.startsWith('n:')).map(v => +show(v));
        if (exS.length && stS.length) {
          const sum = a => Math.round(a.reduce((x, y) => x + y, 0) * 100) / 100;
          hint += ` Sum: yours ${sum(stS)} vs reference ${sum(exS)}.`;
        }
      }
      return { name, ok: false, hint };
    });
    const colsOk = colResults.every(c => c.ok);
    parts.push({ label: 'Columns', ok: colsOk, columns: colResults,
      detail: colsOk ? `All ${exCols.length} expected column${exCols.length > 1 ? 's' : ''} found.` : 'Some expected columns are missing or have different values.' });
    const extra = stCols.length - used.size;
    if (colsOk && extra > 0) notes.push(`You have ${extra} extra column${extra > 1 ? 's' : ''}; that is fine unless the question limits the columns.`);

    // 3. rows as a whole (are the values paired correctly?)
    let pairOk = null;
    if (colsOk && rowsOk) {
      const key = r => map.map(i => r[i]).join('\u0001');
      const stKeys = st.map(key), exKeys = ex.map(r => r.join('\u0001'));
      pairOk = sameRows(st.map(r => map.map(i => r[i])), ex);
      parts.push({ label: 'Values line up row by row', ok: pairOk,
        detail: pairOk ? 'Every row matches a reference row.' : 'Each column has the right values, but they are paired differently across rows. Check your grouping or join key.' });
      // 4. order
      if (pairOk && expected.order_matters) {
        // Tied rows may come in any order: find the column the reference is sorted by
        // (a non-constant column whose values only go one way) and check the student's
        // rows follow the same direction on that column.
        const val = k => k.startsWith('n:') ? +show(k) : k;
        const cmp = (a, b) => { const x = val(a), y = val(b); return x < y ? -1 : x > y ? 1 : 0; };
        const dirOf = col => {
          let up = false, down = false;
          for (let i = 1; i < col.length; i++) { const c = cmp(col[i - 1], col[i]); if (c < 0) up = true; if (c > 0) down = true; }
          return up && down ? 0 : up ? 1 : down ? -1 : 0;
        };
        let sortCol = -1, dir = 0;
        const order = exColVals.map((_, j) => j).sort((a, b) => (exColVals[b][0] || '').startsWith('n:') - (exColVals[a][0] || '').startsWith('n:'));
        for (const j of order) { const d = dirOf(exColVals[j]); if (d) { sortCol = j; dir = d; break; } }
        let orderOk;
        if (sortCol < 0) orderOk = stKeys.every((k, i) => k === exKeys[i]);
        else {
          const col = st.map(r => r[map[sortCol]]);
          orderOk = col.every((v, i) => i === 0 || cmp(col[i - 1], v) * dir <= 0);
        }
        parts.push({ label: 'Order', ok: orderOk,
          detail: orderOk ? 'Sorted as asked.' : 'The rows are right but the order is not what the question asks for. Check the sort direction or column.' });
      }
    } else if (!rowsOk && st.length && ex.length) {
      // show a few rows that differ, using columns matched so far or by position
      const idx = exCols.map((_, j) => map[j] >= 0 ? map[j] : j);
      const stKeys = st.map(r => idx.map(i => r[i] || '').join(' | '));
      const exKeys = ex.map(r => r.join(' | '));
      const exM = multiset(exKeys), stM = multiset(stKeys);
      const missing = [], extraRows = [];
      for (const k of exKeys) { const c = stM.get(k); if (c) stM.set(k, c - 1); else if (missing.length < 5) missing.push(k); }
      for (const k of stKeys) { const c = exM.get(k); if (c) exM.set(k, c - 1); else if (extraRows.length < 5) extraRows.push(k); }
      parts.push({ label: 'Example differences', ok: false,
        missing: missing.map(k => k.split(' | ').map(show).join(' | ')),
        extra: extraRows.map(k => k.split(' | ').map(show).join(' | ')) });
    }

    const correct = parts.every(p => p.ok !== false);
    return { correct, parts, notes };
  }

  // PivotTables add "Grand Total" rows/columns; the reference has none, so drop them.
  function dropGrandTotals(rows) {
    if (!rows.length) return rows;
    const isGT = c => /^grand total$/i.test(String(c || '').trim());
    const gtCols = rows[0].map((c, j) => isGT(c) ? j : -1).filter(j => j >= 0);
    return rows.filter(r => !isGT(r[0])).map(r => r.filter((_, j) => !gtCols.includes(j)));
  }
  // A crosstab (category × category with counts) can also be answered in long form, and vice versa.
  function melt(expected) {
    const [c0, ...rest] = expected.columns;
    const rows = [];
    for (const r of expected.rows) rest.forEach((c, j) => { const v = r[j + 1]; if (v !== '' && +v !== 0) rows.push([r[0], c, v]); });
    return { columns: [c0, 'Category', 'Value'], rows, order_matters: false };
  }
  function looksCrosstab(expected) {
    return expected.columns.length >= 3 && expected.rows.length > 0 &&
      expected.rows.every(r => r.slice(1).every(v => v === '' || !isNaN(+v)));
  }
  function check(expected, studentRows) {
    const rows = dropGrandTotals(studentRows);
    const v = compare(expected, rows);
    if (v.correct || !looksCrosstab(expected)) return v;
    const alt = compare(melt(expected), rows);
    if (alt.correct) { alt.notes.push('Accepted in long format (one row per combination) instead of a crosstab.'); return alt; }
    return v;
  }

  // A result coming straight from sql.js ({columns, values})
  function fromSql(res) {
    if (!res || !res.length) return [];
    return [res[0].columns, ...res[0].values];
  }

  return { norm, parsePaste, compare: check, fromSql, show };
})();
