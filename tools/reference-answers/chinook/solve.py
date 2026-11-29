"""Reference answers for the `chinook` dataset (Chinook_Sqlite.sqlite).

Run from BASE:  .venv/bin/python answers/chinook/solve.py
Every result is recomputed from the database (opened read-only) and written to
answers/chinook/results/<QID>.csv plus answers/chinook/index.json.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DB = BASE / "datasets" / "Chinook_Sqlite.sqlite"
OUT = HERE / "results"

TIE_NOTE = ("Rows with equal sort values are ordered by {tb} as a tie-breaker; any order among tied rows is "
            "equally correct.")

specs = []


def add(qid, sql, how_to, order_matters=False, assumptions="", confidence="high"):
    specs.append(dict(id=qid, sql=sql.strip(), how_to=how_to, order_matters=order_matters,
                      assumptions=assumptions, confidence=confidence))


# ---------------------------------------------------------------- per-country question families
def country_block(country, ids):
    q_list, q_cnt, q_cust, q_over30, q_genre = ids
    add(q_list, f"""
SELECT InvoiceId, Total
FROM Invoice
WHERE BillingCountry = '{country}'
ORDER BY Total DESC, InvoiceId;
""", f"Select InvoiceId and Total from Invoice, filter with WHERE BillingCountry = '{country}', and sort with "
     "ORDER BY Total DESC so the largest invoices come first.",
        order_matters=True, assumptions=TIE_NOTE.format(tb="InvoiceId"))
    add(q_cnt, f"""
SELECT COUNT(*) AS invoice_count, SUM(Total) AS total_value
FROM Invoice
WHERE BillingCountry = '{country}';
""", f"Filter Invoice with WHERE BillingCountry = '{country}' and use the aggregates COUNT(*) for the number of "
     "invoices and SUM(Total) for their value. No GROUP BY is needed because you want one summary row.")
    add(q_cust, f"""
SELECT c.FirstName, c.LastName, i.InvoiceId, i.Total
FROM Invoice AS i
JOIN Customer AS c ON c.CustomerId = i.CustomerId
WHERE i.BillingCountry = '{country}';
""", "Customer names live in Customer and totals in Invoice, so JOIN Invoice to Customer ON CustomerId, then "
     f"filter WHERE BillingCountry = '{country}'. One row per invoice.",
        assumptions="Customer name given as separate FirstName and LastName columns (a single concatenated "
                    "name column is equivalent).")
    add(q_over30, f"""
SELECT c.FirstName, c.LastName, SUM(i.Total) AS total_value
FROM Invoice AS i
JOIN Customer AS c ON c.CustomerId = i.CustomerId
WHERE i.BillingCountry = '{country}'
GROUP BY c.CustomerId, c.FirstName, c.LastName
HAVING SUM(i.Total) > 30;
""", f"JOIN Invoice to Customer ON CustomerId, keep rows WHERE BillingCountry = '{country}', GROUP BY the "
     "customer and SUM(Total). The 'above 30' condition is on the aggregated total, so it goes in HAVING, not "
     "WHERE.",
        assumptions="Grouped by CustomerId (names are unique anyway). Totals are summed over the customer's "
                    f"invoices billed to {country} only. Names as separate FirstName/LastName columns.")
    add(q_genre, f"""
SELECT g.Name AS Genre, SUM(il.Quantity) AS units
FROM InvoiceLine AS il
JOIN Invoice AS i ON i.InvoiceId = il.InvoiceId
JOIN Track AS t ON t.TrackId = il.TrackId
JOIN Genre AS g ON g.GenreId = t.GenreId
WHERE i.BillingCountry = '{country}'
GROUP BY g.GenreId, g.Name;
""", "Units sit on InvoiceLine, the country on Invoice and the genre via Track to Genre: JOIN InvoiceLine to "
     "Invoice (InvoiceId), Track (TrackId) and Genre (GenreId), filter "
     f"WHERE BillingCountry = '{country}', then GROUP BY genre name with SUM(Quantity).",
        assumptions="Only genres with at least one unit sold to the country appear (no zero rows).")


def countries_min_invoices(qid, n):
    add(qid, f"""
SELECT BillingCountry, COUNT(*) AS invoice_count, SUM(Total) AS total_value
FROM Invoice
GROUP BY BillingCountry
HAVING COUNT(*) >= {n};
""", "GROUP BY BillingCountry with COUNT(*) and SUM(Total), then keep only groups with "
     f"HAVING COUNT(*) >= {n} ('at least' means >=). HAVING filters groups after aggregation; WHERE cannot.")


def countries_total_above(qid, n):
    add(qid, f"""
SELECT BillingCountry, SUM(Total) AS total_value
FROM Invoice
GROUP BY BillingCountry
HAVING SUM(Total) > {n}
ORDER BY total_value DESC, BillingCountry;
""", f"GROUP BY BillingCountry with SUM(Total), keep groups with HAVING SUM(Total) > {n}, and ORDER BY the "
     "summed total DESC.", order_matters=True, assumptions=TIE_NOTE.format(tb="BillingCountry")
        + (" Every country's total exceeds 30, so all 24 countries qualify." if n == 30 else ""))


def invoices_above(qid, n):
    add(qid, f"""
SELECT InvoiceId, Total
FROM Invoice
WHERE Total > {n}
ORDER BY Total DESC, InvoiceId;
""", f"Select InvoiceId and Total from Invoice with WHERE Total > {n} and ORDER BY Total DESC for highest first.",
        order_matters=True, assumptions=TIE_NOTE.format(tb="InvoiceId"))


def customers_invoices_above(qid, n):
    add(qid, f"""
SELECT c.FirstName, c.LastName, i.Total
FROM Invoice AS i
JOIN Customer AS c ON c.CustomerId = i.CustomerId
WHERE i.Total > {n};
""", f"JOIN Invoice to Customer ON CustomerId and filter individual invoices with WHERE Total > {n}. This is a "
     "row filter on each invoice, not a per-customer SUM, so no GROUP BY.",
        assumptions="One row per qualifying invoice (a customer with several such invoices appears several "
                    "times). Only the requested columns are shown; adding InvoiceId is also reasonable.")


def tracks_priced_above(qid, p):
    add(qid, f"""
SELECT COUNT(*) AS track_count, AVG(UnitPrice) AS avg_price
FROM Track
WHERE UnitPrice > {p};
""", f"Filter Track with WHERE UnitPrice > {p} and use COUNT(*) and AVG(UnitPrice). Note that '> 0.99' "
     "excludes tracks priced exactly 0.99.",
        assumptions="Uses the catalogue price Track.UnitPrice (not InvoiceLine.UnitPrice).")


# ---------------------------------------------------------------- the question bank, in order
country_block("Brazil", ("Q311", "Q312", "Q313", "Q314", "Q315"))
countries_min_invoices("Q316", 10)
add("Q317", """
SELECT BillingCountry, COUNT(*) AS invoice_count, SUM(Total) AS total_value, AVG(Total) AS avg_value
FROM Invoice
GROUP BY BillingCountry;
""", "GROUP BY BillingCountry and compute COUNT(*), SUM(Total) and AVG(Total) in the same SELECT. Each "
     "aggregate is calculated per country group.")
country_block("Germany", ("Q318", "Q319", "Q320", "Q321", "Q322"))
countries_min_invoices("Q323", 15)
add("Q324", """
SELECT CustomerId, COUNT(*) AS invoice_count, SUM(Total) AS total_value, AVG(Total) AS avg_value
FROM Invoice
GROUP BY CustomerId;
""", "GROUP BY CustomerId on the Invoice table and compute COUNT(*), SUM(Total) and AVG(Total). No join is "
     "needed because CustomerId is already on Invoice.")
country_block("France", ("Q325", "Q326", "Q327", "Q328", "Q329"))
countries_min_invoices("Q330", 20)
country_block("USA", ("Q331", "Q332", "Q333", "Q334", "Q335"))
countries_total_above("Q336", 30)
country_block("Canada", ("Q337", "Q338", "Q339", "Q340", "Q341"))
countries_total_above("Q342", 50)
country_block("United Kingdom", ("Q343", "Q344", "Q345", "Q346", "Q347"))
countries_total_above("Q348", 100)
invoices_above("Q349", 10)
tracks_priced_above("Q350", 0.99)
customers_invoices_above("Q351", 10)
add("Q352", """
SELECT t.Name, SUM(il.Quantity) AS units
FROM InvoiceLine AS il
JOIN Track AS t ON t.TrackId = il.TrackId
GROUP BY t.TrackId, t.Name
HAVING SUM(il.Quantity) > 1;
""", "JOIN InvoiceLine to Track ON TrackId, GROUP BY the track and SUM(Quantity), then keep only "
     "HAVING SUM(Quantity) > 1. Group by TrackId, not by Name: different tracks can share a name.",
    assumptions="A 'track' is one TrackId. 199 track names are shared by several TrackIds, so the same name can "
                "appear on more than one row; grouping by Name instead gives 320 rows rather than 256. "
                "'Purchased more than once' read as total units > 1 (identical to more than one invoice line "
                "here because every Quantity is 1).",
    confidence="medium")
invoices_above("Q353", 15)
tracks_priced_above("Q354", 1)
customers_invoices_above("Q355", 15)
add("Q356", """
SELECT a.Title, SUM(il.Quantity) AS units
FROM InvoiceLine AS il
JOIN Track AS t ON t.TrackId = il.TrackId
JOIN Album AS a ON a.AlbumId = t.AlbumId
GROUP BY a.AlbumId, a.Title
ORDER BY units DESC, a.Title;
""", "Units are on InvoiceLine and titles on Album, linked through Track: JOIN InvoiceLine to Track (TrackId) "
     "and Album (AlbumId), GROUP BY album with SUM(Quantity), then ORDER BY that sum DESC.",
    order_matters=True,
    assumptions="Only albums with at least one purchase are listed (inner joins). " + TIE_NOTE.format(tb="Title"))
invoices_above("Q357", 20)
add("Q358", """
SELECT UnitPrice, COUNT(*) AS track_count
FROM Track
GROUP BY UnitPrice;
""", "GROUP BY UnitPrice on the Track table and COUNT(*) the rows in each price group.",
    assumptions="Uses the catalogue price Track.UnitPrice.")
customers_invoices_above("Q359", 20)
add("Q360", """
SELECT g.Name AS Genre, SUM(il.Quantity) AS units
FROM InvoiceLine AS il
JOIN Track AS t ON t.TrackId = il.TrackId
JOIN Genre AS g ON g.GenreId = t.GenreId
GROUP BY g.GenreId, g.Name
HAVING SUM(il.Quantity) > 100;
""", "JOIN InvoiceLine to Track (TrackId) and Genre (GenreId), GROUP BY genre with SUM(Quantity), and keep "
     "HAVING SUM(Quantity) > 100 because the condition is on the aggregated units.")


# ---------------------------------------------------------------- run
def main():
    questions = json.loads((HERE / "questions.json").read_text())["questions"]
    qids = [q["id"] for q in questions]
    by_id = {s["id"]: s for s in specs}
    assert sorted(by_id) == sorted(qids), set(by_id) ^ set(qids)

    OUT.mkdir(exist_ok=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    index = []
    for qid in qids:
        s = by_id[qid]
        df = pd.read_sql_query(s["sql"], con)
        df.to_csv(OUT / f"{qid}.csv", index=False, encoding="utf-8")
        assumptions = s["assumptions"]
        if len(df) > 5000:
            assumptions = (assumptions + f" Result has {len(df)} rows.").strip()
        index.append(dict(id=qid, kind="table", order_matters=s["order_matters"], row_count=len(df),
                          solution=s["sql"], how_to=s["how_to"], assumptions=assumptions,
                          confidence=s["confidence"]))
    con.close()
    (HERE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"chinook: {len(index)} entries written for {len(qids)} questions")


if __name__ == "__main__":
    main()
