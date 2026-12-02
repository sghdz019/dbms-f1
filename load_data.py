"""ETL: FastF1 (Ergast/Jolpica results + session laps) -> PostgreSQL.
Usage: createdb f1insight && psql f1insight -f schema.sql -f queries.sql
       python load_data.py
NOTE: Ergast column names can vary slightly between FastF1 versions; adjust if a KeyError appears.
"""
import json
import os
import time
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import fastf1
from fastf1.ergast import Ergast

YEARS = range(2018, 2025)
PAUSE = 1.5               # seconds between API calls (Jolpica allows ~500 requests/hour)
IDS_FILE = "ids.json"     # delete this file whenever you re-create the schema from scratch
LOAD_LAPS = True          # set False for a quick run (laps need ~150 session downloads)
DSN = os.getenv("DATABASE_URL", "dbname=f1insight")

os.makedirs("cache", exist_ok=True)
fastf1.Cache.enable_cache("cache")

# Circuit lengths (km), added manually: public data, approximate -- verify before submitting.
LENGTHS = {
    "albert_park": 5.278, "shanghai": 5.451, "baku": 6.003, "bahrain": 5.412, "sakhir": 3.543,
    "catalunya": 4.657, "monaco": 3.337, "villeneuve": 4.361, "ricard": 5.842,
    "red_bull_ring": 4.318, "silverstone": 5.891, "hockenheimring": 4.574, "hungaroring": 4.381,
    "spa": 7.004, "monza": 5.793, "marina_bay": 4.940, "sochi": 5.848, "suzuka": 5.807,
    "americas": 5.513, "rodriguez": 4.304, "interlagos": 4.309, "yas_marina": 5.281,
    "mugello": 5.245, "nurburgring": 5.148, "portimao": 4.653, "imola": 4.909,
    "istanbul": 5.338, "zandvoort": 4.259, "jeddah": 6.174, "miami": 5.412,
    "vegas": 6.201, "losail": 5.419,
}


def py(v):
    """Convert pandas/numpy values to plain Python (NaN/NaT -> None, timedelta -> seconds)."""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    if isinstance(v, pd.Timedelta):
        return v.total_seconds()
    if isinstance(v, pd.Timestamp):
        return v.date()
    return v.item() if hasattr(v, "item") else v


def insert(cur, table, cols, rows):
    rows = [[py(x) for x in r] for r in rows]
    if rows:
        execute_values(cur, f"INSERT INTO {table} ({','.join(cols)}) VALUES %s "
                            "ON CONFLICT DO NOTHING", rows)


class Ids(dict):
    """Assigns sequential integer surrogate keys to string ids."""
    def __missing__(self, k):
        self[k] = len(self) + 1
        return self[k]


def call(fn, **kw):
    """Call an Ergast endpoint politely: pause after each call, back off on rate limits."""
    for attempt in range(10):
        try:
            out = fn(**kw)
            time.sleep(PAUSE)
            return out
        except Exception as e:
            if "Too Many Requests" in str(e) or "429" in str(e):
                wait = 60 * (attempt + 1)
                print(f"  rate limited - sleeping {wait}s")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Gave up after repeated rate limiting; rerun later (progress is saved).")


def main():
    conn = psycopg2.connect(DSN)
    cur = conn.cursor()
    erg = Ergast()
    saved = json.load(open(IDS_FILE)) if os.path.exists(IDS_FILE) else {}
    drivers, cons, circs, stats = (Ids(saved.get(k, {})) for k in ("drivers", "cons", "circs", "stats"))

    def save_ids():
        json.dump({"drivers": drivers, "cons": cons, "circs": circs, "stats": stats}, open(IDS_FILE, "w"))

    def people(row):
        insert(cur, "Driver", ["driver_id", "code", "first_name", "last_name", "nationality",
                               "date_of_birth"],
               [(drivers[row["driverId"]], row.get("driverCode"), row["givenName"],
                 row["familyName"], row.get("driverNationality"), row.get("dateOfBirth"))])
        insert(cur, "Constructor", ["constructor_id", "name", "nationality"],
               [(cons[row["constructorId"]], row["constructorName"],
                 row.get("constructorNationality"))])

    for y in YEARS:
        sched = call(erg.get_race_schedule, season=y, limit=100)
        insert(cur, "Season", ["year", "num_rounds"], [(y, len(sched))])
        for _, s in sched.iterrows():
            r, rid = int(s["round"]), y * 100 + int(s["round"])
            cur.execute("SELECT 1 FROM RaceResult WHERE race_id = %s LIMIT 1", (rid,))
            if cur.fetchone():
                print(f"{y} R{r} already loaded - skipping")
                continue
            print(f"{y} R{r} {s['raceName']}")
            cid = circs[s["circuitId"]]
            insert(cur, "Circuit", ["circuit_id", "circuit_name", "location", "country", "length_km"],
                   [(cid, s["circuitName"], s["locality"], s["country"], LENGTHS.get(s["circuitId"]))])
            insert(cur, "Race", ["race_id", "year", "circuit_id", "round", "race_name", "race_date"],
                   [(rid, y, cid, r, s["raceName"], s["raceDate"])])

            # ---- race results ----
            res = call(erg.get_race_results, season=y, round=r, limit=100).content[0]
            by_driver, by_code, rows = {}, {}, []
            for i, row in enumerate(res.to_dict("records"), start=1):
                people(row)
                insert(cur, "Status", ["status_id", "description"], [(stats[row["status"]], row["status"])])
                res_id = rid * 100 + i
                by_driver[row["driverId"]] = res_id
                by_code[row.get("driverCode")] = res_id
                finish = row["position"] if str(row["positionText"]).isdigit() else None
                rows.append((res_id, rid, drivers[row["driverId"]], cons[row["constructorId"]],
                             stats[row["status"]], row.get("number"), row["grid"], finish,
                             row["points"], row["laps"], row.get("fastestLapTime")))
            insert(cur, "RaceResult",
                   ["result_id", "race_id", "driver_id", "constructor_id", "status_id", "car_number",
                    "grid_position", "finish_position", "points", "laps_completed", "fastest_lap_time"], rows)

            # ---- qualifying ----
            try:
                qual = call(erg.get_qualifying_results, season=y, round=r, limit=100).content[0]
                rows = []
                for i, row in enumerate(qual.to_dict("records"), start=1):
                    people(row)
                    rows.append((rid * 100 + i, rid, drivers[row["driverId"]], cons[row["constructorId"]],
                                 row["position"], row.get("Q1"), row.get("Q2"), row.get("Q3")))
                insert(cur, "QualifyingResult", ["qual_id", "race_id", "driver_id", "constructor_id",
                                                 "position", "q1_time", "q2_time", "q3_time"], rows)
            except Exception as e:
                print("  qualifying skipped:", e)

            # ---- pit stops ----
            try:
                pits = call(erg.get_pit_stops, season=y, round=r, limit=200).content[0]
                insert(cur, "PitStop", ["result_id", "stop_number", "lap", "pit_duration"],
                       [(by_driver[p["driverId"]], p["stopNumber"], p["lap"], p["duration"])
                        for p in pits.to_dict("records") if p["driverId"] in by_driver])
            except Exception as e:
                print("  pit stops skipped:", e)

            # ---- lap times (FastF1 session data) ----
            if LOAD_LAPS:
                try:
                    ses = fastf1.get_session(y, r, "R")
                    ses.load(laps=True, telemetry=False, weather=False, messages=False)
                    insert(cur, "LapTime", ["result_id", "lap_number", "lap_time", "position",
                                            "tyre_compound", "tyre_life"],
                           [(by_code[l["Driver"]], int(l["LapNumber"]), l["LapTime"], l["Position"],
                             l["Compound"], l["TyreLife"])
                            for l in ses.laps.to_dict("records") if l["Driver"] in by_code])
                except Exception as e:
                    print("  laps skipped:", e)
            conn.commit()
            save_ids()
    conn.close()


if __name__ == "__main__":
    main()