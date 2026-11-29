# Exam Practice: Data Analytics in Accounting

A practice site for the oral exam in *Data Analytics in Accounting* (SDU). In the exam you get one data-manipulation
exam (Excel + SQL, 8 minutes) and one regression-interpretation exam (5 minutes).

It reuses the **content and form** of Razvan Ghita's [Exam Studio](https://exam-studio.raz-b4c.workers.dev/): the
question bank, the exam format and the datasets. The experience around that content is ours, built on one idea about
how students actually prepare for a sit-in exam:

> **Understand first, practise with feedback, explain it back, and only then put the clock on.**

| Step | What the site does | Why |
|---|---|---|
| 1. Understand | Groups the 400 questions under the **30 skills** behind them. Each skill has a one-line explanation plus the Excel feature and the SQL clause that do it. No clock. | You don't need 148 filter questions, you need to understand filtering. |
| 2. Practise with feedback | **Check my answer**: run your SQL in the browser, or paste your Excel/DB Browser result, and it is compared with a **reference result computed by code**. You see exactly which part is off: rows, columns, how values line up, or order. A hint comes first; the reference answer only after you've tried. | A query that runs is not a query that is right. Practising without feedback is just repetition. |
| 3. Explain it back | **Say it first** (regression): write your interpretation *before* the model answer is shown, then compare against a checklist of what a full answer contains. **See the model**: every regression question is drawn as a chart from its own coefficients, with a slider. | The exam is oral. Reading a model answer is not the same as being able to say it. |
| 4. Simulate | The real exam format with the clock on. Answers are checked after you finish. | Exam conditions belong at the end, once you're ready. |

**Study it with your own AI.** Every question has a button that copies a coaching prompt (the "Learning Monk"
method: compress → compile → consolidate, teach-back, no answer until you've tried) to paste into any AI. No API key,
no server, no cost.

## How the answers were made
None of the 400 Excel/SQL questions had reference answers. We computed them **by running code on the exact files
students download**:

- **SQL:** SQLite queries.
- **Excel:** pandas, reproducing what Excel would show.

Scripts: [`tools/reference-answers/<dataset>/solve.py`](tools/reference-answers). They were run from a working folder
holding the downloaded datasets.

- **397 of 400 questions are checkable.** The other 3 ask you to import or explain something.
- **79 questions can be read more than one way**, for example whether `LIKE '%love%'` should match "lovely". For these
  the site says which reading it checks, instead of pretending there's only one.

The checker ([`assets/checker.js`](assets/checker.js)) ignores formatting that shouldn't count: column names and order,
header rows, thousands separators, rounding to cents, date formats, PivotTable "Grand Total" rows, and crosstab versus
long layout.

## Verification
- Every SQL reference answer, run in the browser through sql.js, passes its own check (200/200).
- Every Excel reference answer, pasted as Excel would copy it (with and without a header row, rounded to 2
  decimals, with thousands separators), passes its own check (394/394).

## Run locally
```bash
python3 -m http.server 8000
```
Then open http://localhost:8000. To rebuild the data, run `python3 tools/build_data.py` (this needs the working
folder with the extracted bank and the computed answers).

## Credits
- Questions, exam format, datasets and regression model answers: Razvan Ghita, Exam Studio.
- SQL in the browser: [sql.js](https://sql.js.org).
- Built with Claude Code (Anthropic) by Sewar Sidou for *AI in Accounting and Business*, SDU, autumn 2026.
