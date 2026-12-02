# F1 Insight: A Formula 1 Race Analytics Database

Sofia Hernandez (pqb578) · Database Systems, Final Project Part 2

F1 Insight is a PostgreSQL database of Formula 1 results for the 2018–2024 seasons (149 races: results, qualifying, lap times, pit stops) with a Streamlit web app on top. Users explore the data through menus, sliders and buttons; no SQL is typed.

## Quick start (about 5 minutes)

Requirements: PostgreSQL (with `psql` and `createdb`) and Python 3.10+ (developed on 3.14).

Run everything from the project folder (the one containing `app.py`).

```bash
# 1. Create the database and load the schema + data
createdb f1insight
psql f1insight -f schema.sql -f insertion.sql

# 2. Install the app's Python packages (a virtual environment is recommended)
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

Then open **http://localhost:8501**.

`insertion.sql` ends with a row-count query for every table, so you can confirm the load worked.

**Different database user, host or name?** Set `DATABASE_URL` before step 3 (the default is `dbname=f1insight` on the local machine):

```bash
export DATABASE_URL="postgresql://USER:PASSWORD@localhost:5432/f1insight"     # Windows: set DATABASE_URL=...
```

`insertion.sql` uses `\copy` with paths relative to the current directory, so run `psql` from the project folder (the one that contains `data/`).

## What is in this folder

| Path | Purpose |
|---|---|
| `schema.sql` | `DROP`/`CREATE TABLE` for all 10 tables, with keys, foreign keys and `CHECK` constraints |
| `insertion.sql` | Loads every table from `data/*.csv` with `\copy` (parents first), then prints row counts |
| `data/*.csv` | The full database contents, one CSV per table (real FastF1 data) |
| `queries.sql` | Extra indexes and the example questions from the proposal |
| `app.py` | The Streamlit web application |
| `requirements.txt` | Python packages for running the app |
| `assets/drivers`, `assets/teams` | Driver photos and team logos used on the Drivers pages (the app falls back to initials if one is missing) |
| `.streamlit/config.toml` | Dark theme for the app |
| `load_data.py` | ETL: pulls results, qualifying and laps from FastF1 into PostgreSQL |
| `backfill_pitstops.py` | Derives pit stops from FastF1 lap data and fills `PitStop` |
| `export_csv.py` | Dumps all tables to `data/*.csv` (how the CSVs were produced) |
| `fetch_images.py` | Optional: downloads driver photos and team logos into `assets/` |

You do **not** need the ETL scripts or internet access to run the project: steps 1–3 above rebuild the whole database from the CSVs.

## The app

Use the sidebar to switch pages and pick a season.

- **Home:** season overview with the champion, constructor leader, most wins and poles, and standings tables.
- **Drivers:** a card for every driver in the season (photo, team logo, number) with a search box; **View profile** opens that driver's stats: wins, podiums, poles, points, points vs. the previous season, and finish-position distribution.
- **Race Explorer:** choose a season and Grand Prix to see the finishing order, starting grid, fastest laps and positions gained.
- **Driver Comparison:** choose two drivers and a season range to compare wins, podiums, average finish and qualifying, pace and consistency, and cumulative points.
- **Constructor Analysis:** constructor standings, change from the previous season, and points by round.
- **Lap & Pit Analysis:** average pit stop per constructor or driver, lap times for chosen drivers in a race (with tyre compound), and lap-time consistency.

On first start the app creates a few extra indexes and a small materialized view (`race_best_lap`) to keep the lap-time pages fast. The database user therefore needs permission to create indexes and views on these tables (the user who ran `schema.sql` does).

## Rebuilding the data from the source (optional)

Only needed if you want to regenerate the CSVs. This needs internet access and takes a long time, because the Jolpica/Ergast API behind FastF1 is rate limited to roughly 500 requests an hour.

```bash
pip install fastf1 requests
psql f1insight -f schema.sql
python load_data.py             # results, qualifying, lap times (resumable; progress is kept in ids.json)
python backfill_pitstops.py     # pit stops (resumable)
python export_csv.py            # writes data/*.csv and prints row counts
python fetch_images.py          # optional: photos and logos
```

Do not delete `ids.json` or re-run `schema.sql` in the middle of a load, or key assignments will no longer match.

## Design notes

- **Weak entities:** `LapTime` and `PitStop` have composite keys `(result_id, lap_number)` and `(result_id, stop_number)` with `ON DELETE CASCADE`, matching the identifying relationships to `RaceResult`.
- **Many-to-one relationships** are foreign keys on the "many" side; total participation is `NOT NULL`.
- **Business rules:** `UNIQUE(race_id, driver_id)` for results and qualifying, `UNIQUE(year, round)`, `UNIQUE(race_id, position)` for qualifying, cascading deletes from `Race`, and no delete action on Driver, Constructor and Circuit references.
- **Keys:** `race_id = year*100 + round`; `result_id` and `qual_id = race_id*100 + row number`; other IDs are sequential.

## Data notes

- Source: the FastF1 Python library (results and qualifying via its Ergast interface, lap times and tyre data from race sessions).
- `finish_position` is NULL for drivers who were not classified; `Status` gives the reason.
- Pit stops are derived from lap timestamps (next lap's `PitOutTime` minus this lap's `PitInTime`), so durations are pit-lane time (about 20–25 s), not stationary time. Stops longer than 300 s (red-flag waits) have a NULL duration, and the app excludes durations of 60 s or more from averages.
- FastF1 had no timing data for the 2018 Italian Grand Prix, so that race has results but no lap times or pit stops.
- Circuit lengths (`length_km`) were entered manually from public circuit data and are approximate.
- Driver photos and team logos are image files for display only; they are not part of the database.

## Troubleshooting

- **`psql: ... could not open file "data/season.csv"`:** run the command from the project folder, and check that `data/` contains the CSVs.
- **`database "f1insight" already exists`:** use that database, or `dropdb f1insight` and start again.
- **App shows a connection error:** check that PostgreSQL is running and set `DATABASE_URL`.
- **A chart is blank:** make sure `altair` is version 6 or newer (`pip install -U altair`) and restart Streamlit.