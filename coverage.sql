WITH envelope AS (
  SELECT *, max(end_min) OVER (
    PARTITION BY desk ORDER BY start_min, end_min, rowid
    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
  ) AS previous_end, rowid AS id FROM shifts
), islands AS (
  SELECT *, sum(CASE WHEN start_min <= previous_end THEN 0 ELSE 1 END)
   OVER (PARTITION BY desk ORDER BY start_min, end_min, id ROWS UNBOUNDED PRECEDING) AS band
  FROM envelope
)
SELECT desk, min(start_min), max(end_min), max(end_min)-min(start_min)
FROM islands GROUP BY desk, band ORDER BY desk, band;
