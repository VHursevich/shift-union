import io
import random
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

from audit import ingest, minute, report, sql

HEADER = "desk,type,value,start,end\n"
TERM = "2026-01-01T10:00Z,2026-01-01T11:00Z\n"


class Staffing(unittest.TestCase):
    def test_examples(self):
        for mode in ["short", "totals"]:
            out = io.StringIO()
            with Path("examples/night.csv").open() as source:
                report(source, mode, out)
            self.assertEqual(out.getvalue(), Path(f"examples/{mode}.csv").read_text())

    def test_offsets(self):
        self.assertEqual(
            minute("2026-11-01T01:30-05:00") - minute("2026-11-01T01:30-04:00"), 60
        )
        for t in ["2026-01-01T00:00", "2026-01-01T00:00:01Z", "bad"]:
            with self.assertRaises(ValueError):
                minute(t)

    def test_cross_desk_and_target_conflicts(self):
        for data in [
            "a,need,1," + TERM + "a,need,2," + TERM,
            "a,need,1,"
            + TERM
            + "b,need,1,"
            + TERM
            + "a,shift,X,"
            + TERM
            + "b,shift,X,"
            + TERM,
            "a,need,1," + TERM + "b,shift,X," + TERM,
            "a,need,0," + TERM,
            "a,shift,X," + TERM,
            "a,need,1," + TERM + "b,shift,=formula," + TERM,
        ]:
            with (
                closing(sqlite3.connect(":memory:")) as db,
                self.assertRaises(ValueError),
            ):
                ingest(db, io.StringIO(HEADER + data))

    def test_adjacent_event_changes_combined(self):
        data = (
            HEADER
            + "a,need,1,"
            + TERM
            + "a,shift,A,2026-01-01T10:00Z,2026-01-01T10:30Z\na,shift,B,2026-01-01T10:30Z,2026-01-01T11:00Z\n"
        )
        with closing(sqlite3.connect(":memory:")) as db:
            ingest(db, io.StringIO(data))
            self.assertEqual(
                db.execute(
                    "SELECT end_min-start_min,present,required FROM staffing"
                ).fetchall(),
                [(60, 1, 1)],
            )

    def test_minute_oracle(self):
        rng = random.Random(741)
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(sql("schema"))
            db.execute("CREATE TEMP VIEW staffing AS " + sql("staffing"))
            db.executemany(
                "INSERT INTO target VALUES ('a',?,?,?)",
                [(2, 0, 12), (1, 12, 17), (3, 21, 30)],
            )
            for _ in range(100):
                db.execute("DELETE FROM duty")
                duty = []
                for _ in range(rng.randrange(16)):
                    a = rng.randrange(-3, 30)
                    duty.append((str(rng.randrange(4)), a, rng.randrange(a + 1, 36)))
                db.executemany("INSERT INTO duty VALUES ('a',?,?,?)", duty)
                expected = []
                for m in range(30):
                    if 17 <= m < 21:
                        continue
                    staff = len({w for w, a, b in duty if a <= m < b})
                    need = 2 if m < 12 else 1 if m < 17 else 3
                    expected.append((m, staff, need))
                actual = []
                for _, start, end, staff, need, short, extra in db.execute(
                    "SELECT * FROM staffing ORDER BY start_min"
                ):
                    actual.extend((m, staff, need) for m in range(start, end))
                    self.assertEqual(short - extra, (need - staff) * (end - start))
                self.assertEqual(actual, expected)
