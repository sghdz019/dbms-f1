-- Indexes (run after schema.sql)
CREATE INDEX IF NOT EXISTS idx_race_year       ON Race(year);
CREATE INDEX IF NOT EXISTS idx_result_driver   ON RaceResult(driver_id);
CREATE INDEX IF NOT EXISTS idx_result_constr   ON RaceResult(constructor_id);
CREATE INDEX IF NOT EXISTS idx_qual_driver     ON QualifyingResult(driver_id);
CREATE INDEX IF NOT EXISTS idx_pit_result      ON PitStop(result_id);

-- Example questions from the proposal (the app reads everything below via the "-- name:" markers)

-- name: Who gained the most positions from grid to finish in 2023?
SELECT d.first_name || ' ' || d.last_name AS driver,
       SUM(rr.grid_position - rr.finish_position) AS net_positions_gained,
       COUNT(*) AS races
FROM RaceResult rr
JOIN Race r   ON r.race_id = rr.race_id
JOIN Driver d ON d.driver_id = rr.driver_id
WHERE r.year = 2023 AND rr.grid_position > 0 AND rr.finish_position IS NOT NULL
GROUP BY d.driver_id, d.first_name, d.last_name
ORDER BY net_positions_gained DESC
LIMIT 10;

-- name: Does pole position correlate with winning at each circuit?
SELECT ci.circuit_name,
       COUNT(*) AS races,
       COUNT(*) FILTER (WHERE rr.finish_position = 1) AS pole_sitter_won,
       ROUND(100.0 * COUNT(*) FILTER (WHERE rr.finish_position = 1) / COUNT(*), 1) AS win_pct
FROM QualifyingResult q
JOIN Race r      ON r.race_id = q.race_id
JOIN Circuit ci  ON ci.circuit_id = r.circuit_id
JOIN RaceResult rr ON rr.race_id = q.race_id AND rr.driver_id = q.driver_id
WHERE q.position = 1
GROUP BY ci.circuit_id, ci.circuit_name
HAVING COUNT(*) >= 3
ORDER BY win_pct DESC, races DESC;

-- name: Which constructor had the fastest average pit stop in 2023?
SELECT c.name AS constructor,
       COUNT(*) AS stops,
       ROUND(AVG(ps.pit_duration), 3) AS avg_pit_seconds
FROM PitStop ps
JOIN RaceResult rr  ON rr.result_id = ps.result_id
JOIN Race r         ON r.race_id = rr.race_id
JOIN Constructor c  ON c.constructor_id = rr.constructor_id
WHERE r.year = 2023 AND ps.pit_duration < 60   -- exclude red-flag / repair stops
GROUP BY c.constructor_id, c.name
ORDER BY avg_pit_seconds;
