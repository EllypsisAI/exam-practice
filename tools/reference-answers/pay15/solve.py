"""Reference answers for dataset pay15 (IntegrateCo 2015 payroll CSV).

Run from BASE:  .venv/bin/python answers/pay15/solve.py

Every question has a pandas code snippet (stored verbatim as `solution` in index.json).
The snippet is executed against a fresh copy of the loaded data (`df`) and must assign
its result table to `res`. Snippets are self-contained: a question that builds on an
earlier one repeats the earlier step, so each snippet can be read on its own.
"""
import json
import textwrap
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SRC = BASE / "datasets" / "Analytics_mindset_case_studies_IntegrateCo_2015payroll.csv"
OUT = HERE / "results"

NUM_COLS = ["Reg_Hrs", "OT_Hrs", "Reg_Pay", "OT_Pay", "Futa", "Suta", "Fica_Medc", "Work_Comp"]
INT_COLS = ["Payroll_ID", "Emp_No", "Home_Div", "Work_Div"]


def load() -> pd.DataFrame:
    # The file is pipe-delimited. Read everything as text first so nothing is guessed,
    # then convert explicitly: Job stays text (it mixes digits and letters),
    # Pay_Date is US month/day/year, the rest are plain numbers (no thousands separators).
    df = pd.read_csv(SRC, sep="|", dtype=str, keep_default_na=False)
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c])
    for c in INT_COLS:
        df[c] = pd.to_numeric(df[c]).astype("int64")
    df["Pay_Date"] = pd.to_datetime(df["Pay_Date"], format="%m/%d/%Y")
    return df


# Job code pattern from the dataset context: 2 year digits, optional department H/S,
# 3-digit job code, optional location suffix B/SG/R/SH. Anything else -> blank.

# ---------------------------------------------------------------------------
# Question specs
# ---------------------------------------------------------------------------
Q = []


def add(qid, code=None, how_to="", assumptions="", confidence="high", order_matters=False, kind="table"):
    Q.append(dict(id=qid, code=textwrap.dedent(code).strip() if code else "", how_to=how_to,
                  assumptions=assumptions, confidence=confidence, order_matters=order_matters, kind=kind))


JOB_CODE_STEP = """\
JOB_RE = r'^(\\d{2})([HS]?)(\\d{3})(B|SG|R|SH)?$'   # year, dept, job code, location
df['Job_Code'] = df['Job'].str.extract(JOB_RE)[2]   # '005'; NaN (blank) if Job does not fit the pattern
"""

DATE_NOTE = "Pay_Date is written as ISO yyyy-mm-dd (the file stores US m/d/yyyy)."

# Q101 ---------------------------------------------------------------------
add("Q101", kind="not_checkable",
    how_to=("Use Data > Get Data > From Text/CSV, choose '|' as the delimiter, and in Power Query set Pay_Date's type "
            "with 'Using Locale' = English (United States) so 1/2/2015 is read as 2 January, not 1 February. Set Job to "
            "Text so codes keep their letters and leading digits, and set the pay/hour columns to Decimal Number with the "
            "same locale so '.' is read as the decimal separator."),
    assumptions="Import/explanation task; there is no deterministic result table to check.")

# Q102 ---------------------------------------------------------------------
add("Q102", JOB_CODE_STEP + "res = df",
    how_to=("The code starts at character 3 when Job has no department letter (14005) and at character 4 when it has "
            "H or S (15S002), so use =MID([@Job], IF(ISNUMBER(--MID([@Job],3,1)),3,4), 3). Then check that what follows "
            "the three digits is empty or a location suffix (B, SG, R, SH) and return \"\" otherwise. One code, "
            "14S1440, fails that check and must stay blank."),
    assumptions=("Job_Code is written as zero-padded text ('005'); the numeric value 5 is the same answer. "
                 "Job 14S1440 (1 row, Pay_Date 2015-06-19) does not fit the pattern (four digits after S), so its "
                 "Job_Code is blank as the context instructs. All original columns kept; " + DATE_NOTE))

for qid, n in [("Q103", 5), ("Q104", 8), ("Q105", 10)]:
    add(qid, JOB_CODE_STEP + f"""\
num = pd.to_numeric(df['Job_Code'])
df['Code_Band'] = num.lt({n}).map({{True: 'Below {n}', False: '{n} or above'}}).where(num.notna(), '')
res = df""",
        how_to=(f"Convert the extracted code to a number and test it: =IF([@Job_Code]=\"\",\"\",IF(VALUE([@Job_Code])<{n},"
                f"\"Below {n}\",\"{n} or above\")). Comparing the text '005' with {n} directly does not work in Excel "
                f"(text always ranks above numbers), which is why VALUE (or --) is needed."),
        assumptions=("The one row with a blank Job_Code (Job 14S1440) is left blank, because there is no code to compare. "
                     "A formula without the blank guard would label it 'Below " + str(n) + "' (blank treated as 0) or '"
                     + str(n) + " or above' (\"\" compared as text). All original columns kept; " + DATE_NOTE),
        confidence="medium")

add("Q106", JOB_CODE_STEP + """\
num = pd.to_numeric(df['Job_Code'])
bands = pd.cut(num, bins=[0, 4, 8, 12], labels=['001–004', '005–008', '009–012'])
res = (bands.value_counts(sort=False).rename_axis('Code_Range').reset_index(name='Records'))
res['Code_Range'] = res['Code_Range'].astype(str)""",
    how_to=("Use COUNTIFS on the numeric job code: =COUNTIFS(Code,\">=1\",Code,\"<=4\") and the same for 5–8 and 9–12 "
            "(the code column must hold numbers, e.g. VALUE of the extracted text). Alternatively a PivotTable with the "
            "numeric code in Rows, grouped by 4 starting at 1, and Count in Values."),
    assumptions="The one blank Job_Code (14S1440) falls in no range and is not counted. All codes are 001–012.")

# Q107-Q110 ----------------------------------------------------------------
add("Q107", "df['Total_Hours'] = df['Reg_Hrs'] + df['OT_Hrs']\nres = df",
    how_to="Add a column =[@Reg_Hrs]+[@OT_Hrs] and fill it down for every row.",
    assumptions="All original columns kept; " + DATE_NOTE)

add("Q108", "df['Total_Hours'] = df['Reg_Hrs'] + df['OT_Hrs']\nres = df[df['Total_Hours'] > 40]",
    how_to=("First add Total_Hours =[@Reg_Hrs]+[@OT_Hrs], then filter that column with Number Filters > Greater Than 40 "
            "(or =FILTER(tbl, tbl[Total_Hours]>40)). Strictly more than 40, so rows with exactly 40 are excluded."),
    assumptions="Each row is one employee/job line on one pay date, so this is hours per line, not per employee-week. "
                "All original columns plus Total_Hours kept; " + DATE_NOTE)

add("Q109", "df['Gross_Wages'] = df['Reg_Pay'] + df['OT_Pay']\ndf['Total_Hours'] = df['Reg_Hrs'] + df['OT_Hrs']\nres = df",
    how_to="Add two columns: Gross_Wages =[@Reg_Pay]+[@OT_Pay] and Total_Hours =[@Reg_Hrs]+[@OT_Hrs].",
    assumptions="Gross wages = Reg_Pay + OT_Pay only (employer taxes Futa/Suta/Fica_Medc/Work_Comp are not wages). "
                "All original columns kept; " + DATE_NOTE)

add("Q110", """\
df['Gross_Wages'] = df['Reg_Pay'] + df['OT_Pay']
df['Total_Hours'] = df['Reg_Hrs'] + df['OT_Hrs']
df['Wages_per_Hour'] = (df['Gross_Wages'] / df['Total_Hours']).where(df['Total_Hours'] != 0)
res = df""",
    how_to=("Divide gross wages by total hours but guard against division by zero: "
            "=IF([@Total_Hours]=0,\"\",[@Gross_Wages]/[@Total_Hours]). IFERROR(...,\"\") also works but hides other errors."),
    assumptions="2,035 rows have zero total hours and are left blank; 7 of those still carry pay (adjustments), "
                "so blank is not the same as 'no pay'. All original columns kept; " + DATE_NOTE)

add("Q111", "res = pd.DataFrame({'Earliest_Pay_Date': [df['Pay_Date'].min()], 'Latest_Pay_Date': [df['Pay_Date'].max()]})",
    how_to=("Use =MIN(tbl[Pay_Date]) and =MAX(tbl[Pay_Date]) and format the cells as dates. This only works if Pay_Date "
            "was imported as real dates (US m/d/yyyy); if it is text, MIN returns 0."),
    assumptions=DATE_NOTE)

# Generic families -----------------------------------------------------------
KEY_NOTE = {
    "Emp_No": "", "Job": "Job is grouped as the raw text code (e.g. 15H001 and 15H001B are different jobs).",
    "Home_Div": "", "Work_Div": "Home_Div equals Work_Div on every row of this file.",
}


def notes(*parts):
    return " ".join(p for p in parts if p)


def ranking(qid, val, key):
    add(qid, f"""\
res = (df.groupby('{key}', as_index=False)['{val}'].sum()
         .rename(columns={{'{val}': 'Total_{val}'}})
         .sort_values(['Total_{val}', '{key}'], ascending=[False, True], kind='mergesort'))""",
        how_to=(f"Insert a PivotTable with {key} in Rows and Sum of {val} in Values, then sort the values Largest to "
                f"Smallest (or =SORTBY(UNIQUE(...),SUMIFS(...),-1) with SUMIFS on {key})."),
        assumptions=notes(KEY_NOTE[key], f"Ties (equal totals) are listed by {key} ascending."),
        order_matters=True)


def filter_sort(qid, val):
    add(qid, f"res = df[df['{val}'] > 0].sort_values('{val}', ascending=False, kind='mergesort')",
        how_to=(f"Filter {val} with Number Filters > Greater Than 0, then sort {val} Largest to Smallest "
                f"(or =SORT(FILTER(tbl, tbl[{val}]>0), col, -1)). Zero and negative rows drop out."),
        assumptions=notes("All original columns kept; " + DATE_NOTE,
                          f"Rows with equal {val} keep file order.",
                          "Futa has 1 negative row (a correction) that is excluded by > 0." if val == "Futa" else "",
                          "Suta has 2 negative rows (corrections) that are excluded by > 0." if val == "Suta" else "",
                          "Work_Comp has 2 negative rows (corrections) that are excluded by > 0." if val == "Work_Comp" else ""),
        order_matters=True)


def aggregate(qid, val):
    neg = {"Futa": 1, "Suta": 2, "Work_Comp": 2}.get(val, 0)
    add(qid, f"res = pd.DataFrame({{'Total_{val}': [df['{val}'].sum()], 'Max_{val}': [df['{val}'].max()]}})",
        how_to=f"Use =SUM(tbl[{val}]) for the total and =MAX(tbl[{val}]) for the largest value.",
        assumptions=(f"The total includes {neg} small negative correction row(s), as SUM would." if neg else ""))


def count(qid, key):
    add(qid, f"res = df.groupby('{key}').size().reset_index(name='Records')",
        how_to=(f"PivotTable with {key} in Rows and Count of any always-filled field (e.g. Payroll_ID) in Values, "
                f"or =COUNTIFS(tbl[{key}], key) next to a UNIQUE list of {key}."),
        assumptions=KEY_NOTE[key])


def two_measures(qid, key):
    add(qid, f"""\
res = (df.groupby('{key}', as_index=False)[['Reg_Hrs', 'OT_Hrs']].sum()
         .rename(columns={{'Reg_Hrs': 'Total_Reg_Hrs', 'OT_Hrs': 'Total_OT_Hrs'}}))""",
        how_to=f"PivotTable with {key} in Rows and both Sum of Reg_Hrs and Sum of OT_Hrs in Values (two value fields).",
        assumptions=KEY_NOTE[key])


def sum_filter(qid, key):
    add(qid, f"""\
res = (df[df['OT_Hrs'] > 0].groupby('{key}', as_index=False)['Reg_Pay'].sum()
         .rename(columns={{'Reg_Pay': 'Total_Reg_Pay'}}))""",
        how_to=(f"PivotTable with {key} in Rows, Sum of Reg_Pay in Values, and OT_Hrs as a filter set to values > 0 "
                f"(or SUMIFS(tbl[Reg_Pay], tbl[{key}], key, tbl[OT_Hrs], \">0\")). Only {key} values that have at least "
                f"one overtime row appear."),
        assumptions=notes(KEY_NOTE[key], "Reg_Pay is summed on the rows with overtime only, not the employee's whole year."))


def monthly(qid, val):
    add(qid, f"""\
res = (df.groupby(df['Pay_Date'].dt.strftime('%Y-%m'))['{val}'].sum()
         .rename_axis('Month').reset_index(name='Total_{val}'))""",
        how_to=(f"PivotTable with Pay_Date in Rows grouped by Months (and Years), Sum of {val} in Values. Without a "
                f"PivotTable: =SUMIFS(tbl[{val}], tbl[Pay_Date], \">=\"&start, tbl[Pay_Date], \"<=\"&EOMONTH(start,0))."),
        assumptions="Month is the calendar month of Pay_Date (not the project year in Job), labelled yyyy-mm. "
                    "The file covers January–June 2015.")


def two_dim(qid, val):
    add(qid, f"""\
res = (df.groupby(['Job', 'Work_Div'], as_index=False)['{val}'].sum()
         .rename(columns={{'{val}': 'Total_{val}'}}))""",
        how_to=(f"PivotTable with Job in Rows, Work_Div in Columns (or as a second Rows field) and Sum of {val} in Values."),
        assumptions=("Written in long format, one row per Job and Work_Div combination that occurs (the cross-tab's "
                     "empty cells are omitted). " + KEY_NOTE["Job"] + " Combinations whose total is 0 are kept."))


ranking("Q112", "Reg_Pay", "Emp_No")
filter_sort("Q113", "Reg_Pay")
aggregate("Q114", "Reg_Pay")
count("Q115", "Emp_No")
two_measures("Q116", "Emp_No")
sum_filter("Q117", "Emp_No")
monthly("Q118", "Reg_Pay")
two_dim("Q119", "Reg_Pay")
ranking("Q120", "Reg_Pay", "Job")
filter_sort("Q121", "Reg_Hrs")
aggregate("Q122", "Reg_Hrs")
count("Q123", "Job")
two_measures("Q124", "Job")
sum_filter("Q125", "Job")
monthly("Q126", "OT_Pay")
two_dim("Q127", "OT_Pay")
ranking("Q128", "Reg_Pay", "Home_Div")
filter_sort("Q129", "OT_Hrs")
aggregate("Q130", "OT_Hrs")
count("Q131", "Home_Div")
two_measures("Q132", "Home_Div")
sum_filter("Q133", "Home_Div")
monthly("Q134", "Reg_Hrs")
two_dim("Q135", "Reg_Hrs")
ranking("Q136", "Reg_Pay", "Work_Div")
filter_sort("Q137", "Futa")
aggregate("Q138", "Futa")
count("Q139", "Work_Div")
two_measures("Q140", "Work_Div")
sum_filter("Q141", "Work_Div")
monthly("Q142", "OT_Hrs")
two_dim("Q143", "OT_Hrs")
ranking("Q144", "Reg_Hrs", "Emp_No")
filter_sort("Q145", "Suta")
aggregate("Q146", "Suta")
ranking("Q147", "Reg_Hrs", "Job")
filter_sort("Q148", "Work_Comp")
aggregate("Q149", "Work_Comp")
ranking("Q150", "Reg_Hrs", "Home_Div")


# ---------------------------------------------------------------------------
def to_output(res: pd.DataFrame) -> pd.DataFrame:
    out = res.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.strftime("%Y-%m-%d")
        elif pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].round(10)  # strip binary float noise such as 0.30000000000000004
    return out.reset_index(drop=True)


def main():
    meta = json.loads((HERE / "questions.json").read_text())
    qids = [q["id"] for q in meta["questions"]]
    specs = {s["id"]: s for s in Q}
    assert qids == [s["id"] for s in Q], "spec order must match questions.json"

    OUT.mkdir(exist_ok=True)
    data = load()
    index = []
    for qid in qids:
        s = specs[qid]
        row_count = 0
        if s["kind"] == "table":
            ns = {"pd": pd, "df": data.copy()}
            exec(s["code"], ns)
            res = to_output(ns["res"])
            res.to_csv(OUT / f"{qid}.csv", index=False, encoding="utf-8")
            row_count = len(res)
        index.append({
            "id": qid, "kind": s["kind"], "order_matters": s["order_matters"], "row_count": row_count,
            "solution": s["code"], "how_to": s["how_to"], "assumptions": s["assumptions"],
            "confidence": s["confidence"],
        })
    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"pay15: wrote {len(index)} entries ({sum(e['kind'] == 'table' for e in index)} tables)")


if __name__ == "__main__":
    main()
