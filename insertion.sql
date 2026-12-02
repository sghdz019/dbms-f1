-- Data loading procedure. Run from the project folder (so the data/ paths resolve):
--   psql f1insight -f schema.sql -f insertion.sql -f queries.sql
-- CSVs in data/ are produced by load_data.py + export_csv.py (FastF1 / Ergast data, 2018-2024).
-- Tables are loaded parents-first to satisfy foreign keys.

\copy Season           FROM 'data/season.csv'           WITH CSV HEADER
\copy Circuit          FROM 'data/circuit.csv'          WITH CSV HEADER
\copy Driver           FROM 'data/driver.csv'           WITH CSV HEADER
\copy Constructor      FROM 'data/constructor.csv'      WITH CSV HEADER
\copy Status           FROM 'data/status.csv'           WITH CSV HEADER
\copy Race             FROM 'data/race.csv'             WITH CSV HEADER
\copy RaceResult       FROM 'data/raceresult.csv'       WITH CSV HEADER
\copy QualifyingResult FROM 'data/qualifyingresult.csv' WITH CSV HEADER
\copy LapTime          FROM 'data/laptime.csv'          WITH CSV HEADER
\copy PitStop          FROM 'data/pitstop.csv'          WITH CSV HEADER

-- Sanity check: row count per table
SELECT 'Season' t, COUNT(*) FROM Season UNION ALL SELECT 'Circuit', COUNT(*) FROM Circuit
UNION ALL SELECT 'Driver', COUNT(*) FROM Driver UNION ALL SELECT 'Constructor', COUNT(*) FROM Constructor
UNION ALL SELECT 'Status', COUNT(*) FROM Status UNION ALL SELECT 'Race', COUNT(*) FROM Race
UNION ALL SELECT 'RaceResult', COUNT(*) FROM RaceResult UNION ALL SELECT 'QualifyingResult', COUNT(*) FROM QualifyingResult
UNION ALL SELECT 'LapTime', COUNT(*) FROM LapTime UNION ALL SELECT 'PitStop', COUNT(*) FROM PitStop;
