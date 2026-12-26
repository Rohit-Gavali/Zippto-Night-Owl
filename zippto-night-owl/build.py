"""Run: python build.py  (cleans data, answers the 12 questions, exports dashboard files)"""
import duckdb, re, pathlib
db = duckdb.connect()
db.execute(pathlib.Path('sql/clean.sql').read_text())
md = ['# Answers to the 12 questions']
for block in re.split(r'^-- (?=Q\d)', pathlib.Path('sql/questions.sql').read_text(), flags=re.M)[1:]:
    title, sql = block.split('\n', 1)
    df = db.execute(sql).df()
    print(title); print(df.to_string(index=False))
    md += [f'\n## {title}\n```sql\n{sql.strip()}\n```\n```\n{df.to_string(index=False)}\n```']
pathlib.Path('outputs/answers.md').write_text('\n'.join(md))
for t in ['orders', 'store_nights']:
    db.execute(f"COPY {t} TO 'data/{t}.parquet' (FORMAT parquet, COMPRESSION zstd)")
