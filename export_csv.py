"""Dump every table to data/<table>.csv so insertion.sql can reload them without the API.
Run once after load_data.py:  python export_csv.py"""
import os
import psycopg2

TABLES = ["Season", "Circuit", "Driver", "Constructor", "Status", "Race",
          "RaceResult", "QualifyingResult", "LapTime", "PitStop"]

os.makedirs("data", exist_ok=True)
conn = psycopg2.connect(os.getenv("DATABASE_URL", "dbname=f1insight"))
cur = conn.cursor()
for t in TABLES:
    with open(f"data/{t.lower()}.csv", "w", newline="") as f:
        cur.copy_expert(f"COPY {t} TO STDOUT WITH CSV HEADER", f)
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    print(f"{t}: {cur.fetchone()[0]} rows")
conn.close()
