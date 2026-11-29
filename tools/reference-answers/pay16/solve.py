"""Reference answers for dataset pay16 (IntegrateCo 2016 payroll CSV).

Run from BASE:  .venv/bin/python answers/pay16/solve.py

Every question has a pandas code snippet (stored verbatim as `solution` in index.json).
The snippet is executed against a fresh copy of the loaded data (`df`) and must assign
its result table to `res`. Snippets are self-contained: a question that builds on an
earlier one repeats the earlier step, so each snippet can be read on its own.

Data note: 68 of 804 rows have Employee_ID, Employee_Number and Employee_Name all blank.
They carry real hours and wages, so they are kept. In employee groupings they form one
blank group, which is what an Excel PivotTable shows as "(blank)".
"""
import json
import textwrap
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SRC = BASE / "datasets" / "Analytics_mindset_case_studies_IntegrateCo_2016payroll.csv"
OUT = HERE / "results"

NUM_COLS = ["Hours", "OT_Hours", "Gross_Wages", "SocSec_Medicare", "FUTA", "SUTA", "Work_Comp"]


def load() -> pd.DataFrame:
    # Pipe-delimited. Read as text, then convert explicitly. Project stays text (mixes digits
    # and letters). Employee_Number becomes a nullable integer so blanks stay blank, not 0.
    df = pd.read_csv(SRC, sep="|", dtype=str, keep_default_na=False)
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c])
    df["Employee_Number"] = pd.to_numeric(df["Employee_Number"].replace("", pd.NA)).astype("Int64")
    for c in ["Employee_ID", "Employee_Name"]:
        df[c] = df[c].replace("", pd.NA)
    return df


Q = []


def add(qid, code=None, how_to="", assumptions="", confidence="high", order_matters=False, kind="table"):
    Q.append(dict(id=qid, code=textwrap.dedent(code).strip() if code else "", how_to=how_to,
                  assumptions=assumptions, confidence=confidence, order_matters=order_matters, kind=kind))


JOB_CODE_STEP = """\
JOB_RE = r'^(\\d{2})([HS]?)(\\d{3})(B|SG|R|SH)?$'   # year, dept, job code, location
df['Job_Code'] = df['Project'].str.extract(JOB_RE)[2]   # '005'; NaN (blank) if Project does not fit
"""

BLANK_EMP = ("68 rows have no employee (Employee_ID, Employee_Number and Employee_Name all blank) but do carry "
             "hours and wages; they are kept as one blank-key group, as an Excel PivotTable shows '(blank)'. "
             "Dropping that group is the other defensible answer.")
EMP_KEYS = {"Employee_Number", "Employee_ID", "Employee_Name"}


def notes(*parts):
    return " ".join(p for p in parts if p)


def blank_note(key, sub=None):
    """Blank-employee note, only if the relevant rows actually contain a blank key."""
    if key not in EMP_KEYS:
        return ""
    return BLANK_EMP if sub is None else sub


# Q151 ---------------------------------------------------------------------
add("Q151", kind="not_checkable",
    how_to=("Use Data > Get Data > From Text/CSV, choose '|' as the delimiter, and in Power Query set column types "
            "'Using Locale' (English (United States)) so '.' is read as the decimal separator and numbers like 4225.64 "
            "are not turned into text or 422564. Set Project, Employee_ID and Employee_Name to Text so codes keep their "
            "letters. (This file has no date column; for dates you would use the same 'Using Locale' option.)"),
    assumptions="Import/explanation task; there is no deterministic result table to check.")

add("Q152", JOB_CODE_STEP + "res = df",
    how_to=("The code starts at character 3 when Project has no department letter (15005) and at character 4 when it "
            "has H or S (16S012), so use =MID([@Project], IF(ISNUMBER(--MID([@Project],3,1)),3,4), 3). Then check that "
            "what follows the three digits is empty or a location suffix (B, SG, R, SH), and return \"\" otherwise."),
    assumptions="Job_Code is written as zero-padded text ('005'); the numeric value 5 is the same answer. Every Project "
                "value in this file fits the pattern, so no Job_Code is blank. All original columns kept.")

for qid, n in [("Q153", 5), ("Q154", 8), ("Q155", 10)]:
    add(qid, JOB_CODE_STEP + f"""\
num = pd.to_numeric(df['Job_Code'])
df['Code_Band'] = num.lt({n}).map({{True: 'Below {n}', False: '{n} or above'}}).where(num.notna(), '')
res = df""",
        how_to=(f"Convert the extracted code to a number and test it: =IF(VALUE([@Job_Code])<{n},\"Below {n}\",\"{n} or "
                f"above\"). Comparing the text '005' with {n} directly does not work in Excel (text always ranks above "
                f"numbers), which is why VALUE (or --) is needed."),
        assumptions="All original columns kept. No blank job codes occur in this file.")

add("Q156", JOB_CODE_STEP + """\
num = pd.to_numeric(df['Job_Code'])
bands = pd.cut(num, bins=[0, 4, 8, 12], labels=['001–004', '005–008', '009–012'])
res = (bands.value_counts(sort=False).rename_axis('Code_Range').reset_index(name='Records'))
res['Code_Range'] = res['Code_Range'].astype(str)""",
    how_to=("Use COUNTIFS on the numeric job code: =COUNTIFS(Code,\">=1\",Code,\"<=4\") and the same for 5–8 and 9–12 "
            "(the code column must hold numbers, e.g. VALUE of the extracted text). Alternatively a PivotTable with the "
            "numeric code in Rows, grouped by 4 starting at 1, and Count in Values."),
    assumptions="All codes are 001–012, so the three ranges cover every row (804).")

add("Q157", "df['Total_Hours'] = df['Hours'] + df['OT_Hours']\nres = df",
    how_to="Add a column =[@Hours]+[@OT_Hours] and fill it down for every row.",
    assumptions="All original columns kept.")

add("Q158", "df['Total_Hours'] = df['Hours'] + df['OT_Hours']\nres = df[df['Total_Hours'] > 40]",
    how_to=("First add Total_Hours =[@Hours]+[@OT_Hours], then filter that column with Number Filters > Greater Than 40 "
            "(or =FILTER(tbl, tbl[Total_Hours]>40)). Strictly more than 40, so exactly 40 is excluded."),
    assumptions=("Rows in this file are per employee per project for the whole year (up to 960 hours), not per week, "
                 "so 'more than 40 hours' is a plain threshold, not an overtime test. All original columns plus "
                 "Total_Hours kept."))

add("Q159", """\
df['Total_Hours'] = df['Hours'] + df['OT_Hours']
df['Wages_per_Hour'] = (df['Gross_Wages'] / df['Total_Hours']).where(df['Total_Hours'] != 0)
res = df""",
    how_to=("Divide Gross_Wages by Total_Hours but guard against division by zero: "
            "=IF([@Total_Hours]=0,\"\",[@Gross_Wages]/[@Total_Hours])."),
    assumptions="26 rows have zero total hours (all with zero wages) and are left blank. All original columns kept.")

add("Q160", """\
df['Total_Employee_Cost'] = df['Gross_Wages'] + df['SocSec_Medicare'] + df['FUTA'] + df['SUTA'] + df['Work_Comp']
res = df""",
    how_to=("Add a column =[@Gross_Wages]+[@SocSec_Medicare]+[@FUTA]+[@SUTA]+[@Work_Comp] (or "
            "=SUM(tbl[@[Gross_Wages]:[Work_Comp]])) and fill it down."),
    assumptions="Per-row cost; SocSec_Medicare is counted once as given (the file does not split employer and employee "
                "shares). All original columns kept.")


# Generic families -----------------------------------------------------------
def ranking(qid, val, key):
    add(qid, f"""\
res = (df.groupby('{key}', as_index=False, dropna=False)['{val}'].sum()
         .rename(columns={{'{val}': 'Total_{val}'}})
         .sort_values(['Total_{val}', '{key}'], ascending=[False, True], kind='mergesort'))""",
        how_to=(f"Insert a PivotTable with {key} in Rows and Sum of {val} in Values, then sort the values Largest to "
                f"Smallest (or =SORTBY(UNIQUE(...),SUMIFS(...),-1) with SUMIFS on {key})."),
        assumptions=notes(blank_note(key), "Project is grouped as the raw text code (16H001 and 16H001B are different "
                          "projects)." if key == "Project" else "", f"Ties are listed by {key} ascending."),
        confidence="medium" if key in EMP_KEYS else "high", order_matters=True)


def filter_sort(qid, val):
    add(qid, f"res = df[df['{val}'] > 0].sort_values('{val}', ascending=False, kind='mergesort')",
        how_to=(f"Filter {val} with Number Filters > Greater Than 0, then sort {val} Largest to Smallest "
                f"(or =SORT(FILTER(tbl, tbl[{val}]>0), col, -1))."),
        assumptions=f"All original columns kept, including rows with a blank employee. Rows with equal {val} keep file order.",
        order_matters=True)


def aggregate(qid, val):
    add(qid, f"res = pd.DataFrame({{'Total_{val}': [df['{val}'].sum()], 'Max_{val}': [df['{val}'].max()]}})",
        how_to=f"Use =SUM(tbl[{val}]) for the total and =MAX(tbl[{val}]) for the largest value.",
        assumptions="Includes the rows with a blank employee, as SUM over the column would.")


def count(qid, key):
    add(qid, f"res = df.groupby('{key}', dropna=False).size().reset_index(name='Records')",
        how_to=(f"PivotTable with {key} in Rows and Count of an always-filled field (e.g. Project or Hours) in Values. "
                f"Counting {key} itself would show 0 for the blank group, because COUNT ignores empty cells."
                if key in EMP_KEYS else
                f"PivotTable with {key} in Rows and Count of {key} in Values, or =COUNTIFS(tbl[{key}], key) next to a "
                f"UNIQUE list of {key}."),
        assumptions=notes(blank_note(key), "Project is the raw text code." if key == "Project" else ""),
        confidence="medium" if key in EMP_KEYS else "high")


def two_measures(qid, key):
    add(qid, f"""\
res = (df.groupby('{key}', as_index=False, dropna=False)[['Hours', 'OT_Hours']].sum()
         .rename(columns={{'Hours': 'Total_Hours', 'OT_Hours': 'Total_OT_Hours'}}))""",
        how_to=f"PivotTable with {key} in Rows and both Sum of Hours and Sum of OT_Hours in Values (two value fields).",
        assumptions=notes(blank_note(key), "Project is the raw text code." if key == "Project" else "",
                          "Total_Hours here means Sum of the Hours column (regular hours), not Hours + OT_Hours."),
        confidence="medium" if key in EMP_KEYS else "high")


def sum_filter(qid, key):
    sub = df_global[df_global["OT_Hours"] > 0]
    has_blank = sub["Employee_ID"].isna().any()
    add(qid, f"""\
res = (df[df['OT_Hours'] > 0].groupby('{key}', as_index=False, dropna=False)['Gross_Wages'].sum()
         .rename(columns={{'Gross_Wages': 'Total_Gross_Wages'}}))""",
        how_to=(f"PivotTable with {key} in Rows, Sum of Gross_Wages in Values, and OT_Hours as a filter set to values > 0 "
                f"(or SUMIFS(tbl[Gross_Wages], tbl[{key}], key, tbl[OT_Hours], \">0\")). Only {key} values with at least "
                f"one overtime row appear."),
        assumptions=notes("Gross_Wages is summed on the rows with overtime only, not the whole year.",
                          "No blank-employee row has overtime, so no blank group appears." if key in EMP_KEYS and not has_blank else "",
                          blank_note(key) if has_blank else ""),
        confidence="medium" if (key in EMP_KEYS and has_blank) else "high")


def two_dim(qid, val):
    add(qid, f"""\
res = (df.groupby(['Employee_Number', 'Project'], as_index=False, dropna=False)['{val}'].sum()
         .rename(columns={{'{val}': 'Total_{val}'}}))""",
        how_to=f"PivotTable with Employee_Number and Project both in Rows (or Project in Columns) and Sum of {val} in Values.",
        assumptions=notes("Written in long format, one row per Employee_Number and Project combination that occurs; "
                          "combinations with a 0 total are kept.", BLANK_EMP),
        confidence="medium")


def project_15005(qid, val):
    add(qid, f"""\
res = (df[df['Project'] == '15005'].groupby('Employee_Number', as_index=False, dropna=False)['{val}'].sum()
         .rename(columns={{'{val}': 'Total_{val}'}}))""",
        how_to=(f"Filter Project to 15005 (a PivotTable with Project in Filters set to 15005, Employee_Number in Rows and "
                f"Sum of {val} in Values; or SUMIFS(tbl[{val}], tbl[Employee_Number], n, tbl[Project], \"15005\"))."),
        assumptions=notes("Project 15005 is a 2015 project code that still has rows in the 2016 file (33 rows); "
                          "only the exact code 15005 is used.",
                          "One of its rows has no employee and forms a blank Employee_Number group (as a PivotTable "
                          "shows '(blank)'); dropping it is the other defensible answer."),
        confidence="medium")


df_global = load()

ranking("Q161", "Gross_Wages", "Employee_Number")
filter_sort("Q162", "Gross_Wages")
aggregate("Q163", "Gross_Wages")
count("Q164", "Employee_Number")
two_measures("Q165", "Employee_Number")
sum_filter("Q166", "Employee_Number")
two_dim("Q167", "Gross_Wages")
ranking("Q168", "Gross_Wages", "Project")
filter_sort("Q169", "Hours")
aggregate("Q170", "Hours")
count("Q171", "Project")
two_measures("Q172", "Project")
sum_filter("Q173", "Project")
two_dim("Q174", "Hours")
ranking("Q175", "Gross_Wages", "Employee_ID")
filter_sort("Q176", "OT_Hours")
aggregate("Q177", "OT_Hours")
count("Q178", "Employee_ID")
two_measures("Q179", "Employee_ID")
sum_filter("Q180", "Employee_ID")
two_dim("Q181", "OT_Hours")
ranking("Q182", "Gross_Wages", "Employee_Name")
filter_sort("Q183", "FUTA")
aggregate("Q184", "FUTA")
count("Q185", "Employee_Name")
two_measures("Q186", "Employee_Name")
sum_filter("Q187", "Employee_Name")
two_dim("Q188", "Work_Comp")
ranking("Q189", "Hours", "Employee_Number")
filter_sort("Q190", "SUTA")
aggregate("Q191", "SUTA")
project_15005("Q192", "Gross_Wages")
ranking("Q193", "Hours", "Project")
filter_sort("Q194", "Work_Comp")
aggregate("Q195", "Work_Comp")
project_15005("Q196", "Hours")
ranking("Q197", "Hours", "Employee_ID")
project_15005("Q198", "OT_Hours")
ranking("Q199", "Hours", "Employee_Name")
project_15005("Q200", "Work_Comp")


# ---------------------------------------------------------------------------
def to_output(res: pd.DataFrame) -> pd.DataFrame:
    out = res.copy()
    for c in out.columns:
        if pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].round(10)  # strip binary float noise such as 0.30000000000000004
    return out.reset_index(drop=True)


def main():
    meta = json.loads((HERE / "questions.json").read_text())
    qids = [q["id"] for q in meta["questions"]]
    specs = {s["id"]: s for s in Q}
    assert qids == [s["id"] for s in Q], "spec order must match questions.json"

    OUT.mkdir(exist_ok=True)
    index = []
    for qid in qids:
        s = specs[qid]
        row_count = 0
        if s["kind"] == "table":
            ns = {"pd": pd, "df": df_global.copy()}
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
    print(f"pay16: wrote {len(index)} entries ({sum(e['kind'] == 'table' for e in index)} tables)")


if __name__ == "__main__":
    main()
