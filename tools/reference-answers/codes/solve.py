"""Reference answers for dataset `codes` (ETL Case 3 workbook, sheet 'Case 3 data').

Run from BASE:  .venv/bin/python answers/codes/solve.py

Raw-data facts this script relies on (checked when it was written):
- 597 rows, columns EmployeeCode, FirstName, LastName; no blanks, no duplicate codes.
- Every EmployeeCode matches <letters><digits>-<digits><M|Mo|W>, e.g. 'Japan177-3Mo'.
- Plant numbers after the dash run 1..17.
- Pay-frequency suffixes present: W (258), Mo (181), M (158). 'We' never occurs in the data.
"""
import inspect
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DATA = BASE / "datasets" / "Analytics_mindset_case_studies_ETL_Case3_Excel.xlsx"
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)


def load():
    df = pd.read_excel(DATA, sheet_name="Case 3 data", dtype=str)
    assert df.EmployeeCode.str.fullmatch(r"[A-Za-z]+\d+-\d+(M|Mo|W|We)").all()
    return df


def add_suffix(df):
    """Q069: everything after the dash."""
    df = df.copy()
    df["Suffix"] = df.EmployeeCode.str.split("-", n=1).str[1]
    return df


def add_plant(df):
    """Q061: digits right after the dash, as a number."""
    df = df.copy()
    df["PlantNumber"] = df.EmployeeCode.str.extract(r"-(\d+)", expand=False).astype(int)
    return df


def add_frequency(df):
    """Q070: letters at the end of the suffix: M/Mo -> Monthly, W/We -> Weekly."""
    df = add_suffix(df)
    letters = df.Suffix.str.replace(r"\d", "", regex=True)
    df["PayFrequency"] = letters.map({"M": "Monthly", "Mo": "Monthly", "W": "Weekly", "We": "Weekly"})
    assert df.PayFrequency.notna().all()
    return df


def band(p, cut):
    return f"Below {cut}" if p < cut else f"{cut} or above"


base = load()


def q061():
    return add_plant(base)


def q062():
    d = add_plant(base)
    d["PlantGroup"] = d.PlantNumber.map(lambda p: band(p, 5))
    return d


def q063():
    d = add_plant(base)
    d["PlantGroup"] = d.PlantNumber.map(lambda p: band(p, 10))
    return d


def q064():
    d = add_plant(base)
    d["PlantGroup"] = d.PlantNumber.map(lambda p: band(p, 15))
    return d


def q065():
    d = add_plant(base)
    d["PlantRange"] = d.PlantNumber.map(lambda p: "1–5" if 1 <= p <= 5 else ("6–10" if p <= 10 else "Above 10"))
    return d


def q066():
    d = add_plant(base)
    return pd.DataFrame({"Count": [int(d.PlantNumber.between(5, 12).sum())]})


def q067():
    d = q063()
    c = d.groupby("PlantGroup").size()
    return pd.DataFrame({"PlantGroup": ["Below 10", "10 or above"],
                         "Count": [int(c.get("Below 10", 0)), int(c.get("10 or above", 0))]})


def q068():
    d = q063()
    d = d[d.PlantGroup == "10 or above"]
    return d.sort_values("PlantNumber", kind="stable").reset_index(drop=True)


def q069():
    return add_suffix(base)


def q070():
    return add_frequency(base)


def q071():
    d = add_frequency(base)
    return d.groupby("PayFrequency").size().reset_index(name="Count")


def q072():
    d = add_frequency(base)
    return d[d.PayFrequency == "Monthly"].reset_index(drop=True)


def q073():
    d = add_frequency(base)
    return d[d.PayFrequency == "Weekly"].reset_index(drop=True)


def q074():
    d = add_plant(add_frequency(base))
    t = pd.crosstab(d.PlantNumber, d.PayFrequency).reset_index()
    t.columns.name = None
    return t[["PlantNumber", "Monthly", "Weekly"]]


def q075():
    d = add_suffix(base)
    letters = d.Suffix.str.replace(r"\d", "", regex=True)
    d["CodeLength"] = letters.str.len().map({1: "One letter", 2: "Two letters"})
    return d


def q076():
    d = add_suffix(base)
    letters = d.Suffix.str.replace(r"\d", "", regex=True)
    c = letters.value_counts()
    codes = ["M", "Mo", "W", "We"]
    return pd.DataFrame({"PayCode": codes, "Count": [int(c.get(k, 0)) for k in codes]})


EXTRACT_HOW = ("=--TEXTBEFORE(TEXTAFTER(A2,\"-\"),{\"M\",\"W\"}) (TEXTAFTER takes the part after the dash, "
               "TEXTBEFORE with an array of delimiters cuts off the pay letters, -- turns the text into a number). "
               "Older Excel: =VALUE(MID(A2,FIND(\"-\",A2)+1,LEN(A2)-FIND(\"-\",A2)-IF(ISNUMBER(--RIGHT(A2,2)),1,2))) or Flash Fill, then VALUE.")

META = {
    "Q061": dict(how=EXTRACT_HOW, helpers=[add_plant],
                 assume="Result = the original three columns plus PlantNumber (a number, so '3' and 3 compare equal)."),
    "Q062": dict(how="With the plant number from Q061 in column D: =IF(D2<5,\"Below 5\",\"5 or above\"). Compare the number, not the text – \"10\"<\"5\" is TRUE as text.",
                 helpers=[add_plant, band], assume=""),
    "Q063": dict(how="With the plant number in column D: =IF(D2<10,\"Below 10\",\"10 or above\"). Make sure D holds numbers (VALUE or --), otherwise text '10' sorts before '9'.",
                 helpers=[add_plant, band], assume=""),
    "Q064": dict(how="With the plant number in column D: =IF(D2<15,\"Below 15\",\"15 or above\").",
                 helpers=[add_plant, band], assume=""),
    "Q065": dict(how="Nested IF or IFS on the numeric plant number: =IFS(D2<=5,\"1–5\",D2<=10,\"6–10\",TRUE,\"Above 10\"). Test the bands from the bottom up so each test only needs the upper limit.",
                 helpers=[add_plant], assume="Labels use the en dash exactly as in the prompt ('1–5', '6–10'); a checker should treat '1-5' as equivalent. Plant numbers are all ≥ 1, so no 'below 1' case exists."),
    "Q066": dict(how="=COUNTIFS(D:D,\">=5\",D:D,\"<=12\") on the numeric plant-number column (both ends inclusive).",
                 helpers=[add_plant], assume=""),
    "Q067": dict(how="=COUNTIF(D:D,\"<10\") and =COUNTIF(D:D,\">=10\") on the numeric plant number, or a PivotTable with the Q063 group column in Rows and Count in Values.",
                 helpers=[add_plant, band, q063], assume=""),
    "Q068": dict(how="Filter the Q063 group column to '10 or above' (Data > Filter or =FILTER), then sort by the plant-number column Smallest to Largest (or =SORTBY(FILTER(...),plantcol,1)).",
                 helpers=[add_plant, band, q063], order=True, conf="medium",
                 assume="Ascending plant number (the prompt gives no direction; ascending is the default). Keeps original columns plus PlantNumber and PlantGroup. Rows with the same plant number keep sheet order; any order within a plant number is equally correct."),
    "Q069": dict(how="=TEXTAFTER(A2,\"-\"), or older Excel =MID(A2,FIND(\"-\",A2)+1,99) / =RIGHT(A2,LEN(A2)-FIND(\"-\",A2)).",
                 helpers=[add_suffix], assume="Result = original columns plus Suffix (e.g. '3Mo')."),
    "Q070": dict(how="Test the letters at the end of the suffix: =IF(ISNUMBER(SEARCH(\"M\",E2)),\"Monthly\",\"Weekly\"), since M/Mo mean Monthly and W/We mean Weekly.",
                 helpers=[add_suffix, add_frequency], assume="Result = original columns plus Suffix and PayFrequency."),
    "Q071": dict(how="PivotTable with PayFrequency in Rows and Count of EmployeeCode in Values, or =COUNTIF(F:F,\"Monthly\") and =COUNTIF(F:F,\"Weekly\").",
                 helpers=[add_suffix, add_frequency], assume=""),
    "Q072": dict(how="Filter the PayFrequency column to 'Monthly' (AutoFilter or =FILTER(A2:F598,F2:F598=\"Monthly\")).",
                 helpers=[add_suffix, add_frequency], assume="Keeps original columns plus Suffix and PayFrequency; sheet order."),
    "Q073": dict(how="Filter the PayFrequency column to 'Weekly' (AutoFilter or =FILTER(A2:F598,F2:F598=\"Weekly\")).",
                 helpers=[add_suffix, add_frequency], assume="Keeps original columns plus Suffix and PayFrequency; sheet order."),
    "Q074": dict(how="PivotTable with the numeric plant number in Rows, PayFrequency in Columns and Count of EmployeeCode in Values. Use the plant number alone (not country+plant) so plant 3 in Japan and plant 3 in Germany fall into one row.",
                 helpers=[add_plant, add_suffix, add_frequency],
                 assume="Laid out as a crosstab (PlantNumber rows × Monthly/Weekly columns), Grand Totals omitted."),
    "Q075": dict(how="Check whether the second-to-last character of the suffix is a digit: =IF(ISNUMBER(--MID(E2,LEN(E2)-1,1)),\"One letter\",\"Two letters\"). If it is a digit, only one letter follows (M or W); otherwise two (Mo or We). Alternatively Flash Fill the letters and use LEN.",
                 helpers=[add_suffix], assume="Result = original columns plus Suffix and CodeLength."),
    "Q076": dict(how="Make a letters-only helper, e.g. =IF(ISNUMBER(--MID(E2,LEN(E2)-1,1)),RIGHT(E2,1),RIGHT(E2,2)), then a PivotTable or COUNTIF on it (exact match, so M and Mo stay separate). Or count straight on the suffix with wildcards: COUNTIF(E:E,\"*M\") for M and COUNTIF(E:E,\"*Mo\") for Mo – but not \"*M*\", which would catch both.",
                 helpers=[add_suffix],
                 assume="'We' never appears in the data, so its count is 0 (included as a row because the prompt asks for it)."),
}


def src(f):
    return inspect.getsource(f).strip()


PRE = ("import pandas as pd\nDATA = 'datasets/Analytics_mindset_case_studies_ETL_Case3_Excel.xlsx'\n")


def main():
    qs = json.loads((HERE / "questions.json").read_text())["questions"]
    index = []
    for q in qs:
        qid = q["id"]
        m = META[qid]
        func = globals()["q" + qid[1:]]
        t = func()
        seen, parts = set(), [src(load)]
        for h in m["helpers"]:
            if h.__name__ not in seen:
                seen.add(h.__name__)
                parts.append(src(h))
        sol = PRE + "\n".join(parts) + "\nbase = load()\n" + src(func) + f"\nresult = {func.__name__}()"
        t.to_csv(OUT / f"{qid}.csv", index=False, encoding="utf-8")
        index.append({
            "id": qid, "kind": "table", "order_matters": m.get("order", False), "row_count": int(len(t)),
            "solution": sol, "how_to": m["how"], "assumptions": m["assume"],
            "confidence": m.get("conf", "high"),
        })
    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False))
    assert len(index) == len(qs), (len(index), len(qs))
    print(f"codes: {len(index)} questions written")


if __name__ == "__main__":
    main()
