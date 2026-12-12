"""Audit legacy descriptor repeats and point-manager histories by physical wire user."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, descriptor, digest
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members

MARKERS = (25, 28, 29, 101, 102)
KINDS = (*MARKERS, 27, 103, 104, 105)


def markers(c, prefix, kinds):
    for k in MARKERS:
        if k in kinds:
            c[f"{prefix}_{k}"] += 1


def adjacent(c, rows, left, right):
    a, b = rows[left], rows[right]
    middle = rows[left+1:right]
    kinds = [o["_eventid"] for o in middle]
    c["pairs"] += 1
    markers(c, "between", kinds)
    if descriptor(a) != descriptor(b):
        return
    c["equal"] += 1
    markers(c, "equal_between", kinds)
    if kinds and kinds[-1] == 25:
        c["equal_ends_in_reset"] += 1
    if 101 in kinds and 102 in kinds and 25 in kinds and kinds.index(101) < kinds.index(102) < kinds.index(25):
        c["equal_leave_join_reset"] += 1
    if kinds.count(25) > 1:
        c["equal_multiple_resets"] += 1
    c["equal_flags_" + hex(b["m_cmdFlags"])] += 1
    c["equal_shape_" + next(iter(a["m_data"])) + "_" + next(iter(b["m_data"]))] += 1
    if b["_gameloop"] == a["_gameloop"]:
        c["equal_same_loop"] += 1
    if kinds and b["_gameloop"] == middle[-1]["_gameloop"]:
        c["equal_same_loop_as_previous_record"] += 1
    c["equal_loop_gap_" + str(b["_gameloop"] - a["_gameloop"])] += 1
    c["equal_key_delta_" + str(b["m_sequence"] - a["m_sequence"])] += 1


def score(rows, build, totals):
    orders = defaultdict(list)
    for i, e in enumerate(rows):
        if e["_eventid"] == 27:
            orders[e["m_sequence"]].append(i)
    ordinary = (0x100108 if build <= 42178 else 0x80108, None, None, None, None)
    prior = None
    seen = set()
    for i, e in enumerate(rows):
        k = e["_eventid"]
        if k == 27:
            if prior is not None:
                adjacent(totals["adjacent_orders"], rows, prior, i)
            prior = i
            seen.clear()
        if k in MARKERS:
            seen.add(k)
        if e.get("m_state") != 2 or e["m_sequence"] is None:
            continue
        seq = e["m_sequence"]
        t = rows[i-1] if i else None
        paired = (t is not None and t["_eventid"] == 104 and t["m_sequence"] == seq
                  and t["_gameloop"] == e["_gameloop"])
        indices = orders.get(seq, [])
        pos = bisect_right(indices, i)
        end = indices[pos] if pos < len(indices) else None
        history = "prior_order" if pos else ("never_issued" if end is None else "returns")
        c = totals["keyed_state2_" + history]
        c["records"] += 1
        if paired:
            c["point_pairs"] += 1
        if prior is None:
            c["no_prior_order"] += 1
            if paired:
                c["point_no_prior_order"] += 1
                markers(c, "point_no_prior_order_before", seen)
            continue
        a = rows[prior]
        same = descriptor(a) == ordinary
        markers(c, "before", seen)
        if end is not None:
            after = {o["_eventid"] for o in rows[i+1:end]}
            markers(c, "after", after)
            if descriptor(a) != descriptor(rows[end]):
                c["changed_descriptor"] += 1
                markers(c, "changed_before", seen)
                markers(c, "changed_after", after)
        if not paired:
            continue
        if not same:
            c["point_other_flags_" + hex(a["m_cmdFlags"])] += 1
            if a["m_abil"] is not None:
                c["point_prior_explicit"] += 1
                c["point_prior_ability_link_" + str(a["m_abil"]["m_abilLink"])] += 1
                markers(c, "point_prior_explicit_before", seen)
        name = "point_" + history + ("_ordinary" if same else "_other")
        p = totals[name]
        p["records"] += 1
        p["prior_" + next(iter(a["m_data"]))] += 1
        markers(p, "before", seen)
        if end is not None:
            markers(p, "after", after)
            if descriptor(a) != descriptor(rows[end]):
                p["changed_descriptor"] += 1
            if rows[end]["m_data"].get("TargetPoint") != t["m_target"]:
                p["changed_target"] += 1
        if i < 2:
            continue
        close = rows[i-2]
        if close.get("m_state") != 0 or close["m_sequence"] is not None:
            continue
        p["after_close"] += 1
        if e["_gameloop"] <= close["_gameloop"]:
            continue
        p["gap"] += 1
        if seq != a["m_sequence"] + 1 or len(orders[a["m_sequence"]]) != 1:
            continue
        p["unique_previous_plus_one"] += 1
        if not all(o["_eventid"] in (104, 105) and o["m_sequence"] is None for o in rows[prior+1:i-2]):
            continue
        p["strict"] += 1
        if end is not None:
            if descriptor(a) != descriptor(rows[end]):
                p["strict_changed_descriptor"] += 1
            if rows[end]["m_data"].get("TargetPoint") != t["m_target"]:
                p["strict_changed_target"] += 1
            if len(indices) == 1:
                p["strict_unique_return"] += 1


def analyze(case):
    path, group, b, replay, game, schema = case
    if schema is None:
        p, raw, _ = members(path, replay, b)
    else:
        if digest(path.read_bytes()) != replay:
            raise ValueError("Unexpected transition replay")
        p = load_protocol(b)
        if digest(Path(p.__file__).read_bytes().replace(b"\r\n", b"\n")) != schema:
            raise ValueError("Unexpected transition protocol")
        with closing(MPQArchive(path)) as arc:
            raw = arc.read_file("replay.game.events")
    if digest(raw) != game:
        raise ValueError("Unexpected game member")
    users, bits = defaultdict(list), 0
    for e in p.decode_replay_game_events(raw):
        bits += e["_bits"]
        if e["_eventid"] in KINDS:
            users[e["_userid"]["m_userId"]].append(e)
    if bits != len(raw) * 8:
        raise ValueError("Partial decode")
    counts = defaultdict(Counter)
    for rows in users.values():
        score(rows, b, counts)
    return group, counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ten", "controls", "public"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    totals = {}
    selected = [c for c in cases(args.ten, args.controls, args.public) if c[2] <= 65006]
    with ProcessPoolExecutor(args.workers) as pool:
        for group, counts in pool.map(analyze, selected):
            dest = totals.setdefault(group, {"recordings": 0})
            dest["recordings"] += 1
            for name, c in counts.items():
                dest.setdefault(name, Counter()).update(c)
    print(json.dumps(totals, sort_keys=True, indent=2))
