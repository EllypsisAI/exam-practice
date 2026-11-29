"""Reference answers for the `pcards` SQL dataset (pcards.db, reduced practice copy).

Run from BASE:  .venv/bin/python answers/pcards/solve.py

Conventions from the dataset context: whole database unless a Year/Month is named;
positive purchases are Amount > 0, refunds are Amount < 0; FullName is the person
identifier; use the Year/Month columns, not the date text.

Every answer is produced by running the SQL stored in index.json ("solution") on
datasets/pcards.db. Where a second plausible reading exists, the alternative SQL is
also run; if it changes the result, that is recorded in "assumptions" and confidence
is lowered. Nothing is written by hand.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DB = BASE / "datasets" / "pcards.db"
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def run(sql):
    return pd.read_sql_query(sql, con)


def norm_rows(df):
    """Multiset of rows with text upper-cased and floats rounded, for comparing readings.
    Upper-casing makes a case-folded grouping compare equal when it merges nothing."""
    rows = []
    for rec in df.itertuples(index=False):
        rows.append(tuple(round(v, 4) if isinstance(v, float) else (v.upper() if isinstance(v, str) else v)
                          for v in rec))
    return sorted(rows, key=repr)


NAME_ALT = "grouping by UPPER(FullName), which merges the same person written as 'A ADKINS' and 'A Adkins'"
NAME_NOTE = ("Grouped by FullName exactly as stored (the context says FullName is the person identifier). "
             "Names are all-caps up to mid-2012 and mixed case afterwards, so the same person can appear "
             "under two spellings.")


def vendor_like(s):
    return f"Vendor LIKE '%{s}%'"


def vendor_cs(s):
    return f"instr(Vendor, '{s}') > 0"


def vendor_note(s):
    """Literal substring match note, with real examples of vendors that match without starting with the text."""
    ex = run(f"SELECT DISTINCT Vendor FROM pcards WHERE Amount > 0 AND {vendor_like(s)} "
             f"AND UPPER(Vendor) NOT LIKE '{s}%' ORDER BY Vendor LIMIT 3")["Vendor"].tolist()
    note = (f"Uses LIKE, which is case-insensitive in SQLite, so mixed-case spellings of {s} also match. "
            "It matches the text anywhere in the vendor name")
    if ex:
        note += " (e.g. " + ", ".join(f"'{v}'" for v in ex) + ")"
    note += "."
    if s == "AMAZON":
        note += " This includes 'STAFF DA AMAZONIA', which is probably not Amazon but contains the text."
    return note
VENDOR_ALT = "a case-sensitive match (instr/GLOB), which only finds upper-case spellings"


# ---------------------------------------------------------------- templates
def q_year_total(y):
    return dict(
        sql=(f"SELECT COUNT(*) AS purchases, SUM(Amount) AS total_amount\nFROM pcards\n"
             f"WHERE Year = {y} AND Amount > 0;"),
        how_to=(f"Filter WHERE Year = {y} AND Amount > 0 (positive amounts are purchases, negatives are "
                "refunds), then COUNT(*) and SUM(Amount) in one SELECT."),
        assumptions="",
    )


def q_by_month(y):
    return dict(
        sql=(f"SELECT Month, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Year = {y} AND Amount > 0\n"
             "GROUP BY Month\nORDER BY Month;"),
        order=True,
        how_to=(f"Filter WHERE Year = {y} AND Amount > 0, GROUP BY Month, SUM(Amount), and ORDER BY Month. "
                "Month is stored as a number, so it sorts 1-12 correctly."),
        assumptions="",
    )


def q_big_holders(y, t):
    return dict(
        sql=(f"SELECT FullName, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Year = {y} AND Amount > 0\n"
             f"GROUP BY FullName\nHAVING SUM(Amount) > {t}\nORDER BY total_amount DESC;"),
        alt=(f"SELECT UPPER(FullName) AS FullName, SUM(Amount) AS total_amount\nFROM pcards\n"
             f"WHERE Year = {y} AND Amount > 0\nGROUP BY UPPER(FullName)\nHAVING SUM(Amount) > {t};"),
        alt_label=NAME_ALT,
        order=True,
        how_to=(f"Filter WHERE Year = {y} AND Amount > 0, GROUP BY FullName, keep groups with "
                f"HAVING SUM(Amount) > {t} (a condition on a total needs HAVING, not WHERE), and ORDER BY the total DESC."),
        assumptions=NAME_NOTE,
    )


def q_refunds_year(y):
    return dict(
        sql=(f"SELECT COUNT(*) AS refunds, -SUM(Amount) AS refund_value\nFROM pcards\n"
             f"WHERE Year = {y} AND Amount < 0;"),
        how_to=(f"Filter WHERE Year = {y} AND Amount < 0 (refunds are negative), COUNT(*) them, and turn the "
                "negative sum into a positive value with -SUM(Amount) or ABS(SUM(Amount))."),
        assumptions="Refund value reported as a positive number (the negated sum of the negative amounts).",
    )


def q_holder_month(y):
    return dict(
        sql=(f"SELECT FullName, Month, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Year = {y} AND Amount > 0\n"
             "GROUP BY FullName, Month;"),
        alt=(f"SELECT UPPER(FullName) AS FullName, Month, SUM(Amount) AS total_amount\nFROM pcards\n"
             f"WHERE Year = {y} AND Amount > 0\nGROUP BY UPPER(FullName), Month;"),
        alt_label=NAME_ALT,
        how_to=(f"Filter WHERE Year = {y} AND Amount > 0, then GROUP BY FullName, Month (two grouping columns "
                "give one row per person per month) and SUM(Amount)."),
        assumptions=NAME_NOTE,
    )


def q_big_rows(t):
    return dict(
        sql=(f"SELECT FullName, Vendor, Amount\nFROM pcards\nWHERE Amount > {t}\nORDER BY Amount DESC;"),
        order=True,
        how_to=(f"No grouping: select the three columns, filter WHERE Amount > {t} (this also excludes refunds), "
                "and ORDER BY Amount DESC. No Year filter, because the question names none."),
        assumptions="Whole database (all years). Rows with equal amounts may appear in any order.",
    )


def q_vendors_over(t):
    return dict(
        sql=(f"SELECT Vendor, COUNT(*) AS purchases, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Amount > 0\n"
             f"GROUP BY Vendor\nHAVING SUM(Amount) > {t};"),
        alt=(f"SELECT UPPER(TRIM(Vendor)) AS Vendor, COUNT(*) AS purchases, SUM(Amount) AS total_amount\n"
             f"FROM pcards\nWHERE Amount > 0\nGROUP BY UPPER(TRIM(Vendor))\nHAVING SUM(Amount) > {t};"),
        alt_label="grouping by UPPER(Vendor), which merges vendor names that differ only in capitals",
        how_to=("Filter WHERE Amount > 0, GROUP BY Vendor, show COUNT(*) and SUM(Amount), and keep vendors with "
                f"HAVING SUM(Amount) > {t}. Whole database, as no year is named."),
        assumptions="Whole database (all years). Vendor grouped exactly as stored.",
    )


def q_refund_holders(t):
    return dict(
        sql=(f"SELECT FullName, COUNT(*) AS refunds, -SUM(Amount) AS refund_value\nFROM pcards\nWHERE Amount < 0\n"
             f"GROUP BY FullName\nHAVING -SUM(Amount) > {t};"),
        alt=(f"SELECT UPPER(FullName) AS FullName, COUNT(*) AS refunds, -SUM(Amount) AS refund_value\nFROM pcards\n"
             f"WHERE Amount < 0\nGROUP BY UPPER(FullName)\nHAVING -SUM(Amount) > {t};"),
        alt_label=NAME_ALT,
        how_to=("Filter WHERE Amount < 0, GROUP BY FullName, show COUNT(*) and -SUM(Amount) (the positive refund "
                f"value), and keep people with HAVING -SUM(Amount) > {t}. Comparing the raw negative sum with "
                f"> {t} would return nothing."),
        assumptions="Whole database (all years). Refund value reported as a positive number. " + NAME_NOTE,
    )


def q_vendor_total(s):
    return dict(
        sql=(f"SELECT COUNT(*) AS purchases, SUM(Amount) AS total_amount\nFROM pcards\n"
             f"WHERE Amount > 0 AND {vendor_like(s)};"),
        alt=(f"SELECT COUNT(*) AS purchases, SUM(Amount) AS total_amount\nFROM pcards\n"
             f"WHERE Amount > 0 AND {vendor_cs(s)};"),
        alt_label=VENDOR_ALT,
        how_to=(f"Filter WHERE Amount > 0 AND Vendor LIKE '%{s}%' (% matches any text before/after), then "
                "COUNT(*) and SUM(Amount). Whole database."),
        assumptions="Whole database (all years). " + vendor_note(s),
    )


def q_vendor_holders(s):
    return dict(
        sql=(f"SELECT FullName, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Amount > 0 AND {vendor_like(s)}\n"
             "GROUP BY FullName;"),
        alt=(f"SELECT FullName, SUM(Amount) AS total_amount\nFROM pcards\nWHERE Amount > 0 AND {vendor_cs(s)}\n"
             "GROUP BY FullName;"),
        alt_label=VENDOR_ALT,
        alt2=(f"SELECT UPPER(FullName) AS FullName, SUM(Amount) AS total_amount\nFROM pcards\n"
              f"WHERE Amount > 0 AND {vendor_like(s)}\nGROUP BY UPPER(FullName);"),
        alt2_label=NAME_ALT,
        how_to=(f"Filter WHERE Amount > 0 AND Vendor LIKE '%{s}%', then GROUP BY FullName and SUM(Amount)."),
        assumptions="Whole database (all years). " + vendor_note(s) + " " + NAME_NOTE,
    )


def q_vendor_rows(s):
    return dict(
        sql=(f"SELECT Vendor, Amount\nFROM pcards\nWHERE Amount > 0 AND {vendor_like(s)}\nORDER BY Amount DESC;"),
        alt=(f"SELECT Vendor, Amount\nFROM pcards\nWHERE Amount > 0 AND {vendor_cs(s)}\nORDER BY Amount DESC;"),
        alt_label=VENDOR_ALT,
        order=True,
        how_to=(f"No grouping: select Vendor and Amount, filter WHERE Amount > 0 AND Vendor LIKE '%{s}%', and "
                "ORDER BY Amount DESC."),
        assumptions=("Read as one row per purchase (not a total per vendor), like the 'names, vendors and amounts' "
                     "questions. Whole database. Equal amounts may appear in any order. " + vendor_note(s)),
        base_conf="medium",
    )


QUESTIONS = {
    "Q361": q_year_total(2011), "Q362": q_by_month(2011), "Q363": q_big_holders(2011, 10000),
    "Q364": q_refunds_year(2011), "Q365": q_holder_month(2011), "Q366": q_big_rows(1000),
    "Q367": q_vendors_over(1000), "Q368": q_refund_holders(1000), "Q369": q_vendor_total("AMAZON"),
    "Q370": q_vendor_holders("AMAZON"), "Q371": q_vendor_rows("AMAZON"),
    "Q372": q_year_total(2012), "Q373": q_by_month(2012), "Q374": q_big_holders(2012, 10000),
    "Q375": q_refunds_year(2012), "Q376": q_holder_month(2012), "Q377": q_big_rows(3000),
    "Q378": q_vendors_over(3000), "Q379": q_refund_holders(3000), "Q380": q_vendor_total("WAL-MART"),
    "Q381": q_vendor_holders("WAL-MART"), "Q382": q_vendor_rows("WAL-MART"),
    "Q383": q_year_total(2013), "Q384": q_by_month(2013), "Q385": q_big_holders(2013, 10000),
    "Q386": q_refunds_year(2013), "Q387": q_holder_month(2013), "Q388": q_big_rows(5000),
    "Q389": q_vendors_over(5000), "Q390": q_refund_holders(5000), "Q391": q_vendor_total("HOTEL"),
    "Q392": q_vendor_holders("HOTEL"), "Q393": q_vendor_rows("HOTEL"),
    "Q394": q_year_total(2014), "Q395": q_by_month(2014), "Q396": q_big_holders(2014, 10000),
    "Q397": q_refunds_year(2014), "Q398": q_holder_month(2014), "Q399": q_vendor_total("OFFICE"),
    "Q400": q_vendor_holders("OFFICE"),
}

# Spellings a reader might expect "WAL-MART" to cover but that the literal text does not match.
WALMART_VARIANTS = run("SELECT COUNT(*) AS n FROM pcards WHERE Amount > 0 AND (Vendor LIKE '%WALMART%' "
                       "OR Vendor LIKE '%WAL MART%')")["n"].iloc[0]


def main():
    meta = json.loads((HERE / "questions.json").read_text())
    index = []
    for q in meta["questions"]:
        qid = q["id"]
        spec = QUESTIONS[qid]
        df = run(spec["sql"])
        df.to_csv(RESULTS / f"{qid}.csv", index=False, encoding="utf-8")

        notes = [spec["assumptions"]] if spec["assumptions"] else []
        confidence = spec.get("base_conf", "high")
        for key in ("alt", "alt2"):
            if key in spec:
                alt = run(spec[key])
                if norm_rows(alt) != norm_rows(df):
                    if len(df) == 1 and len(alt) == 1:
                        detail = f"values {alt.iloc[0].tolist()} instead of {df.iloc[0].tolist()}"
                    elif len(alt) != len(df):
                        detail = f"{len(alt)} rows instead of {len(df)}"
                    else:
                        detail = f"same {len(df)} rows but some totals differ"
                    notes.append(f"Alternative reading - {spec[key + '_label']} - gives a different result "
                                 f"({detail}).")
                    confidence = "medium"
        if "WAL-MART" in spec["sql"] and WALMART_VARIANTS:
            notes.append(f"Taken literally: {WALMART_VARIANTS} positive purchases from vendors spelled 'WALMART' "
                         "or 'WAL MART' (no hyphen) are not included.")
        if len(df) > 5000:
            notes.append(f"Large result: {len(df)} rows.")

        index.append({
            "id": qid,
            "kind": "table",
            "order_matters": spec.get("order", False),
            "row_count": int(len(df)),
            "solution": spec["sql"],
            "how_to": spec["how_to"],
            "assumptions": " ".join(notes),
            "confidence": confidence,
        })
        print(f"{qid}: {len(df):>6} rows  {confidence}")

    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert len(index) == len(meta["questions"])
    print(f"{len(index)} questions written")


if __name__ == "__main__":
    main()
