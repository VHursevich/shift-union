-- A worker may have overlapping entries at one desk. They cannot cover
-- two different desks at once. Touching assignments are allowed.
SELECT a.worker AS person, a.desk AS desk, b.desk AS other
FROM duty AS a
JOIN duty AS b ON a.worker = b.worker AND a.desk < b.desk
   AND a.start_min < b.end_min AND b.start_min < a.end_min
UNION ALL
SELECT NULL, a.desk, NULL
FROM target AS a
JOIN target AS b ON a.desk = b.desk AND a.rowid < b.rowid
   AND a.start_min < b.end_min AND b.start_min < a.end_min;
