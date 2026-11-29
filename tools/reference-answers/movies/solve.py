"""Reference answers for the `movies` SQL dataset (movies.db, reduced practice copy).

Run from BASE:  .venv/bin/python answers/movies/solve.py

Every answer is produced by running the SQL stored in index.json ("solution") on
datasets/movies.db. Where a second plausible reading exists, the alternative SQL is
also run and, if it gives a different result, the difference is recorded in
"assumptions" and confidence is lowered. Nothing is written by hand.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DB = BASE / "datasets" / "movies.db"
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def run(sql):
    return pd.read_sql_query(sql, con)


def norm_rows(df):
    """Multiset of rows, floats rounded, for comparing two readings."""
    rows = []
    for rec in df.itertuples(index=False):
        rows.append(tuple(round(v, 6) if isinstance(v, float) else v for v in rec))
    return sorted(rows, key=repr)


def sq(s):
    return s.replace("'", "''")


# ---------------------------------------------------------------- templates
def q_titles(y):
    return dict(
        sql=f"SELECT title\nFROM movies\nWHERE year = {y}\nORDER BY title;",
        order=True,
        how_to=(f"Filter the movies table with WHERE year = {y} and sort with ORDER BY title "
                "(ascending is the default). No join is needed because the title and year are both in movies."),
        assumptions=("Sorted with SQLite's default (binary) collation, so uppercase letters, digits and "
                     "punctuation sort before lowercase; duplicate titles are kept because they are different movies."),
    )


def q_avg_count(y):
    return dict(
        sql=(f"SELECT AVG(r.rating) AS avg_rating, COUNT(*) AS rated_movies\nFROM movies m\n"
             f"JOIN ratings r ON r.movie_id = m.id\nWHERE m.year = {y};"),
        how_to=("JOIN movies to ratings on ratings.movie_id = movies.id (the inner join keeps only rated movies), "
                f"filter WHERE year = {y}, then use AVG(rating) and COUNT(*) in the same SELECT."),
        assumptions="'Rated movies' = movies with a row in the ratings table.",
    )


def q_top(y):
    return dict(
        sql=(f"SELECT m.title, r.rating\nFROM movies m\nJOIN ratings r ON r.movie_id = m.id\n"
             f"WHERE m.year = {y} AND r.rating >= 8\nORDER BY r.rating DESC, m.title;"),
        order=True,
        how_to=("JOIN movies to ratings on movie_id = id, keep WHERE year = "
                f"{y} AND rating >= 8 (>= because 'at least 8' includes 8.0), and ORDER BY rating DESC."),
        assumptions="Many movies share a rating; ties are broken by title here but any order within a tie is correct.",
    )


def q_directors(y):
    return dict(
        sql=(f"SELECT p.name, COUNT(*) AS movies\nFROM directors d\nJOIN movies m ON m.id = d.movie_id\n"
             f"JOIN people p ON p.id = d.person_id\nWHERE m.year = {y}\nGROUP BY p.id, p.name\n"
             "HAVING COUNT(*) >= 2;"),
        alt=(f"SELECT p.name, COUNT(*) AS movies\nFROM directors d\nJOIN movies m ON m.id = d.movie_id\n"
             f"JOIN people p ON p.id = d.person_id\nWHERE m.year = {y}\nGROUP BY p.name\nHAVING COUNT(*) >= 2;"),
        alt_label="grouping by name instead of person id (merges different people who share a name)",
        how_to=("JOIN directors to movies (movie_id = id) and to people (person_id = id), filter WHERE year = "
                f"{y}, GROUP BY the director, then keep groups with HAVING COUNT(*) >= 2. "
                "HAVING (not WHERE) is needed because the condition is on the count."),
        assumptions="Grouped by person id, so two different directors with the same name are counted separately.",
    )


def q_actors(y):
    return dict(
        sql=(f"SELECT name\nFROM people\nWHERE id IN (\n    SELECT s.person_id\n    FROM stars s\n"
             f"    JOIN movies m ON m.id = s.movie_id\n    WHERE m.year = {y}\n);"),
        alt=(f"SELECT DISTINCT p.name\nFROM stars s\nJOIN movies m ON m.id = s.movie_id\n"
             f"JOIN people p ON p.id = s.person_id\nWHERE m.year = {y};"),
        alt_label="SELECT DISTINCT name (merges different people who share a name)",
        how_to=("Find the person_ids in stars whose movie has year = "
                f"{y} (JOIN stars to movies), then return their names from people. Use WHERE id IN (subquery) "
                "or SELECT DISTINCT on the person so that an actor in several movies appears only once."),
        assumptions=("'Each person listed once' read as one row per distinct person (people.id); "
                     "the output shows only the name."),
    )


def q_votes(y):
    return dict(
        sql=(f"SELECT COUNT(*) AS movies\nFROM movies m\nJOIN ratings r ON r.movie_id = m.id\n"
             f"WHERE m.year = {y} AND r.votes >= 10000;"),
        how_to=("JOIN movies to ratings on movie_id = id, filter WHERE year = "
                f"{y} AND votes >= 10000, and COUNT(*) the rows."),
        assumptions="",
    )


def q_years_over(n):
    return dict(
        sql=(f"SELECT year, COUNT(*) AS movies\nFROM movies\nGROUP BY year\nHAVING COUNT(*) > {n}\n"
             "ORDER BY movies DESC;"),
        order=True,
        how_to=(f"GROUP BY year on the movies table, keep groups with HAVING COUNT(*) > {n}, and ORDER BY the "
                "count DESC. All movies count, rated or not, so no join is needed."),
        assumptions="Counts all movies in the movies table (rated or not), including future release years.",
    )


def q_avg_by_year(a, b):
    return dict(
        sql=(f"SELECT m.year, AVG(r.rating) AS avg_rating\nFROM movies m\nJOIN ratings r ON r.movie_id = m.id\n"
             f"WHERE m.year BETWEEN {a} AND {b}\nGROUP BY m.year\nORDER BY m.year;"),
        how_to=(f"JOIN movies to ratings, filter WHERE year BETWEEN {a} AND {b} (inclusive at both ends), then "
                "GROUP BY year and take AVG(rating)."),
        assumptions="Averages over rated movies only (unrated movies have no rating to average).",
    )


def q_cast(title, y):
    return dict(
        sql=(f"SELECT name\nFROM people\nWHERE id IN (\n    SELECT s.person_id\n    FROM stars s\n"
             f"    JOIN movies m ON m.id = s.movie_id\n    WHERE m.title = '{sq(title)}' AND m.year = {y}\n);"),
        how_to=(f"Find the movie with WHERE title = '{title}' AND year = {y} (the year avoids picking a remake), "
                "take its person_ids from stars, and return the matching names from people."
                + (" Inside an SQL text literal an apostrophe is written twice: 'Sorcerer''s'." if "'" in title else "")),
        assumptions="",
    )


def q_contains(s):
    return dict(
        sql=(f"SELECT title, year\nFROM movies\nWHERE title LIKE '%{s}%'\nORDER BY year;"),
        alt=(f"SELECT title, year\nFROM movies\nWHERE instr(title, '{s}') > 0\nORDER BY year;"),
        alt_label="a case-sensitive match (instr/GLOB), which drops titles spelled with different capitals",
        order=True,
        how_to=(f"Use WHERE title LIKE '%{s}%' (the % wildcards allow any text before and after) and "
                "ORDER BY year (ascending = oldest first)."),
        assumptions=("Uses LIKE, which is case-insensitive in SQLite. Movies from the same year may appear "
                     "in any order."),
    )


QUESTIONS = {
    "Q256": q_titles(2000), "Q257": q_avg_count(2000), "Q258": q_top(2000), "Q259": q_directors(2000),
    "Q260": q_actors(2000), "Q261": q_votes(2000), "Q262": q_years_over(1000), "Q263": q_avg_by_year(1990, 1999),
    "Q264": q_cast("Toy Story", 1995), "Q265": q_contains("Star Wars"),
    "Q266": q_titles(2005), "Q267": q_avg_count(2005), "Q268": q_top(2005), "Q269": q_directors(2005),
    "Q270": q_actors(2005), "Q271": q_votes(2005), "Q272": q_years_over(5000), "Q273": q_avg_by_year(2000, 2009),
    "Q274": q_cast("Toy Story 2", 1999), "Q275": q_contains("Toy Story"),
    "Q276": q_titles(2010), "Q277": q_avg_count(2010), "Q278": q_top(2010), "Q279": q_directors(2010),
    "Q280": q_actors(2010), "Q281": q_votes(2010), "Q282": q_years_over(10000), "Q283": q_avg_by_year(2010, 2015),
    "Q284": q_cast("Harry Potter and the Sorcerer's Stone", 2001), "Q285": q_contains("Harry Potter"),
    "Q286": q_titles(2011), "Q287": q_avg_count(2011), "Q288": q_top(2011), "Q289": q_directors(2011),
    "Q290": q_actors(2011), "Q291": q_votes(2011), "Q292": q_avg_by_year(2015, 2019),
    "Q293": q_titles(2013), "Q294": q_avg_count(2013), "Q295": q_top(2013), "Q296": q_directors(2013),
    "Q297": q_actors(2013), "Q298": q_votes(2013),
    "Q299": q_titles(2015), "Q300": q_avg_count(2015), "Q301": q_top(2015), "Q302": q_directors(2015),
    "Q303": q_actors(2015), "Q304": q_votes(2015),
    "Q305": q_titles(2017), "Q306": q_avg_count(2017), "Q307": q_top(2017), "Q308": q_directors(2017),
    "Q309": q_actors(2017), "Q310": q_votes(2017),
}


def main():
    meta = json.loads((HERE / "questions.json").read_text())
    index = []
    for q in meta["questions"]:
        qid = q["id"]
        spec = QUESTIONS[qid]
        df = run(spec["sql"])
        df.to_csv(RESULTS / f"{qid}.csv", index=False, encoding="utf-8")

        notes = [spec["assumptions"]] if spec["assumptions"] else []
        confidence = "high"
        if "alt" in spec:
            alt = run(spec["alt"])
            if norm_rows(alt) != norm_rows(df):
                notes.append(f"Alternative reading - {spec['alt_label']} - gives a different result "
                             f"({len(alt)} rows instead of {len(df)}).")
                confidence = "medium"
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
