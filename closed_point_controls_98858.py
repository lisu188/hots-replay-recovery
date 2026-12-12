"""Test masked command references on physical point runs ending at a state-zero close."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
import json
import zlib

from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from unit_update_refs_98858 import HISTORICAL


def table(path):
    data = zlib.decompress(path.read_bytes())
    meta, groups = json.loads(data)
    return meta, groups, digest(data)


def windows(items, old):
    """Use only the issue key. No candidate point or close key enters the forecast."""
    counts = Counter(row[3] for row in items if row[2] == 27)
    for j in range(1, len(items)-2):
        issue = items[j]
        if issue[2] != 27 or issue[4] != (0x100108 if old else 0x80108):
            continue
        if not issue[3] or counts[issue[3]] != 1:
            continue
        k = j+1
        while k < len(items) and items[k][2] == 104:
            k += 1
        if k == j+1 or k+1 >= len(items) or items[k][2] != 103 or items[k][5] != 0:
            continue
        # The old encoder's explicit updates have a different lifecycle. Require
        # absence on the entire old run, even where an individual row is a gap.
        if old and any(r[3] is not None for r in items[j+1:k+1]):
            continue
        before, after = items[j-1], items[k+1]
        gap = min(issue[1] - before[1], after[1] - items[k][1])
        yield issue, items[j+1:k], items[k], gap, after[2]


def tests(gap, following):
    yield "unbounded"
    if gap >= 1:
        yield "one"
    if gap >= 2:
        yield "two"
        if following == 27:
            yield "two_then_order"
    if gap >= 3:
        yield "three"
    if gap >= 4:
        yield "four"


def physical(raw, row, user, old):
    """Independent bit reader. Check the actual reference including its presence bit."""
    _, tick, kind, key, flags, state, offset, size, prior = row
    frame = raw[offset:offset+size]
    bit = 0

    def take(n):
        nonlocal bit
        v = 0
        while n:
            shift = bit & 7
            width = min(n, 8-shift)
            v = (v << width) | ((frame[bit >> 3] >> shift) & ((1 << width)-1))
            bit += width
            n -= width
        return v

    check(take((6,14,22,32)[take(2)]) == tick-prior and take(5) == user and
          take(7) == kind, "Bad physical header")
    if kind == 27:
        check(take(25 if old else 26) == flags and not take(1) and take(2) == 1,
              "Bad ordinary order")
        bit += 72
        check(old or not take(1), "Unexpected vector")
        check(take(32)+1 == key and not take(2), "Bad issue key or unit optionals")
    else:
        if kind == 103:
            check(take(2) == state == 0, "Unexpected close state")
        actual = take(32)+1 if take(1) else None
        check(actual == key, "Different on-wire sequence")
        if kind == 104:
            bit += 72
    check((bit+7)//8 == len(frame) == size, "Bad physical frame length")


def score(job):
    key, path, frame_path = job
    meta, groups, index_sha = table(frame_path)
    body = path.read_bytes()
    check(len(body) == meta["size"] and meta["replay"] == key == digest(body), "Wrong recording")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc, "replay.game.events")
    check(digest(raw) == meta["game"], "Wrong game member")
    build = meta["build"]
    old = build == 41810
    check(old == (key in HISTORICAL or key == SOURCE), "Unexpected history")
    group = ("original" if key == SOURCE else str(build) if build != 98858 else
             "development6" if key[0] in "012" else "validation23")
    scores = {}
    verified = 0
    for uid, items in groups.items():
        for issue, points, close, gap, following in windows(items, old):
            if gap >= 1:
                for r in [issue, *points, close]:
                    physical(raw, r, int(uid), old)
                    verified += 1
            for kind, members in ((104,points), (103,[close])):
                wrong = [r for r in members if r[3] != (None if old else issue[3])]
                for label in tests(gap, following):
                    name = str(kind)+"_"+label
                    record = scores.setdefault(name, [0,0,0])
                    record[0] += len(members)
                    record[1] += len(wrong)
                    record[2] = max(record[2], len(points))
    return key, dict(group=group, index_sha256=index_sha, verified=verified,
                     game_sha256=meta["game"], scores=scores)


def measure(paths, frames, workers):
    refs = json.loads(paths.read_bytes())
    check(len(refs) == 48 and SOURCE in refs and set(HISTORICAL) <= refs.keys(), "Wrong cohorts")
    jobs = [(k, Path(p), frames/(k+".private.z")) for k,p in sorted(refs.items())]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(score, jobs))
    samples = Counter(case["group"] for case in cases.values())
    check(dict(samples) == dict(original=1, development6=6, validation23=23, **{"98785":14,"41810":4}),
          "Different recording set")
    summary = {}
    for case in cases.values():
        group = summary.setdefault(case["group"], {})
        for name, (n, wrong, longest) in case["scores"].items():
            rec = group.setdefault(name, dict(rows=0, wrong=0, matches=0, max_points=0))
            rec["rows"] += n
            rec["wrong"] += wrong
            rec["matches"] += 1
            rec["max_points"] = max(rec["max_points"], longest)
    return dict(samples=samples, summary=summary, recordings=cases)


if __name__ == "__main__":
    cli = ArgumentParser()
    for arg in ("paths","frames","report"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    result = measure(args.paths, args.frames, args.workers)
    with args.report.open("xb") as f:
        f.write((json.dumps(result, indent=2, sort_keys=True)+"\n").encode())
    for name in sorted(result["summary"]["98785"]):
        print(name, [(k,v[name]["rows"],v[name]["wrong"]) for k,v in result["summary"].items()])
