# How long was the desk staffed?

The shifts 08:00–12:00, 09:00–10:00 and 11:00–13:00 cover five hours. Comparing each shift to the previous end incorrectly sees a gap at 10:00.

[coverage.sql](coverage.sql) keeps the furthest end **across all previous rows** for each desk. Intervals use minute offsets on a common timeline. Touching shifts merge. Each output row gives a desk, the start and end of a continuous stretch and the minutes covered.

```sh
python3 check.py
```

The example includes a nested shift, an exact handover, a gap and a second desk. Run the query against your own `shifts(desk, start_min, end_min)` in SQLite.
