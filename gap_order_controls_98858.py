"""Hide all point and close keys when testing orders after a quiet interval."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table, windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from single_prefix_98858 import REPORT


def runs(items, old):
    """Select by timing before reading modern point or close labels."""
    positions = {r[0]: j for j, r in enumerate(items)}
    for issue, points, close, _, _ in windows(items, old):
        before = items[positions[issue[0]]-1]
        after = items[positions[close[0]]+1]
        if issue[1]-before[1] < 3 or after[1] <= close[1]:
            continue
        if all(a[1] < b[1] for a, b in zip(points, points[1:])):
            family = "distinct"
        elif points[-1][1] < close[1]:
            family = "separate"
        else:
            family = "collision"
        yield issue, points, close, family, points[0][1] == issue[1]


def score(job):
    key, path, index, proof = job
    meta, users, sha = table(index)
    group = proof["group"]
    cohort = group if group in ("holdout", "98785", "41810") else "98858"
    old = cohort == "41810"
    check(sha == proof["index"] and meta["game"] == proof["game"] and
          meta["build"] == int("98858" if cohort == "holdout" else cohort) and
          meta["replay"] == key == digest(path.read_bytes()) and meta["size"] == path.stat().st_size,
          "Unrecognized reference or index")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc, "replay.game.events")
    check(digest(raw) == meta["game"], "Wrong raw events")
    scores = {}
    examples = {}
    for uid, items in users.items():
        for issue, points, close, family, initial in runs(items, old):
            physical(raw, issue, int(uid), old)
            for record in [*points, close]:
                physical(raw, record, int(uid), old)
                name = family if record is not close else (
                    "initial" if initial and family != "collision" else "other_close")
                stat = scores.setdefault(name, [0, 0, 0])
                stat[0] += 1
                stat[2] = max(stat[2], len(points))
                if record[3] != (None if old else issue[3]):
                    stat[1] += 1
                    examples.setdefault(name, [record[0], issue[3], record[3]])
    return key, dict(group=cohort, game=meta["game"], scores=scores, examples=examples)


def measure(paths, original, additional, fresh, holdout, previous, workers):
    files = json.loads(paths.read_bytes())
    prior = previous.read_bytes()
    check(digest(prior) == REPORT, "Wrong control inventory")
    records = json.loads(prior)["controls"]
    check(len(records) == 75 and records.keys() | {SOURCE} == files.keys() and SOURCE not in records,
          "Unexpected control set")
    jobs = []
    for key, proof in sorted(records.items()):
        folder = {"holdout": holdout, "final6": fresh, "additional10": additional}.get(proof["group"], original)
        jobs.append((key, Path(files[key]), folder/(key+".private.z"), proof))
    with ProcessPoolExecutor(workers) as pool:
        cases = dict(pool.map(score, jobs))
    check(len({row["game"] for row in cases.values()} | {SOURCE_GAME_SHA256}) == 76, "Repeated game")
    summary = {}
    for name in sorted({n for v in cases.values() for n in v["scores"]}):
        for cohort in ("41810", "98785", "98858", "holdout"):
            rows = [v["scores"][name] for v in cases.values() if name in v["scores"] and v["group"] == cohort]
            if rows:
                summary.setdefault(name, {})[cohort] = dict(files=len(rows), rows=sum(r[0] for r in rows),
                    misses=sum(r[1] for r in rows), max_points=max(r[2] for r in rows))
    return dict(previous=REPORT, summary=summary, controls=cases)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for n in ("paths", "original", "additional", "fresh", "holdout", "previous", "output"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result, sort_keys=True, indent=2)+"\n").encode())
    for name, groups in result["summary"].items():
        print(name, [tuple(v.values()) for v in groups.values()])
