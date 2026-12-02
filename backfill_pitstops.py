"""Fill the PitStop table from FastF1 session laps (no Jolpica needed for the stops themselves).
A stop is a lap with PitInTime; its duration is the pit-lane time:
    next lap's PitOutTime - this lap's PitInTime.
- Resumable: only processes races that have no pit stops yet. Safe to re-run any time.
- Red-flag waits (> MAX_SECONDS in the pit lane) keep the stop but store pit_duration = NULL,
  because the column is NUMERIC(6,3) and those waits are not real stops.
- A failure on one race is printed and skipped; it never stops the whole run.
Usage:  python backfill_pitstops.py 2>&1 | grep -E "^[0-9]{4} R[0-9]+:|Traceback"
"""
import os
import time

import fastf1
import psycopg2
from psycopg2.extras import execute_values

MAX_SECONDS = 300      # longer than this = red flag / garage wait, not a pit stop time
PAUSE = 2              # seconds between races (FastF1 also calls Jolpica, which rate-limits)

os.makedirs("cache", exist_ok=True)
fastf1.Cache.enable_cache("cache")
conn = psycopg2.connect(os.getenv("DATABASE_URL", "dbname=f1insight"))
cur = conn.cursor()

cur.execute("""
    SELECT r.race_id, r.year, r.round
    FROM Race r
    WHERE NOT EXISTS (SELECT 1 FROM RaceResult rr JOIN PitStop ps ON ps.result_id = rr.result_id
                      WHERE rr.race_id = r.race_id)
    ORDER BY r.race_id""")
todo = cur.fetchall()
print(f"{len(todo)} races still need pit stops")


def load_session(year, rnd):
    for attempt in range(4):
        try:
            ses = fastf1.get_session(year, rnd, "R")
            ses.load(laps=True, telemetry=False, weather=False, messages=False)
            return ses.laps                      # raises if FastF1 had no timing data
        except Exception as e:
            if "429" in str(e) or "Too Many" in str(e):
                time.sleep(30 * (attempt + 1))
                continue
            raise
    raise RuntimeError("rate limited repeatedly")


for race_id, year, rnd in todo:
    try:
        cur.execute("SELECT rr.result_id, d.code FROM RaceResult rr JOIN Driver d ON d.driver_id = rr.driver_id "
                    "WHERE rr.race_id = %s", (race_id,))
        by_code = {code: rid for rid, code in cur.fetchall()}
        all_laps = load_session(year, rnd)

        rows = []
        for code, laps in all_laps.groupby("Driver"):
            if code not in by_code:
                continue
            laps = laps.sort_values("LapNumber").reset_index(drop=True)
            stop = 0
            for i in range(len(laps) - 1):
                pit_in, pit_out = laps.loc[i, "PitInTime"], laps.loc[i + 1, "PitOutTime"]
                if pit_in != pit_in or pit_out != pit_out:        # NaT check
                    continue
                stop += 1
                secs = (pit_out - pit_in).total_seconds()
                dur = round(secs, 3) if 0 < secs <= MAX_SECONDS else None
                rows.append((by_code[code], stop, int(laps.loc[i, "LapNumber"]), dur))

        if rows:
            execute_values(cur, "INSERT INTO PitStop (result_id, stop_number, lap, pit_duration) VALUES %s "
                                "ON CONFLICT DO NOTHING", rows)
        conn.commit()
        print(f"{year} R{rnd}: {len(rows)} pit stops")
    except Exception as e:
        conn.rollback()
        print(f"{year} R{rnd}: skipped ({str(e)[:120]})")
    time.sleep(PAUSE)

conn.close()
print("done")
