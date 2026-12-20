"""Recalculate the 2026-12-20 drive log tables offline. Requires only Python 3.9+."""
import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

KST = timezone(timedelta(hours=9))


def local_time(row):
    return datetime.fromtimestamp(row["utc_ms"] / 1000, KST).strftime("%H:%M:%S.%f")[:-3]


def read_rows(archive, prefix):
    filename, = [n for n in archive.namelist() if n.startswith(prefix) and n.endswith(".jsonl")]
    with archive.open(filename) as src:
        return [json.loads(line) for line in src]


def samples(rows):
    # wheel_count and wheel_command share a snapshot. Voltage events may occur between them.
    count = None
    for x in rows:
        if x["event"] == "wheel_count":
            assert count is None
            count = x
        elif x["event"] == "wheel_command":
            assert count is not None and count["boot"] == x["boot"]
            assert 0 <= x["mono_ns"] - count["mono_ns"] < 10_000_000
            yield x, count["args"]
            count = None
    assert count is None


def segments(pairs, condition):
    for match, group in groupby(pairs, lambda pair: condition(*pair[0]["args"][:3])):
        if match:
            yield list(group)


def describe(label, rows, pairs):
    start, end = pairs[0][0], pairs[-1][0]
    # Ignore the interval leading up to the first matching snapshot.
    intervals = pairs[1:]
    ms = sum(counts[4] for _, counts in intervals) // 1000
    assert ms == end["args"][3] - start["args"][3]
    speed = ["", "", ""]
    if ms:
        assert all(c[4] > 0 for _, c in intervals)
        left, right = [sum(abs(c[i]) for _, c in intervals) for i in (2, 3)]
        speed = [round(1000 * left / ms, 2), round(1000 * right / ms, 2),
                 round(100 * (right - left) / left, 3) if left else ""]
    volts = [x["mv"] for x in rows if x["event"] == "board_input"
             and start["mono_ns"] <= x["mono_ns"] <= end["mono_ns"] and x["mv"] is not None]
    bounds = [f(p[0]["args"][i] for p in pairs) for i in (0, 1) for f in (min, max)]
    return [label, start["seq"], pairs[1][0]["seq"] if intervals else "", end["seq"], local_time(start), local_time(end),
            len(pairs), ms or "", *bounds, *speed, min(volts, default="")]


def summarize():
    with ZipFile(Path(__file__).with_name("drive-logs.zip")) as archive:
        for prefix, state in [("02-", "before"), ("03-", "after")]:
            rows = read_rows(archive, prefix)
            pairs = list(samples(rows))
            for direction, predicate in [
                ("forward", lambda l, r, s: s == 0 and min(l, r) > 0 and max(l, r) == 76),
                ("reverse", lambda l, r, s: s == 0 and l == r == -76),
            ]:
                groups = list(segments(pairs, predicate))
                longest = max(groups, key=lambda g: sum(c[4] for _, c in g[1:]))
                if state == "after" and direction == "forward":
                    # Retain the original D5 case (session 2) and report the longer session 3 as well.
                    prior, = [g for g in groups if g[0][0]["seq"] == 36028]
                    yield describe("after-forward-session2", rows, prior)
                yield describe(state + "-" + direction, rows, longest)
        rows = read_rows(archive, "05-")
        tail = read_rows(archive, "06-")
        combined = rows + tail
        assert len({r["boot"] for r in combined}) == 1
        assert all(b["seq"] == a["seq"] + 1 for a, b in zip(combined, combined[1:]))
        assert all(not r.get("missed") for r in combined)
        pairs = list(samples(combined))
        assert all(a[0]["args"][3] < b[0]["args"][3] for a, b in zip(pairs, pairs[1:]))
        for x, _ in pairs:
            left, right, steering, _ms = x["args"]
            if steering or min(left, right) < 0:
                assert max(abs(left), abs(right)) <= 76
        groups = segments(pairs, lambda l, r, s: s == 0 and max(l, r) == 255)
        for n, group in enumerate(groups, 1):
            yield describe(f"full-{n}", rows, group)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["run", "first_seq", "first_delta_seq", "last_seq", "start_kst", "end_kst",
                     "samples", "encoder_ms", "left_pwm_min", "left_pwm_max", "right_pwm_min",
                     "right_pwm_max", "left_counts_s", "right_counts_s", "right_bias_pct",
                     "min_board_mv_between_samples"])
    writer.writerows(summarize())
