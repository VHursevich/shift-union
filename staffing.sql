-- First coalesce repeated shifts for one worker at one desk. A single
-- person contributes at most one unit of coverage at a time.
WITH ends AS (
    SELECT *, rowid AS id,
           max(end_min) OVER (
               PARTITION BY desk, worker
               ORDER BY start_min, end_min, rowid
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS furthest
    FROM duty
), groups AS (
    SELECT *, sum(CASE WHEN start_min <= furthest THEN 0 ELSE 1 END)
           OVER (PARTITION BY desk, worker ORDER BY start_min, end_min, id
                 ROWS UNBOUNDED PRECEDING) AS band
    FROM ends
), spans AS (
    SELECT desk, worker, min(start_min) AS a, max(end_min) AS b
    FROM groups GROUP BY desk, worker, band
), events(desk, minute, supply, demand) AS (
    SELECT desk, a, 1, 0 FROM spans
    UNION ALL SELECT desk, b, -1, 0 FROM spans
    UNION ALL SELECT desk, start_min, 0, count FROM target
    UNION ALL SELECT desk, end_min, 0, -count FROM target
), changes AS (
    -- Combine arrivals and departures at the same instant, then discard
    -- handovers that leave both the required and present counts unchanged.
    SELECT desk, minute, sum(supply) AS ds, sum(demand) AS dd
    FROM events GROUP BY desk, minute
    HAVING sum(supply) <> 0 OR sum(demand) <> 0
), timeline AS (
    SELECT desk, minute AS start_min, lead(minute) OVER w AS end_min,
           sum(ds) OVER w AS present, sum(dd) OVER w AS required
    FROM changes WINDOW w AS (PARTITION BY desk ORDER BY minute)
)
SELECT desk, start_min, end_min, present, required,
       max(required - present, 0) * (end_min - start_min) AS short_minutes,
       max(present - required, 0) * (end_min - start_min) AS extra_minutes
FROM timeline
WHERE required > 0 AND end_min IS NOT NULL
ORDER BY desk, start_min;
