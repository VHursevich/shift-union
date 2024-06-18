"""Measure uncovered desk time and missing person-minutes in an opening schedule."""

import argparse
import csv
import re
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
COLUMNS = ["desk", "type", "value", "start", "end"]


def sql(name):
    return Path(__file__).with_name(name + ".sql").read_text(encoding="utf-8")


def minute(stamp):
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::00)?(?:Z|[+-]\d\d:\d\d)", stamp):
        raise ValueError(f"expected a whole minute with UTC offset, got {stamp!r}")
    value = datetime.fromisoformat(stamp)
    return (value - EPOCH) // timedelta(minutes=1)


def stamp(n):
    return (EPOCH + timedelta(minutes=n)).strftime("%Y-%m-%dT%H:%MZ")


def identifier(text):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", text):
        raise ValueError(f"invalid desk or worker identifier {text!r}")
    return text


def ingest(db, source):
    db.executescript(sql("schema"))
    rows = csv.reader(source, strict=True)
    if next(rows, None) != COLUMNS:
        raise ValueError("header must be " + ",".join(COLUMNS))
    for row in rows:
        try:
            if len(row) != 5:
                raise ValueError("expected five fields")
            desk, kind, value, start, end = row
            desk = identifier(desk)
            a, b = minute(start), minute(end)
            if b <= a:
                raise ValueError("end must follow start")
            if kind == "need":
                if (
                    not value.isascii()
                    or not value.isdigit()
                    or not 1 <= int(value) <= 10000
                ):
                    raise ValueError("target must be 1 to 10000")
                db.execute(
                    "INSERT INTO target VALUES (?,?,?,?)", (desk, int(value), a, b)
                )
            elif kind == "shift":
                db.execute(
                    "INSERT INTO duty VALUES (?,?,?,?)", (desk, identifier(value), a, b)
                )
            else:
                raise ValueError("type must be shift or need")
        except ValueError as exc:
            raise ValueError(f"row {rows.line_num}: {exc}") from exc
    if not db.execute("SELECT 1 FROM target").fetchone():
        raise ValueError("no demand windows")
    orphan = db.execute(
        "SELECT desk FROM duty EXCEPT SELECT desk FROM target LIMIT 1"
    ).fetchone()
    if orphan:
        raise ValueError(f"desk {orphan[0]} has no demand windows")
    conflict = db.execute(sql("conflicts")).fetchone()
    if conflict:
        worker, desk, other = conflict
        if worker:
            raise ValueError(f"{worker} booked at both {desk} and {other}")
        raise ValueError(f"overlapping demand windows at {desk}")
    db.execute("CREATE TEMP VIEW staffing AS " + sql("staffing"))


def report(stream, mode, output):
    with closing(sqlite3.connect(":memory:")) as db:
        ingest(db, stream)
        query = {
            "spans": "SELECT * FROM staffing ORDER BY desk, start_min",
            "short": "SELECT * FROM staffing WHERE short_minutes>0 ORDER BY desk, start_min",
            "totals": sql("totals"),
        }[mode]
        results = db.execute(query)
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            [
                col[0].removesuffix("_min") + "_utc"
                if col[0] in {"start_min", "end_min"}
                else col[0]
                for col in results.description
            ]
        )
        for row in results:
            if mode != "totals":
                row = (row[0], stamp(row[1]), stamp(row[2]), *row[3:])
            writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--show", choices=["spans", "short", "totals"], default="totals"
    )
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig", newline="") as stream:
            report(stream, args.show, sys.stdout)
    except (csv.Error, ValueError, OSError, OverflowError, sqlite3.Error) as exc:
        parser.error(str(exc))
