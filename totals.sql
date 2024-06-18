SELECT desk,
       sum(end_min - start_min) AS open_minutes,
       sum(required * (end_min - start_min)) AS requested_minutes,
       sum(present * (end_min - start_min)) AS staffed_minutes,
       sum(CASE WHEN short_minutes > 0 THEN end_min - start_min ELSE 0 END) AS under_minutes,
       sum(short_minutes) AS short_minutes,
       sum(extra_minutes) AS extra_minutes,
       max(max(required - present, 0)) AS peak_shortage
FROM staffing
GROUP BY desk
ORDER BY desk;
