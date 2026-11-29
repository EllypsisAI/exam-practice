# Exam Practice: Data Analytics in Accounting

A practice site for the oral exam in *Data Analytics in Accounting* (SDU). In the exam you get one data-manipulation
exam (Excel + SQL, 8 minutes) and one data-interpretation exam (regression, 5 minutes).

**Live:** https://ellypsisai.github.io/exam-practice/

It reuses the **content and form** of Razvan Ghita's [Exam Studio](https://exam-studio.raz-b4c.workers.dev/): the
question bank, the exam format, the datasets and the regression answers. On top of that it adds one thing.

## The improvement: "Why, then reproduce it"

> When I don't know why something is right or wrong, I can't reproduce it, and in the exam I have to.

Every question has three steps, and each step unlocks after the one before it:

1. **Try it.** Run the SQL right in the browser, or paste the Excel result. It is checked against an answer
   **computed from the data by code**, and the check says what is off: rows, columns, how the values pair up, or
   order.
2. **See why.** The steps, *why* each one is needed, and the mistake most people make, with real numbers. For
   example: "forgetting DESC still gives 35 rows, but upside down".
3. **Reproduce it.** Straight away, a **twin question** follows: same skill, different detail ("Weekly" instead of
   "Monthly", USA instead of France). There is no help this time, and the answer is checked again.

The near-identical questions in the bank stop being repetition and become the test of whether you understood.
Regression works the same way:
- Say your interpretation first.
- See the model answer next to a chart drawn from the question's own coefficients.
- Then interpret the same kind of coefficient in another case.

**Practice and exam are separate.** Practice has no clock. The timed exam (the real format) is a separate choice
for when you are ready.

## How the content was made
- **Reference results:** 397 of 400 Excel/SQL questions, computed by running code on the exact files students
  download: SQLite for SQL, and pandas reproducing what Excel shows for Excel. The scripts are in
  [`tools/reference-answers/`](tools/reference-answers). The other 3 questions ask you to import or explain.
- **Ambiguity:** 79 questions can be read in more than one way. The site says which reading it checks.
- **"Why" steps and pitfalls:** written per question from the computed solution. The numbers in the pitfalls come
  from actually running the wrong version.
- **Twins:** found automatically, as the question that tests the same skills on the same file (396 of 400).
- **The checker** ([`assets/checker.js`](assets/checker.js)) ignores what shouldn't count: column names and order,
  header rows, thousands separators, rounding to cents, date formats, PivotTable "Grand Total" rows, and crosstab
  versus long layout.

## Verification
Every reference answer passes its own check:
- 200/200 SQL answers, run in the browser through sql.js;
- 394/394 Excel answers, pasted as Excel copies them (with and without a header row).

## Run locally
```bash
python3 -m http.server 8000
```
Then open http://localhost:8000.

## Credits
- Questions, exam format, datasets and regression answers: Razvan Ghita, Exam Studio.
- SQL in the browser: [sql.js](https://sql.js.org).
- Built with Claude Code (Anthropic) by Sewar Sidou for *AI in Accounting and Business*, SDU, autumn 2026.
