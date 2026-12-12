"""Measure recorded XY deltas around old command state changes and missing reference keys."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, digest
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members

RADIUS = 256
FILTER = {25, 27, 28, 29, 101, 102, 103, 104, 105}


def distance2(a, b):
    # The comparator subtracts in a DWORD before widening to signed 64 bits.
    def delta(k):
        return ((a[k] - b[k] + 2**31) % 2**32) - 2**31
    return delta("x")**2 + delta("y")**2


def record(stats, name, d):
    cell = stats.setdefault(name, dict(rows=0, equal=0, below=0, boundary=0, above=0))
    cell["rows"] += 1
    edge = RADIUS**2
    field = "equal" if d == 0 else "below" if d < edge else "boundary" if d == edge else "above"
    cell[field] += 1
    if d > edge:
        cell["nearest_above"] = min(d, cell.get("nearest_above", d))


def score(history, stats, ordinary):
    point = previous = None
    descriptor = None
    for i, event in enumerate(history):
        k = event["_eventid"]
        if k == 27:
            descriptor = event["m_cmdFlags"], (event["m_abil"] or {}).get("m_abilLink")
        if k == 104 and point is not None:
            d = distance2(event["m_target"], point)
            nxt = history[i+1] if i+1 < len(history) else None
            group = None
            if event["m_sequence"] is None:
                record(stats, "unkeyed", d)
                record(stats, "unkeyed_after_" + previous, d)
                group = "unkeyed"
            elif (nxt and nxt["_eventid"] == 103 and nxt["m_state"] in (1, 2)
                  and event["m_sequence"] == nxt["m_sequence"] and event["_gameloop"] == nxt["_gameloop"]):
                record(stats, "keyed_start_after_" + previous, d)
                if previous == "state_0":
                    group = "keyed_after_close"
            if group:
                if descriptor == (ordinary, None):
                    record(stats, group + "_ordinary_prior", d)
                if d <= RADIUS**2:
                    flags, link = descriptor or (0, None)
                    record(stats, f"{group}_exception_prior_{flags:#x}_{link}", d)
        if k == 103:
            previous = "state_" + str(event["m_state"])
            continue
        if k == 104:
            point, previous = event["m_target"], "point"
        elif k == 27:
            point, previous = event["m_data"].get("TargetPoint"), "order"
        else:
            point = previous = None


def analyze(case):
    path, group, build, replay, game, schema = case
    if schema is None:
        p, raw, _ = members(path, replay, build)
    else:
        if digest(path.read_bytes()) != replay:
            raise ValueError("Reference mismatch")
        p = load_protocol(build)
        if digest(Path(p.__file__).read_bytes().replace(b"\r\n", b"\n")) != schema:
            raise ValueError("Transition protocol mismatch")
        with closing(MPQArchive(path)) as arc:
            raw = arc.read_file("replay.game.events")
    if digest(raw) != game:
        raise ValueError("Game member mismatch")
    users, bits = defaultdict(list), 0
    for e in p.decode_replay_game_events(raw):
        bits += e["_bits"]
        if e["_eventid"] in FILTER:
            users[e["_userid"]["m_userId"]].append(e)
    if bits != len(raw)*8:
        raise ValueError("Partial decode")
    stats = {}
    for history in users.values():
        score(history, stats, 0x100108 if build in (41810, 42178) else 0x80108)
    return group, stats


def measure(ten, controls, public, workers):
    cohort = [case for case in cases(ten, controls, public) if case[2] <= 65006]
    if len(cohort) != 33:
        raise ValueError("Historical cohort mismatch")
    totals = {}
    with ProcessPoolExecutor(workers) as pool:
        for group, stats in pool.map(analyze, cohort):
            out = totals.setdefault(group, dict(recordings=0, samples={}))
            out["recordings"] += 1
            for name, summary in stats.items():
                target = out["samples"].setdefault(name, {})
                for key, n in summary.items():
                    target[key] = (min(n, target.get(key, n)) if key == "nearest_above"
                                   else n + target.get(key, 0))
    return dict(radius=RADIUS, groups=totals, inferred_keys=0, projected_events=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("ten", "controls", "public", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    results = measure(**args)
    with out.open("xb") as file:
        file.write((json.dumps(results, indent=2, sort_keys=True)+"\n").encode())
    for name, g in results["groups"].items():
        print(name, [(k, r["rows"], r["rows"]-r["above"], r.get("nearest_above"))
                     for k, r in g["samples"].items() if not k.startswith("unkeyed_after")])
