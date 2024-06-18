# How long was the desk staffed?

The entrance and kiosk are both short by **40 person-minutes**. The entrance needs one extra person for 40 minutes across three gaps. The kiosk needs two people for 20 minutes. A single total hides that difference.

| Desk | Open minutes | Below target | Missing person-minutes | Extra person-minutes | Peak shortage |
|---|---:|---:|---:|---:|---:|
| Counter | 75 | 0 | 0 | 15 | 0 |
| Entrance | 120 | 40 | 40 | 0 | 1 |
| Kiosk | 20 | 20 | 40 | 0 | 2 |

Run this [night shift](examples/night.csv) through SQLite with Python 3.11 or newer.

    python3 audit.py examples/night.csv
    python3 audit.py examples/night.csv --show short
    python3 audit.py examples/night.csv --show spans

The first command writes [desk totals](examples/totals.csv). The second pinpoints [shortages in UTC](examples/short.csv). The last shows every interval during opening hours where the required and present counts stay constant.

## Input rules

Use the header `desk,type,value,start,end`. Each row is a shift or a staffing requirement.

    desk,type,value,start,end
    hall,need,2,2026-03-07T23:00-03:00,2026-03-08T01:00-03:00
    hall,shift,A,2026-03-07T23:30-03:00,2026-03-08T01:00-03:00

- A `need` row sets the total required headcount, 1–10,000. Requirement windows at one desk can touch but cannot overlap. Time outside those windows is excluded.
- A `shift` row identifies one worker. Overlaps for that person at the same desk count once. Simultaneous bookings at different desks fail validation, as do shifts for unknown desks.
- Use short alphanumeric identifiers. Hyphens and underscores are also allowed after the first character. Each timestamp needs a date, whole minute and numeric UTC offset or Z. Intervals include the start and exclude the end. Use explicit offsets for repeated local times when the clocks change.

Requested and staffed minutes are both measured in person-minutes. Within each desk, requested minus staffed equals shortage minus surplus. Surplus at another hour cannot fill a gap.

## Inside the queries

[staffing.sql](staffing.sql) first merges each worker's nested and touching shifts using the furthest end of all earlier rows. It turns merged intervals into signed changes and combines handovers before taking running counts. A gap without any staff still appears because demand contributes its own events. The database never generates a row per minute.

For an existing table with only `shifts(desk, start_min, end_min)`, [coverage.sql](coverage.sql) gives continuous stretches of any staffing. For instance, 08:00–12:00, 09:00–10:00 and 11:00–13:00 cover five hours without a gap.

Run `python3 check.py` for the interval union and `python3 -m unittest -v` for validation, handovers, UTC conversion and 100 generated schedules compared against a minute-by-minute count.
