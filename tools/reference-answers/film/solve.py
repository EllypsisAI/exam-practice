"""Reference answers for dataset `film` (NYC_Film_Permits.txt).

Run from BASE:  .venv/bin/python answers/film/solve.py

Raw-data facts this script relies on (checked when it was written):
- Comma-delimited, double-quoted where a field contains commas (ParkingHeld, EventAgency,
  PolicePrecinct(s)). 33,502 data rows, 14 columns, no blanks, no duplicate EventIDs.
- Dates are US M/D/YYYY H:MM (24-hour clock, no seconds), e.g. 7/18/2016 6:00. On a computer with
  Danish/European regional settings Excel would misread them (day/month swapped or left as text),
  so they are parsed explicitly with format %m/%d/%Y %H:%M.
- ZipCode is mostly 5 digits; 13 rows hold 'N/A' or '83'. Kept as text, never used in answers.
"""
import inspect
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DATA = BASE / "datasets" / "NYC_Film_Permits.txt"
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

DT_COLS = ["StartDateTime", "EndDateTime", "EnteredOn"]
SHOOT = "Shooting Permit"


def load():
    df = pd.read_csv(DATA, dtype=str, keep_default_na=False)
    for c in DT_COLS:
        df[c] = pd.to_datetime(df[c], format="%m/%d/%Y %H:%M")
    df["EventID"] = df["EventID"].astype(int)
    return df


df = load()


def dur_h(d):
    """Duration in hours, as Excel's =(EndDateTime-StartDateTime)*24."""
    return (d["EndDateTime"] - d["StartDateTime"]).dt.total_seconds() / 3600


def lead_d(d):
    """Lead time in days, as Excel's =StartDateTime-EnteredOn (fractional days)."""
    return (d["StartDateTime"] - d["EnteredOn"]).dt.total_seconds() / 86400


def counts(d, col, name="Count"):
    out = d.groupby(col).size().reset_index(name=name)
    return out.sort_values([name, col], ascending=[False, True]).reset_index(drop=True)


def crosstab(d, rows, cols):
    t = pd.crosstab(d[rows], d[cols]).reset_index()
    t.columns.name = None
    return t


# ---------------------------------------------------------------- borough-parametrised blocks
def show_shooting(borough):
    d = df[(df.EventType == SHOOT) & (df.Borough == borough)]
    return d.sort_values("StartDateTime", kind="stable").reset_index(drop=True)


def shooting_vs_other(borough):
    d = df[df.Borough == borough]
    n_shoot = int((d.EventType == SHOOT).sum())
    return pd.DataFrame({"PermitGroup": ["Shooting Permit", "Other permits"],
                         "Count": [n_shoot, len(d) - n_shoot]})


def shooting_by_category(borough):
    d = df[(df.EventType == SHOOT) & (df.Borough == borough)]
    return counts(d, "Category")


def type_by_category(borough):
    d = df[df.Borough == borough]
    return crosstab(d, "EventType", "Category")


def avg_duration(borough):
    d = df[(df.EventType == SHOOT) & (df.Borough == borough)]
    return pd.DataFrame({"AverageDurationHours": [dur_h(d).mean()]})


def long_shoots(borough):
    d = df[(df.EventType == SHOOT) & (df.Borough == borough)].copy()
    d["DurationHours"] = dur_h(d)
    d = d[d.DurationHours > 24]
    return d.sort_values("DurationHours", ascending=False, kind="stable").reset_index(drop=True)


def broadway(borough):
    d = df[(df.EventType == SHOOT) & (df.Borough == borough)]
    n = int(d.ParkingHeld.str.contains("broadway", case=False, regex=False).sum())
    return pd.DataFrame({"Count": [n]})


# ---------------------------------------------------------------- year-parametrised blocks
def shoots_in_year(year):
    d = df[(df.EventType == SHOOT) & (df.StartDateTime.dt.year == year)]
    return pd.DataFrame({"Count": [len(d)]})


def avg_lead(year):
    d = df[(df.EventType == SHOOT) & (df.StartDateTime.dt.year == year)]
    return pd.DataFrame({"AverageLeadTimeDays": [lead_d(d).mean()]})


def rank_boroughs(year):
    d = df[(df.EventType == SHOOT) & (df.StartDateTime.dt.year == year)]
    return counts(d, "Borough")


# ---------------------------------------------------------------- column-parametrised blocks
def most_common(col):
    c = counts(df, col)
    return c.head(1).reset_index(drop=True)


# ---------------------------------------------------------------- one-offs
def q001():
    return None  # import + explanation: not checkable


def q057():
    d = df.copy()
    d = d[dur_h(d) > 12]
    return pd.DataFrame({"AverageLeadTimeDays": [lead_d(d).mean()]})


def q060():
    return crosstab(df, "Borough", "Country")


# ---------------------------------------------------------------- how-to texts
HOW = {
    "show": "Filter EventType = 'Shooting Permit' and Borough = '{b}' (Data > Filter, or =FILTER(...,(EventType=\"Shooting Permit\")*(Borough=\"{b}\"))), then sort StartDateTime Oldest to Newest. This only works if the dates were imported as real dates (US month/day order), not text.",
    "vs": "Use =COUNTIFS(Borough,\"{b}\",EventType,\"Shooting Permit\") for shooting permits, and =COUNTIFS(Borough,\"{b}\",EventType,\"<>Shooting Permit\") (or the borough total minus the first count) for all other permit types.",
    "cat": "Filter to EventType = 'Shooting Permit' and Borough = '{b}', then build a PivotTable with Category in Rows and Count of EventID in Values; sort the count Largest to Smallest.",
    "xt": "Filter Borough = '{b}' (or put Borough in the PivotTable Filters area), then a PivotTable with EventType in Rows, Category in Columns and Count of EventID in Values.",
    "dur": "Add a helper column =(EndDateTime-StartDateTime)*24 (Excel dates are days, so ×24 gives hours), then =AVERAGEIFS(Hours,EventType,\"Shooting Permit\",Borough,\"{b}\").",
    "long": "Add the hours helper column =(EndDateTime-StartDateTime)*24, filter EventType = 'Shooting Permit', Borough = '{b}' and Hours > 24 (strictly greater), then sort Hours Largest to Smallest.",
    "bway": "=COUNTIFS(EventType,\"Shooting Permit\",Borough,\"{b}\",ParkingHeld,\"*BROADWAY*\") – the * wildcards mean 'anywhere in the text', and COUNTIFS ignores case. Note this also counts streets like 'BROADWAY AVENUE' or 'EAST BROADWAY'.",
    "year": "=COUNTIFS(EventType,\"Shooting Permit\",StartDateTime,\">=\"&DATE({y},1,1),StartDateTime,\"<\"&DATE({y}+1,1,1)), or a helper column =YEAR(StartDateTime) and count where it equals {y}.",
    "lead": "Add a helper column =StartDateTime-EnteredOn (a date difference is already in days, keep the decimals), then =AVERAGEIFS(LeadDays,EventType,\"Shooting Permit\",Year,{y}) using a =YEAR(StartDateTime) helper column.",
    "rank": "Filter EventType = 'Shooting Permit' and YEAR(StartDateTime) = {y} (helper column), then a PivotTable with Borough in Rows and Count of EventID in Values, sorted Largest to Smallest (or COUNTIFS per borough plus RANK).",
    "cnt": "PivotTable with {c} in Rows and Count of EventID in Values, then sort the count Largest to Smallest (or =UNIQUE + COUNTIF, then SORT).",
    "top": "Make the count by {c} (PivotTable: {c} in Rows, Count of EventID in Values), sort Largest to Smallest and take the first row; or =INDEX(list,MATCH(MAX(counts),counts,0)).",
}

ASSUME = {
    "show": "Shooting permit = EventType 'Shooting Permit'. Keeps all 14 original columns. Rows with identical StartDateTime keep file order (any order of ties is equally correct). Dates written as ISO yyyy-mm-dd hh:mm:ss.",
    "vs": "'Other permits' = every non-shooting EventType in the same borough (Theater Load in and Load Outs, Rigging Permit, DCAS Prep/Shoot/Wrap Permit).",
    "cat": "",
    "xt": "All permit types in the borough (not only shooting). Laid out as a PivotTable crosstab (EventType rows × Category columns); empty pivot cells written as 0; Grand Totals omitted.",
    "dur": "Duration = EndDateTime − StartDateTime in hours, including minutes as decimals.",
    "long": "Strictly longer than 24 hours (exactly 24.0 excluded). Extra column DurationHours added. Ties in duration keep file order.",
    "bway": "Case-insensitive substring match, so it also counts e.g. 'EAST BROADWAY' and 'BROADWAY AVENUE'.",
    "year": "Year taken from StartDateTime.",
    "lead": "Lead time = StartDateTime − EnteredOn in fractional days (not rounded to whole days). A handful of permits were entered after they started (negative lead time); they are included as-is.",
    "rank": "Shooting permits only, year from StartDateTime. Output is the count per borough in rank order (no separate rank column).",
    "cnt": "",
    "top": "",
}

# ---------------------------------------------------------------- question table
B = {"Brooklyn": 2, "Manhattan": 14, "Queens": 26, "Bronx": 38, "Staten Island": 50}
Y = {2014: 9, 2015: 21, 2016: 33, 2017: 45}
C = {"EventType": 12, "Borough": 24, "Category": 36, "Country": 48, "SubCategoryName": 58}

SPEC = {}  # qnum -> (func, arg, howkey, fmtargs, order_matters, confidence)
for b, s in B.items():
    SPEC[s] = (show_shooting, b, "show", {"b": b}, True, "high")
    SPEC[s + 1] = (shooting_vs_other, b, "vs", {"b": b}, False, "high")
    SPEC[s + 2] = (shooting_by_category, b, "cat", {"b": b}, True, "high")
    SPEC[s + 3] = (type_by_category, b, "xt", {"b": b}, False, "high")
    SPEC[s + 4] = (avg_duration, b, "dur", {"b": b}, False, "high")
    SPEC[s + 5] = (long_shoots, b, "long", {"b": b}, True, "high")
    SPEC[s + 6] = (broadway, b, "bway", {"b": b}, False, "high")
for y, s in Y.items():
    SPEC[s] = (shoots_in_year, y, "year", {"y": y}, False, "high")
    SPEC[s + 1] = (avg_lead, y, "lead", {"y": y}, False, "medium")
    SPEC[s + 2] = (rank_boroughs, y, "rank", {"y": y}, True, "high")
for c, s in C.items():
    SPEC[s] = (lambda col: counts(df, col), c, "cnt", {"c": c}, True, "high")
    SPEC[s + 1] = (most_common, c, "top", {"c": c}, False, "high")


def fmt_out(t):
    t = t.copy()
    for c in t.columns:
        if pd.api.types.is_datetime64_any_dtype(t[c]):
            t[c] = t[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    return t


PRE = ("import pandas as pd\nDATA = 'datasets/NYC_Film_Permits.txt'\n"
       "DT_COLS = ['StartDateTime', 'EndDateTime', 'EnteredOn']\nSHOOT = 'Shooting Permit'\n" )


def src(f):
    return inspect.getsource(f).strip()


def main():
    qs = json.loads((HERE / "questions.json").read_text())["questions"]
    index = []
    for q in qs:
        qid = q["id"]
        n = int(qid[1:])
        entry = {"id": qid, "kind": "table", "order_matters": False, "row_count": 0,
                 "solution": "", "how_to": "", "assumptions": "", "confidence": "high"}
        if n == 1:
            entry.update(kind="not_checkable", confidence="high",
                         solution="pd.read_csv(path, dtype=str); pd.to_datetime(col, format='%m/%d/%Y %H:%M')",
                         how_to="Use Data > From Text/CSV, set the delimiter to Comma, and in Power Query set the date columns' type with 'Using Locale…' = English (United States) so 7/18/2016 is read as month/day/year. For numbers with a different decimal separator, set the locale (or Advanced: decimal and thousands separator) the same way instead of changing your computer's settings.",
                         assumptions="Import/explanation task: no deterministic result table. The file is comma-delimited with US M/D/YYYY H:MM dates; on a Danish-locale computer a plain open will swap day and month or leave dates as text.")
            index.append(entry)
            continue
        if n == 57:
            t = q057()
            entry.update(solution=PRE + src(load) + "\ndf = load()\n" + src(dur_h) + "\n" + src(lead_d) + "\n" + src(q057) + "\nresult = q057()",
                         how_to="Add two helper columns: Hours =(EndDateTime-StartDateTime)*24 and LeadDays =StartDateTime-EnteredOn, then =AVERAGEIFS(LeadDays,Hours,\">12\").",
                         assumptions="All permit types (the prompt does not restrict to shooting permits). 'Longer than 12 hours' = strictly > 12. Lead time = StartDateTime − EnteredOn in fractional days; a few negative lead times are included as-is.",
                         confidence="medium")
        elif n == 60:
            t = q060()
            entry.update(solution=PRE + src(load) + "\ndf = load()\n" + src(crosstab) + "\n" + src(q060) + "\nresult = q060()",
                         how_to="PivotTable with Borough in Rows, Country in Columns and Count of EventID in Values.",
                         assumptions="All permit types. Laid out as a crosstab (Borough rows × Country columns); empty pivot cells written as 0; Grand Totals omitted.")
        else:
            func, arg, hk, fa, om, conf = SPEC[n]
            t = func(arg)
            helpers = [load]
            if hk in ("dur", "long"):
                helpers.append(dur_h)
            if hk == "lead":
                helpers.append(lead_d)
            if hk in ("cat", "rank", "cnt", "top"):
                helpers.append(counts)
            if hk == "xt":
                helpers.append(crosstab)
            body = PRE + "\n".join(src(h) for h in helpers) + "\ndf = load()\n"
            if hk == "cnt":
                body += f"result = counts(df, {arg!r})"
            else:
                body += src(func) + f"\nresult = {func.__name__}({arg!r})"
            a = ASSUME[hk]
            entry.update(solution=body, how_to=HOW[hk].format(**fa), assumptions=a,
                         order_matters=om, confidence=conf)
            if hk in ("cnt",) and arg in ("Country",):
                entry["assumptions"] = "All permit types."
            if hk == "cnt" and not entry["assumptions"]:
                entry["assumptions"] = "All permit types (no EventType filter)."
            if hk == "top":
                entry["assumptions"] = "All permit types (no EventType filter)."
        t = fmt_out(t)
        if len(t) > 5000:
            entry["assumptions"] += f" Large result: {len(t)} rows."
        t.to_csv(OUT / f"{qid}.csv", index=False, encoding="utf-8")
        entry["row_count"] = int(len(t))
        index.append(entry)
    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False))
    assert len(index) == len(qs), (len(index), len(qs))
    print(f"film: {len(index)} questions written")


if __name__ == "__main__":
    main()
