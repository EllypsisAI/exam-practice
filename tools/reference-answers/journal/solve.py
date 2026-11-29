"""Reference answers for dataset `journal` (ETL Case 4 workbook).

Run from BASE:  .venv/bin/python answers/journal/solve.py

Raw-data facts this script relies on (checked when it was written):
- JELineItems: 789 lines. Debit holds positive amounts, Credit holds NEGATIVE amounts (the case text says
  so: "Credit amount of the entry (negative)"); the other side of each line is an empty-text cell.
  Debit + Credit = Amount on every line; total Amount = 0.
- GLAccountNumber is numeric except two lines with text keys '70300-FS' and '70300-HP'. Every JE account
  exists in ChartOfAccounts. Both 70300-* accounts are named 'Cost of Goods Sold', so grouping by
  GLAccountName merges them. (Accounts 72000 and 72702 are both named 'Other', but only 72702 is used.)
- Some GLAccountName values carry trailing spaces ('FICA - OASDI               ').
- PreparerInfo: PreparerID is NOT unique; (PreparerID, BusinessUnitID) is the key. PreparerName is
  'Name|Title' padded with non-breaking spaces (char 160). The case's own screenshot shows the full
  'Name|Title' string as the expected PreparerName.
- 148 journal lines have a (PreparerID, BusinessUnitID) pair that is not in PreparerInfo, so the
  composite lookup returns #N/A for them (pairs 103/1, 103/5, 103/7, 103/8, 105/1, 105/4, 105/6, 106/1).
- Source sheet has 8 real rows (1001..1008) followed by ~779 empty rows.
"""
import inspect
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DATA = BASE / "datasets" / "Analytics_mindset_case_studies_ETL_Case4_Excel.xlsx"
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

NA = "#N/A"  # what Excel shows for a failed lookup; a PivotTable groups these under '#N/A'


def clean(s):
    """Strip leading/trailing spaces and non-breaking spaces (char 160) from reference text."""
    return s.str.replace("\xa0", " ", regex=False).str.strip()


def load():
    x = pd.read_excel(DATA, sheet_name=None)
    je = x["JELineItems"]
    coa = x["ChartOfAccounts"].iloc[:, :4].dropna(how="all")
    bu = x["BusinessUnits"]
    srcs = x["Source"].dropna(how="all")
    prep = x["PreparerInfo"]
    # keys as text so numeric 76930 and text '70300-FS' match the same way a lookup does
    je["GLKey"] = je.GLAccountNumber.astype(str)
    coa["GLKey"] = coa.GLAccountNumber.astype(str)
    coa["GLAccountName"] = clean(coa.GLAccountName)
    prep["PreparerName"] = clean(prep.PreparerName)
    srcs["SourceID"] = srcs.SourceID.astype(int)
    return je, coa, bu, srcs, prep


je, coa, bu, srcs, prep = load()
JE_COLS = list(je.columns.drop("GLKey"))


def enrich_gl(d):
    """Q077: GLAccountName and AccountType by GLAccountNumber (exact match)."""
    m = d.merge(coa[["GLKey", "GLAccountName", "AccountType"]], on="GLKey", how="left", validate="m:1")
    assert m.GLAccountName.notna().all()
    return m


def enrich_bu(d):
    """Q078: BusinessUnit name by BusinessUnitID."""
    m = d.merge(bu[["BusinessUnitID", "BusinessUnit"]], on="BusinessUnitID", how="left", validate="m:1")
    assert m.BusinessUnit.notna().all()
    return m


def enrich_source(d):
    """Q079: Source description by SourceID."""
    m = d.merge(srcs[["SourceID", "Source"]], on="SourceID", how="left", validate="m:1")
    assert m.Source.notna().all()
    return m


def enrich_preparer(d):
    """Q080: PreparerName by the composite key (PreparerID, BusinessUnitID); no match -> #N/A."""
    m = d.merge(prep[["PreparerID", "BusinessUnitID", "PreparerName"]],
                on=["PreparerID", "BusinessUnitID"], how="left", validate="m:1")
    m["PreparerName"] = m.PreparerName.fillna(NA)
    return m


def total(d, key, val, positive_only=False):
    """PivotTable: key in Rows, Sum of val in Values (blank cells count as 0)."""
    if positive_only:
        d = d[d[val] > 0]
        out = d.groupby(key)[val].sum().reset_index(name=f"Total{val}")
        return out.sort_values([f"Total{val}", key], ascending=[False, True]).reset_index(drop=True)
    out = d.groupby(key)[val].sum(min_count=0).reset_index(name=f"Total{val}")
    return out.sort_values(key).reset_index(drop=True)


def count(d, key):
    return d.groupby(key).size().reset_index(name="LineCount").sort_values(key).reset_index(drop=True)


def show(d, extra):
    return d[JE_COLS + extra]


def q077(): return show(enrich_gl(je), ["GLAccountName", "AccountType"])
def q078(): return show(enrich_bu(je), ["BusinessUnit"])
def q079(): return show(enrich_source(je), ["Source"])
def q080(): return show(enrich_preparer(je), ["PreparerName"])
def q081(): return total(enrich_gl(je), "GLAccountName", "Debit")
def q082(): return count(enrich_gl(je), "GLAccountName")
def q083(): return total(enrich_gl(je), "GLAccountName", "Debit", positive_only=True)
def q084(): return total(enrich_gl(je), "GLAccountName", "Credit")
def q085(): return count(enrich_bu(je), "BusinessUnit")
def q086(): return total(enrich_bu(je), "BusinessUnit", "Debit", positive_only=True)
def q087(): return total(enrich_gl(je), "GLAccountName", "Amount")
def q088(): return count(enrich_source(je), "Source")
def q089(): return total(enrich_source(je), "Source", "Debit", positive_only=True)
def q090(): return total(enrich_bu(je), "BusinessUnit", "Debit")
def q091(): return count(enrich_preparer(je), "PreparerName")
def q092(): return total(enrich_preparer(je), "PreparerName", "Debit", positive_only=True)
def q093(): return total(enrich_bu(je), "BusinessUnit", "Credit")
def q094(): return total(enrich_bu(je), "BusinessUnit", "Amount")
def q095(): return total(enrich_source(je), "Source", "Debit")
def q096(): return total(enrich_source(je), "Source", "Credit")
def q097(): return total(enrich_source(je), "Source", "Amount")
def q098(): return total(enrich_preparer(je), "PreparerName", "Debit")
def q099(): return total(enrich_preparer(je), "PreparerName", "Credit")
def q100(): return total(enrich_preparer(je), "PreparerName", "Amount")


ENRICH = {"gl": enrich_gl, "bu": enrich_bu, "src": enrich_source, "prep": enrich_preparer}
FIELD = {"gl": "GLAccountName", "bu": "BusinessUnit", "src": "Source", "prep": "PreparerName"}
LOOKUP_HOW = {
    "gl": "=XLOOKUP(B2,ChartOfAccounts!B:B,ChartOfAccounts!A:A) for GLAccountName and the same with column C for AccountType (VLOOKUP can't do the name because it sits LEFT of the account number – use INDEX/MATCH or XLOOKUP).",
    "bu": "=XLOOKUP(C2,BusinessUnits!A:A,BusinessUnits!B:B), or =VLOOKUP(C2,BusinessUnits!A:C,2,FALSE) – exact match.",
    "src": "=XLOOKUP(E2,Source!A:A,Source!B:B), or =VLOOKUP(E2,Source!A:B,2,FALSE) – exact match.",
    "prep": "PreparerID alone is not unique, so match on two columns: =XLOOKUP(D2&\"|\"&C2,PreparerInfo!B2:B13&\"|\"&PreparerInfo!C2:C13,PreparerInfo!A2:A13) or =INDEX(PreparerInfo!A:A,MATCH(1,(PreparerInfo!B:B=D2)*(PreparerInfo!C:C=C2),0)). A plain lookup on PreparerID returns the first 101/102 row – the wrong person.",
}
PREREQ_TXT = {"gl": "Q077", "bu": "Q078", "src": "Q079", "prep": "Q080"}

COMMON_GL = ("GLAccountName trimmed of trailing spaces (the raw names for e.g. 'FICA - OASDI' carry them). "
             "70300-FS and 70300-HP are both 'Cost of Goods Sold', so grouping by name merges them into one row.")
COMMON_PREP = ("148 lines have a PreparerID+BusinessUnitID pair that is not in PreparerInfo; the composite lookup "
               "returns #N/A for them and they appear as a '#N/A' group. PreparerName is the full 'Name|Title' text "
               "(as in the case's own screenshot) with the padding non-breaking spaces removed.")
CREDIT_NOTE = "Credits are stored as negative numbers, so credit totals are negative."
ZERO_NOTE = "Groups with no lines on that side show 0 (a PivotTable shows 0 or blank)."

Q = {  # qid -> (kind, dim, value, extra-assumptions, confidence)
    "Q077": ("lookup", "gl", None, "Result = the 10 JELineItems columns plus GLAccountName and AccountType. GLAccountName trimmed of trailing spaces (Excel would keep them invisibly). The two text account numbers 70300-FS/70300-HP match their text keys in ChartOfAccounts.", "high"),
    "Q078": ("lookup", "bu", None, "'Business-unit name' = BusinessUnit column (BUDescription not added).", "high"),
    "Q079": ("lookup", "src", None, "'Source description' = the Source column of the Source sheet (the only text it has).", "high"),
    "Q080": ("lookup", "prep", None, COMMON_PREP, "medium"),
    "Q081": ("sum", "gl", "Debit", COMMON_GL + " " + ZERO_NOTE, "high"),
    "Q082": ("count", "gl", None, COMMON_GL, "high"),
    "Q083": ("possum", "gl", "Debit", COMMON_GL, "high"),
    "Q084": ("sum", "gl", "Credit", COMMON_GL + " " + CREDIT_NOTE + " " + ZERO_NOTE, "high"),
    "Q085": ("count", "bu", None, "", "high"),
    "Q086": ("possum", "bu", "Debit", "", "high"),
    "Q087": ("sum", "gl", "Amount", COMMON_GL, "high"),
    "Q088": ("count", "src", None, "", "high"),
    "Q089": ("possum", "src", "Debit", "", "high"),
    "Q090": ("sum", "bu", "Debit", ZERO_NOTE, "high"),
    "Q091": ("count", "prep", None, COMMON_PREP, "medium"),
    "Q092": ("possum", "prep", "Debit", COMMON_PREP, "medium"),
    "Q093": ("sum", "bu", "Credit", CREDIT_NOTE + " " + ZERO_NOTE, "high"),
    "Q094": ("sum", "bu", "Amount", "", "high"),
    "Q095": ("sum", "src", "Debit", "", "high"),
    "Q096": ("sum", "src", "Credit", CREDIT_NOTE, "high"),
    "Q097": ("sum", "src", "Amount", "", "high"),
    "Q098": ("sum", "prep", "Debit", COMMON_PREP + " " + ZERO_NOTE, "medium"),
    "Q099": ("sum", "prep", "Credit", COMMON_PREP + " " + CREDIT_NOTE + " " + ZERO_NOTE, "medium"),
    "Q100": ("sum", "prep", "Amount", COMMON_PREP, "medium"),
}


def how_to(kind, dim, val):
    f = FIELD[dim]
    pre = f"First add {f} to the journal lines ({PREREQ_TXT[dim]}). "
    if kind == "lookup":
        return LOOKUP_HOW[dim]
    if kind == "count":
        return pre + f"Then a PivotTable with {f} in Rows and Count of JENumber in Values (or =COUNTIF on the new column)."
    if kind == "sum":
        extra = " If the pivot defaults to 'Count of', switch Value Field Settings to Sum – the blank cells are empty text." if val != "Amount" else ""
        return pre + f"Then a PivotTable with {f} in Rows and Sum of {val} in Values (or =SUMIF({f}col,name,{val}col)).{extra}"
    return pre + (f"Then a PivotTable with {f} in Rows and Sum of Debit in Values, with a Value/Label filter (or a "
                  f"=SUMIFS(Debit,{f}col,name,Debit,\">0\")) so only positive debits count; sort the total Largest to Smallest.")


def src(f):
    return inspect.getsource(f).strip()


PRE = "import pandas as pd\nDATA = 'datasets/Analytics_mindset_case_studies_ETL_Case4_Excel.xlsx'\nNA = '#N/A'\n"


def fmt_out(t):
    t = t.copy()
    for c in t.columns:
        if pd.api.types.is_datetime64_any_dtype(t[c]):
            t[c] = t[c].dt.strftime("%Y-%m-%d")
    return t


def main():
    qs = json.loads((HERE / "questions.json").read_text())["questions"]
    index = []
    for q in qs:
        qid = q["id"]
        kind, dim, val, assume, conf = Q[qid]
        func = globals()["q" + qid[1:]]
        t = fmt_out(func())
        helpers = [clean, load, ENRICH[dim]]
        if kind == "lookup":
            helpers.append(show)
        elif kind == "count":
            helpers.append(count)
        else:
            helpers.append(total)
        sol = (PRE + "\n".join(src(h) for h in helpers)
               + "\nje, coa, bu, srcs, prep = load()\nJE_COLS = list(je.columns.drop('GLKey'))\n"
               + src(func) + f"\nresult = {func.__name__}()")
        t.to_csv(OUT / f"{qid}.csv", index=False, encoding="utf-8")
        index.append({
            "id": qid, "kind": "table", "order_matters": kind == "possum", "row_count": int(len(t)),
            "solution": sol, "how_to": how_to(kind, dim, val), "assumptions": assume.strip(),
            "confidence": conf,
        })
    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False))
    assert len(index) == len(qs), (len(index), len(qs))
    print(f"journal: {len(index)} questions written")


if __name__ == "__main__":
    main()
