"""Reference answers for the `songs` dataset (songs.db: songs + artists).

Run from BASE:  .venv/bin/python answers/songs/solve.py
Every result is recomputed from the database (opened read-only) and written to
answers/songs/results/<QID>.csv plus answers/songs/index.json.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
DB = BASE / "datasets" / "songs.db"
OUT = HERE / "results"

TIE_NOTE = ("Rows with equal sort values are ordered by {tb} as a tie-breaker; any order among tied rows is "
            "equally correct.")
JOIN_HINT = "JOIN songs to artists ON songs.artist_id = artists.id"

specs = []


def add(qid, sql, how_to, order_matters=False, assumptions="", confidence="high"):
    specs.append(dict(id=qid, sql=sql.strip(), how_to=how_to, order_matters=order_matters,
                      assumptions=assumptions, confidence=confidence))


# ---------------------------------------------------------------- threshold families
def list_above(qid, col, t):
    add(qid, f"""
SELECT name, {col}
FROM songs
WHERE {col} > {t}
ORDER BY {col} DESC, name;
""", f"Select name and {col} from songs, filter with WHERE {col} > {t}, and ORDER BY {col} DESC so the "
     "highest values come first.", order_matters=True, assumptions=TIE_NOTE.format(tb="name"))


def count_above(qid, col, t):
    add(qid, f"""
SELECT COUNT(*) AS song_count, AVG(duration_ms) AS avg_duration_ms
FROM songs
WHERE {col} > {t};
""", f"Filter songs with WHERE {col} > {t}, then use COUNT(*) and AVG(duration_ms) for one summary row (no "
     "GROUP BY).")


def artist_count_above(qid, col, t, min2=True):
    having = "\nHAVING COUNT(*) >= 2" if min2 else ""
    how = (f"First keep qualifying songs with WHERE {col} > {t}, then GROUP BY artist_id and COUNT(*). "
           + ("'At least two' is a condition on the group count, so it goes in HAVING COUNT(*) >= 2."
              if min2 else "Artists with no qualifying song drop out automatically because WHERE runs before "
                           "GROUP BY."))
    assumptions, conf = "", "high"
    if not min2:
        assumptions = ("'Qualifying artist' read as any artist with at least one song above the threshold. The "
                       "sibling questions add 'at least two qualifying songs'; with that extra HAVING the result "
                       "would be empty (no artist has two songs above 0.8 energy), which supports this reading.")
        conf = "medium"
    add(qid, f"""
SELECT artist_id, COUNT(*) AS song_count
FROM songs
WHERE {col} > {t}
GROUP BY artist_id{having};
""", how, assumptions=assumptions, confidence=conf)


def list_with_artist(qid, col, t):
    add(qid, f"""
SELECT s.name AS song_name, a.name AS artist_name, s.{col}
FROM songs AS s
JOIN artists AS a ON a.id = s.artist_id
WHERE s.{col} > {t};
""", f"Artist names are in a separate table, so {JOIN_HINT}, then filter WHERE {col} > {t}. Use table aliases "
     "because both tables have a column called name.")


def artist_avg_above(qid, col, t, min2=True):
    having = "\nHAVING COUNT(*) >= 2" if min2 else ""
    how = (f"{JOIN_HINT}, keep songs WHERE {col} > {t}, GROUP BY the artist and take AVG({col}). "
           + ("Then HAVING COUNT(*) >= 2 keeps only artists with at least two qualifying songs."
              if min2 else "The average is over each artist's qualifying songs only, because WHERE filters "
                           "before grouping."))
    add(qid, f"""
SELECT a.name AS artist_name, AVG(s.{col}) AS avg_{col}
FROM songs AS s
JOIN artists AS a ON a.id = s.artist_id
WHERE s.{col} > {t}
GROUP BY a.id, a.name{having};
""", how)


def min_max_avg(qid, col):
    add(qid, f"""
SELECT MIN({col}) AS min_{col}, MAX({col}) AS max_{col}, AVG({col}) AS avg_{col}
FROM songs;
""", f"Use the aggregate functions MIN({col}), MAX({col}) and AVG({col}) on the songs table; with no WHERE or "
     "GROUP BY they cover all songs in one row.")


def per_artist_id(qid, col):
    add(qid, f"""
SELECT artist_id, COUNT(*) AS song_count, AVG({col}) AS avg_{col}
FROM songs
GROUP BY artist_id;
""", f"GROUP BY artist_id on the songs table and compute COUNT(*) and AVG({col}) per group. No join is needed "
     "because artist_id is already on songs.")


def artist_avg_sorted(qid, col):
    add(qid, f"""
SELECT a.name AS artist_name, AVG(s.{col}) AS avg_{col}
FROM songs AS s
JOIN artists AS a ON a.id = s.artist_id
GROUP BY a.id, a.name
ORDER BY avg_{col} DESC, a.name;
""", f"{JOIN_HINT}, GROUP BY the artist with AVG({col}), then ORDER BY that average DESC.",
        order_matters=True, assumptions=TIE_NOTE.format(tb="artist name"))


def artist_avg_more_than_two(qid, col):
    add(qid, f"""
SELECT a.name AS artist_name, AVG(s.{col}) AS avg_{col}
FROM songs AS s
JOIN artists AS a ON a.id = s.artist_id
GROUP BY a.id, a.name
HAVING COUNT(*) > 2;
""", f"{JOIN_HINT}, GROUP BY the artist with AVG({col}), and filter groups with HAVING COUNT(*) > 2 ('more "
     "than two' means three or more).")


def text_count(qid, word, assumptions="", confidence="high"):
    add(qid, f"""
SELECT COUNT(*) AS song_count, AVG(energy) AS avg_energy
FROM songs
WHERE name LIKE '%{word}%';
""", f"Use WHERE name LIKE '%{word}%' (the % wildcards match any text before and after), then COUNT(*) and "
     "AVG(energy). In SQLite, LIKE ignores upper/lower case.",
        assumptions=assumptions, confidence=confidence)


def text_list(qid, word, assumptions="", confidence="high"):
    add(qid, f"""
SELECT s.name AS song_name, a.name AS artist_name
FROM songs AS s
JOIN artists AS a ON a.id = s.artist_id
WHERE s.name LIKE '%{word}%';
""", f"{JOIN_HINT} to get the artist name, and filter with WHERE songs.name LIKE '%{word}%' (case-insensitive "
     "substring match in SQLite).", assumptions=assumptions, confidence=confidence)


LOVE = ("Substring match with LIKE '%love%' (case-insensitive), so 'Lovers' and 'lovely' count as well as "
        "'Love'. Whole-word matching would keep only 2 songs; a case-sensitive match (INSTR/GLOB) only 1.")
NIGHT = ("Substring match with LIKE '%night%' (case-insensitive): the only hit is 'Everybody Dies In Their "
         "Nightmares'. Whole-word or case-sensitive matching would return no songs.")
YOU = ("Substring match with LIKE '%you%' (case-insensitive), so 'Youngblood' and 'Young Dumb & Broke' are "
       "included. Whole-word matching gives 5 songs; a case-sensitive match gives 0 (every hit starts with "
       "capital Y).")
FEAT = "Case-insensitive LIKE '%feat.%'; the dot is literal. 'Finesse (Remix) [feat. Cardi B]' also matches."

# ---------------------------------------------------------------- the question bank, in order
list_above("Q201", "energy", 0.4)
count_above("Q202", "energy", 0.4)
artist_count_above("Q203", "energy", 0.4)
list_with_artist("Q204", "energy", 0.4)
artist_avg_above("Q205", "energy", 0.4)
min_max_avg("Q206", "energy")
per_artist_id("Q207", "energy")
artist_avg_sorted("Q208", "energy")
artist_avg_more_than_two("Q209", "energy")
text_count("Q210", "feat.", FEAT)
text_list("Q211", "feat.", FEAT)
list_above("Q212", "energy", 0.6)
count_above("Q213", "energy", 0.6)
artist_count_above("Q214", "energy", 0.6)
list_with_artist("Q215", "energy", 0.6)
artist_avg_above("Q216", "energy", 0.6)
min_max_avg("Q217", "danceability")
per_artist_id("Q218", "danceability")
artist_avg_sorted("Q219", "danceability")
artist_avg_more_than_two("Q220", "danceability")
text_count("Q221", "love", LOVE, "medium")
text_list("Q222", "love", LOVE, "medium")
list_above("Q223", "energy", 0.8)
count_above("Q224", "energy", 0.8)
artist_count_above("Q225", "energy", 0.8, min2=False)
list_with_artist("Q226", "energy", 0.8)
artist_avg_above("Q227", "energy", 0.8, min2=False)
min_max_avg("Q228", "tempo")
per_artist_id("Q229", "tempo")
artist_avg_sorted("Q230", "tempo")
artist_avg_more_than_two("Q231", "tempo")
text_count("Q232", "night", NIGHT, "medium")
text_list("Q233", "night", NIGHT, "medium")
list_above("Q234", "danceability", 0.4)
count_above("Q235", "danceability", 0.4)
artist_count_above("Q236", "danceability", 0.4)
list_with_artist("Q237", "danceability", 0.4)
artist_avg_above("Q238", "danceability", 0.4)
min_max_avg("Q239", "duration_ms")
per_artist_id("Q240", "duration_ms")
artist_avg_sorted("Q241", "duration_ms")
artist_avg_more_than_two("Q242", "duration_ms")
text_count("Q243", "you", YOU, "medium")
text_list("Q244", "you", YOU, "medium")
list_above("Q245", "danceability", 0.6)
count_above("Q246", "danceability", 0.6)
artist_count_above("Q247", "danceability", 0.6)
list_with_artist("Q248", "danceability", 0.6)
artist_avg_above("Q249", "danceability", 0.6)
list_above("Q250", "danceability", 0.8)
count_above("Q251", "danceability", 0.8)
artist_count_above("Q252", "danceability", 0.8)
list_with_artist("Q253", "danceability", 0.8)
artist_avg_above("Q254", "danceability", 0.8)
list_above("Q255", "tempo", 90)


# ---------------------------------------------------------------- run
def main():
    questions = json.loads((HERE / "questions.json").read_text())["questions"]
    qids = [q["id"] for q in questions]
    by_id = {s["id"]: s for s in specs}
    assert len(by_id) == len(specs), "duplicate spec id"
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
    print(f"songs: {len(index)} entries written for {len(qids)} questions")


if __name__ == "__main__":
    main()
