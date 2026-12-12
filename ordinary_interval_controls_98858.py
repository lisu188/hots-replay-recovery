"""Mask child keys between immediately consecutive ordinary orders in keyed controls."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import table
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from ordinary_command_census_98858 import events
from single_prefix_98858 import REPORT


def windows(masked):
    """Only issues have visible keys. Require a later fresh upper boundary."""
    uses = Counter(q for t,k,q,ok in masked if k==27)
    previous = high = 0
    start = end = None
    for j,(tick,kind,key,ordinary) in enumerate(masked):
        if kind == 27:
            if ordinary and uses[key]==1 and key>high:
                if start is not None and end is not None and tick > masked[end][0]:
                    yield start,end,j,"next" if key==previous+1 else "jump"
            start = j if ordinary and key and uses[key]==1 else None
            previous = key
            high = max(high,key)
            end = None
        elif kind == 103 and start is not None and end is None:
            end = j
        elif kind not in (104,105) or end is not None:
            start = end = None


def classify(rows, marks):
    check(len(marks)==len(rows), "Frame mismatch")
    masked = [(r[1], k, q if k==27 else None, ok) for r,(k,q,ok) in zip(rows,marks)]
    stats = defaultdict(Counter)
    for i,c,j,relation in windows(masked):
        key = rows[i][3]
        drift = sum(rows[t][3] != key for t in range(i+1,c))
        updates = c-i-1
        score = stats[relation]
        score["intervals"] += 1
        score["updates"] += updates
        score["other_update"] += drift
        score["other_close"] += int(rows[c][3] != key)
        if drift == 0:
            score["anchored" if updates else "no_updates"] += 1
            score["wrong_eligible_close"] += int(rows[c][3] != key)
    return stats


def inspect(job):
    key, path, index, proof = job
    meta, users, fingerprint = table(index)
    group = proof["group"]
    build = 98785 if group=="98785" else 98858
    check(meta["replay"] == key == digest(path.read_bytes()) and meta["size"] == path.stat().st_size
          and meta["build"] == build and meta["game"] == proof["game"] and
          fingerprint == proof["index"], "Changed recording or frame inventory")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Changed physical game stream")
    total = defaultdict(Counter)
    for uid,rows in users.items():
        marks = list(events(int(uid),rows,raw))
        for relation, part in classify(rows,marks).items():
            total[relation].update(part)
    return str(build), key, total


def audit(paths, original, additional, fresh, holdout, previous, workers):
    files = json.loads(paths.read_bytes())
    raw = previous.read_bytes()
    check(digest(raw)==REPORT, "Different controls")
    records = json.loads(raw)["controls"]
    check(records.keys()|{SOURCE} == files.keys() and SOURCE not in records, "Recording inventory mismatch")
    jobs = []
    for key, proof in sorted(records.items()):
        group = proof["group"]
        if group != "41810":
            folder = {"holdout":holdout, "final6":fresh, "additional10":additional}.get(group,original)
            jobs.append((key, Path(files[key]), folder/(key+".private.z"), proof))
    by_build = defaultdict(dict)
    summary = defaultdict(lambda:defaultdict(Counter))
    with ProcessPoolExecutor(workers) as pool:
        for build, key, result in pool.map(inspect,jobs):
            by_build[build][key] = result
            for relation,counts in result.items():
                summary[build][relation].update(counts)
    check(len(by_build["98785"]) == 14 and len(by_build["98858"]) == 57, "Wrong cohort")
    print(json.dumps(summary))
    return dict(summary=summary, recordings=by_build, historical_semantics_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = audit(**args)
    encoded = (json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode()
    with out.open("xb") as f:
        f.write(encoded)
