"""Builds the site's data files from:
  - Razvan's question bank (questions, exams, regression cases and model answers), extracted from his site;
  - our reference answers, computed by code in runs/answers/<dataset>/solve.py.

Run from the exam-practice folder:  python3 tools/build_data.py
"""
import csv, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # exam-practice/
RUNS = HERE.parent / 'runs'                             # ../runs (working files, not published)
OUT = HERE / 'data'
RAZVAN = 'https://exam-studio.raz-b4c.workers.dev'

# Compress: one plain-English "chunk" per skill tag, so a student sees the 30 skills behind 400 questions.
SKILLS = {
    'filter':            ('Filter', 'Keep only the rows that meet a condition.', 'Filter button / FILTER()', 'WHERE'),
    'pattern_filter':    ('Pattern filter', 'Keep rows whose text contains, starts or ends with something.', 'Text filter “contains” / wildcards *', "WHERE col LIKE '%x%'"),
    'text_filter':       ('Text filter', 'Keep rows where a text column equals a value.', 'Filter on a text value', "WHERE col = 'x'"),
    'numeric_condition': ('Numeric condition', 'Keep rows above, below or between numbers.', 'Number filter / >, <', 'WHERE col > n'),
    'date_filter':       ('Date filter', 'Keep rows in a date range.', 'Date filter', "WHERE date BETWEEN …"),
    'sort':              ('Sort', 'Put rows in the order the question asks for.', 'Sort A→Z / largest→smallest', 'ORDER BY … DESC'),
    'ranking':           ('Ranking / top N', 'Find the largest or smallest few.', 'Sort + take the top rows', 'ORDER BY … LIMIT n'),
    'distinct':          ('Distinct values', 'List each value once.', 'Remove Duplicates / UNIQUE()', 'SELECT DISTINCT'),
    'count':             ('Count', 'How many rows (or rows per group).', 'COUNT / COUNTA / PivotTable “Count of”', 'COUNT(*)'),
    'conditional_count': ('Conditional count', 'Count only the rows that meet a condition.', 'COUNTIF / COUNTIFS', 'COUNT(*) … WHERE'),
    'aggregate':         ('Aggregate', 'Sum, average, min or max of a column.', 'SUM / AVERAGE / MIN / MAX', 'SUM(), AVG(), MIN(), MAX()'),
    'summary':           ('Summary by group', 'One total or average per category.', 'PivotTable: category in Rows, measure in Values', 'GROUP BY'),
    'group_by':          ('Group by', 'Collapse rows into one row per category.', 'PivotTable Rows', 'GROUP BY'),
    'having':            ('Filter groups', 'Keep only groups whose total/count meets a condition.', 'Filter the PivotTable values', 'HAVING'),
    'two_dimensions':    ('Two dimensions', 'Summarise by two categories at once.', 'PivotTable with two fields in Rows (or Rows + Columns)', 'GROUP BY a, b'),
    'two_measures':      ('Two measures', 'Show two numbers per group.', 'Two fields in PivotTable Values', 'SELECT SUM(x), AVG(y) … GROUP BY'),
    'join':              ('Join', 'Combine two tables on a shared key.', 'XLOOKUP / VLOOKUP', 'JOIN … ON a.id = b.id'),
    'relationship_chain':('Chain of joins', 'Follow keys through several tables.', 'Several lookups in a row', 'JOIN … JOIN … JOIN'),
    'merge':             ('Merge / lookup', 'Bring a column in from a reference table.', 'XLOOKUP / VLOOKUP', 'JOIN'),
    'composite_matching':('Match on two keys', 'Look up using a combination of two columns.', 'XLOOKUP on a combined key (A&B)', 'JOIN … ON a.x = b.x AND a.y = b.y'),
    'enriched_field':    ('Use a looked-up column', 'Summarise by a column you added with a lookup.', 'Lookup first, then PivotTable', 'JOIN then GROUP BY'),
    'calculation':       ('Calculated column', 'Make a new column from others.', 'Formula in a new column', 'SELECT a * b AS c'),
    'rate':              ('Rate / share', 'One number divided by another, e.g. a percentage.', 'Formula =a/b', 'SUM(a) * 1.0 / SUM(b)'),
    'numeric_conversion':('Text to number', 'Turn numbers stored as text into real numbers.', 'VALUE() / Text to Columns', 'CAST(x AS REAL)'),
    'text_extraction':   ('Extract text', 'Pull part of a code out of a longer text.', 'LEFT / MID / RIGHT / TEXTAFTER', 'SUBSTR / INSTR'),
    'classification':    ('Classify', 'Put rows into categories with a rule.', 'IF / IFS', 'CASE WHEN … THEN … END'),
    'date_arithmetic':   ('Date arithmetic', 'Days between dates, or dates shifted.', 'End − Start, DATEDIF', 'julianday(end) − julianday(start)'),
    'date_grouping':     ('Group by date part', 'Totals per year or month.', 'YEAR() / MONTH() or group a PivotTable by date', "strftime('%Y', date)"),
    'refund':            ('Refunds', 'Handle negative amounts (refunds) separately from purchases.', 'Filter Amount < 0', 'WHERE Amount < 0'),
    'import':            ('Import data', 'Get a text file into Excel with the right types.', 'Data → From Text/CSV, set delimiter and locale', '—'),
}

def read_csv(p):
    with open(p, newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]

def main():
    bank = json.load(open(RUNS / 'razvan_bank.json', encoding='utf-8'))
    reg_answers = json.load(open(RUNS / 'razvan_reg_answers.json', encoding='utf-8'))
    m = bank['manip']

    files = {}
    for fid, f in m['files'].items():
        files[fid] = {k: f.get(k) for k in ('subject', 'course', 'name', 'sheet', 'context', 'datasetNotice')}
        files[fid]['download'] = RAZVAN + f['download']   # students download the exact files the exam uses
    # Small enough to run SQL in the browser
    for fid in ('chinook', 'songs', 'movies', 'pcards'):
        src = RUNS / 'datasets' / m['files'][fid]['name']
        if src.exists():
            shutil.copy(src, OUT / 'db' / src.name)
            files[fid]['db'] = 'data/db/' + src.name

    answers = {}
    for fid in m['files']:
        idx = RUNS / 'answers' / fid / 'index.json'
        if not idx.exists():
            print('no answers yet for', fid); continue
        for a in json.load(open(idx, encoding='utf-8')):
            answers[a['id']] = a

    (OUT / 'results').mkdir(exist_ok=True)
    for old in (OUT / 'results').glob('*.json'): old.unlink()
    questions, n_check = [], 0
    for q in m['questions']:
        a = answers.get(q['id'])
        q2 = dict(q)
        if a:
            q2.update({k: a.get(k) for k in ('kind', 'order_matters', 'how_to', 'solution', 'assumptions', 'confidence')})
            res = RUNS / 'answers' / q['fileId'] / 'results' / f"{q['id']}.csv"
            if a.get('kind') == 'table' and res.exists():
                cols, rows = read_csv(res)
                json.dump({'columns': cols, 'rows': rows, 'order_matters': bool(a.get('order_matters'))},
                          open(OUT / 'results' / f"{q['id']}.json", 'w', encoding='utf-8'), ensure_ascii=False)
                q2['checkable'] = True; q2['row_count'] = len(rows); n_check += 1
            else:
                q2['checkable'] = False
        else:
            q2['kind'] = None; q2['checkable'] = False
        questions.append(q2)

    # "Why": step-by-step reasoning + the likely mistake, written per question from the code solution
    why = {}
    for p in (RUNS / 'why').glob('*.json'):
        if p.name.endswith('.ids.json'): continue
        why.update(json.load(open(p, encoding='utf-8')))
    for q in questions:
        if q['id'] in why:
            q['steps'] = why[q['id']].get('steps', [])
            q['pitfall'] = why[q['id']].get('pitfall', '')

    # "Reproduce it": a twin = another checkable question that tests the same skills.
    # Prefer the same data file and the same prerequisites, then the nearest id.
    def twin_for(q):
        key = sorted(q['topics'])
        pools = [
            [x for x in questions if x['fileId'] == q['fileId'] and sorted(x['topics']) == key and x['prerequisiteIds'] == q['prerequisiteIds']],
            [x for x in questions if x['fileId'] == q['fileId'] and sorted(x['topics']) == key],
            [x for x in questions if x['subject'] == q['subject'] and sorted(x['topics']) == key],
            [x for x in questions if x['fileId'] == q['fileId'] and x['topics'][:1] == q['topics'][:1]],
        ]
        num = lambda x: int(x['id'][1:])
        for pool in pools:
            pool = [x for x in pool if x['id'] != q['id'] and x.get('checkable') and x['prompt'] != q['prompt']]
            if pool:
                return min(pool, key=lambda x: (num(x) < num(q), abs(num(x) - num(q))))['id']
        return None
    for q in questions:
        q['twin'] = twin_for(q)

    skills = {k: dict(zip(('label', 'chunk', 'excel', 'sql'), v)) for k, v in SKILLS.items()}
    json.dump({'files': files, 'questions': questions, 'exams': m['exams'], 'skills': skills},
              open(OUT / 'bank.json', 'w', encoding='utf-8'), ensure_ascii=False)

    reg = bank['reg']
    for ex in reg['examples']:
        for q in ex['questions']:
            q['answer'] = reg_answers[q['id']]['paragraphs']
    json.dump(reg, open(OUT / 'regression.json', 'w', encoding='utf-8'), ensure_ascii=False)

    print('twins found:', sum(1 for q in questions if q['twin']), '/', len(questions),
          '| why written:', sum(1 for q in questions if q.get('steps')))
    missing = [t for q in m['questions'] for t in q['topics'] if t not in SKILLS]
    print(f"{len(questions)} questions, {n_check} checkable by code; {len(reg['examples'])} regression cases;"
          f" skills without a chunk: {sorted(set(missing)) or 'none'}")

if __name__ == '__main__':
    sys.exit(main())
