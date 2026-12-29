"""Evaluate the one-pass hypothesis on pinned blocker removals and visible second occupants."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from active_interleavings_98858 import interleavings
from blocker_reuse_turn_98858 import COHORT, SOURCE, STOCK, inspect, possible_cuts, strict_cuts
from literal_inputs_98785 import check, digest, pinned
from reference_cohort_98858 import PINS, reference

EARLIER = (38122, "fc1f2ea14e2d11fa7060a954071f8142c01cf5a69d508c8a6dc8e33d50ffd0ba")


def analyze(record):
    sha, build, map_key, initial, removed, ledger, checked = record
    check(initial.keys() == removed.keys() and set(removed.values()) == set(range(len(removed)))
          and set(initial.values()) <= {0, 1} and ledger, "Incomplete ordering data")
    families = [tuple(i for i in sorted(removed, key=removed.get) if initial[i] == kind)
                for kind in (0, 1)]
    visible = [i for _, _, _, i, _ in ledger]
    check(checked == 2 * len(removed) + len(ledger) and all(
        initial[i] == family and removed[i] == rank and time >= 610
        for family, rank, time, i, _ in ledger), "Incorrect slot, clock or coverage")
    weak = possible_cuts(ledger)
    check(weak == strict_cuts(ledger), "Independent per-family tests disagree")
    counts = interleavings(*families, visible)
    check(counts.keys() <= set(weak), "Inconsistent witnesses")
    # Distinct visit orders can support more than one choice of flags.
    return dict(sha256=sha, build=build, stock_dragon=map_key == STOCK,
                family_sizes=list(map(len, families)), physical_frames=checked,
                generation_two=len(visible), outside_wave=sum(not r[4] for r in ledger),
                family_splits=weak, orders_per_visible_split=[[k, str(v)] for k, v in counts.items()],
                must_take_branch=min(counts) if counts else None,
                must_skip_branch=len(visible) - max(counts) if counts else None,
                undecided_visible=max(counts) - min(counts) if counts else None,
                unobserved=len(removed) - len(visible))


def examine(case):
    return analyze(inspect(case, return_orders=True))


def cohort(observations):
    prior = json.loads(pinned(observations / "blocker-reuse-turn-98858.json", *EARLIER))
    old = {item["sha256"]: item for item in prior["cases"]}
    current = reference(observations)["bytes_by_sha256"]
    check(len(old) == 60 and digest("".join(sorted(old)).encode()) == COHORT and
          set(current).intersection(old) == {k for k in old if old[k]["build"] == 98858},
          "Reference sets disagree")
    check(len(current.keys() | old.keys()) == 116 and SOURCE in old, "Unexpected cohort")
    return old, current


def summarize(rows, observations):
    old, current = cohort(observations)
    check([r["sha256"] for r in rows] == sorted(current.keys() | old.keys()), "Recording order or identity")
    for item in rows:
        key = item["sha256"]
        if key in old:
            prior = old[key]
            check([item["build"], item["physical_frames"], item["generation_two"], item["family_splits"]] ==
                  [prior["build"], prior["checked_frames"], prior["generation_two"], prior["shared_cuts"]],
                  "Earlier observations changed")
        if key in current:
            check(item["build"] == 98858, "Current build identity")
    summary = {}
    for build in sorted({r["build"] for r in rows}):
        section = [r for r in rows if r["build"] == build]
        counts = [len(r["orders_per_visible_split"]) for r in section]
        valid = [r for r in section if r["orders_per_visible_split"]]
        summary[build] = dict(
            recordings=len(section), stock_dragon=sum(r["stock_dragon"] for r in section),
            compatible=len(valid), strictly_increasing=sum(0 in r["family_splits"] for r in section),
            feasible_split_counts=dict(sorted(Counter(counts).items())),
            removed_splits=sum(len(r["family_splits"]) - len(r["orders_per_visible_split"]) for r in section),
            **{name: sum(r[name] for r in section) for name in
               ("physical_frames", "generation_two", "outside_wave", "unobserved")},
            **{name: sum(r[name] for r in valid) if valid else None for name in
               ("must_take_branch", "must_skip_branch", "undecided_visible")})
    return dict(earlier=EARLIER, current=PINS, source=SOURCE, groups=summary, cases=rows,
                first_target_slot=None, actual_flags_known=False, synchronization_recovered=False)


def report(index, observations, jobs):
    old, current = cohort(observations)
    files = json.loads(index.read_bytes())
    check(files.keys() == current.keys() | old.keys(), "Different recordings")
    for key, size in current.items():
        check(Path(files[key]).stat().st_size == size, "Wrong size")
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(examine, [(k, Path(files[k])) for k in sorted(files)]))
    return summarize(rows, observations)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("index", "observations", "output"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--jobs", type=int, default=3)
    args = cli.parse_args()
    result = report(args.index, args.observations, args.jobs)
    with args.output.open("xb") as stream:
        stream.write((json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result["groups"]))
