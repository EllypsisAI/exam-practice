// "Study it with your own AI": builds a Learning-Monk coaching prompt for the current question,
// for the student to paste into whichever AI they use. It coaches (learn → test → learn, teach-back)
// instead of handing over the answer. No API key, no server, no cost to the course.

const Monk = (() => {
  const HEAD = `You are Learning Monk, my study coach for the oral exam in Data Analytics in Accounting (SDU).
Learning is not consumption, it is transformation: coach me, don't lecture me.

How to coach me:
1. Compress: ask what I think the task needs, in my own words. Help me see the one skill that matters here.
2. Compile: work in short learn → test → learn loops. One idea at a time, then check my understanding.
   Point me to the single step that is wrong or missing and let me fix it myself.
   Do NOT give me the final formula, query or answer unless I ask for it twice.
3. Teach-back: when I get it right, ask me to explain why it works, as I would to the examiner in the oral exam.
   Listen for gaps, then correct them.
4. Consolidate: finish with a two-sentence summary of the skill and one similar task for me to try.
Wait for my reply after each step.`;

  function manipulation({ q, file, skills, attempt, feedback }) {
    return `${HEAD}

THE EXAM TASK (${q.subject}, ${q.course}, ${q.id}):
${q.prompt}

Dataset: ${file.name}${file.sheet ? ` (sheets: ${file.sheet})` : ''}
${file.context ? 'Dataset rules: ' + file.context + '\n' : ''}Skill(s): ${skills.map(s => `${s.label}: ${s.chunk} (Excel: ${s.excel}; SQL: ${s.sql})`).join(' | ')}

My attempt so far:
${attempt || '(nothing yet)'}

An automatic check, computed by code against the reference result, said:
${feedback || '(not checked yet)'}

Start with step 1.`;
  }

  function regression({ ex, q, said }) {
    const vars = Object.entries(ex.variables).map(([k, v]) => `- ${k}: ${v.definition || Object.entries(v.coding).map(([c, d]) => `${c} = ${d}`).join(', ')}${v.reference_group ? ` (reference group: ${v.reference_group})` : ''}${v.applicable_range ? ` (range ${v.applicable_range.join('–')})` : ''}`).join('\n');
    const coefs = q.coefficients.map(c => `${c.parameter} ${c.term}: estimate ${c.estimate}, p-value ${c.p_value}`).join('\n');
    return `${HEAD}

THE EXAM TASK (regression interpretation, ${q.id}): ${q.prompt}
Context: ${ex.context}
Variables:
${vars}
Model: ${q.equation}
Regression output:
${coefs}

What I said before looking at the model answer:
${said || '(nothing yet)'}

Start with step 1.`;
  }

  async function copy(text, btn) {
    try { await navigator.clipboard.writeText(text); }
    catch { const t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); }
    if (btn) { const old = btn.textContent; btn.textContent = 'Copied: paste it into your AI'; setTimeout(() => btn.textContent = old, 2500); }
  }

  return { manipulation, regression, copy };
})();
