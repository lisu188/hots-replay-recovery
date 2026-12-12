"""Audit unit update and manager pairs, plus separate later-build controls."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, descriptor, digest
from legacy_reset_history_98858 import KINDS, MARKERS, markers
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members


def relation(issue, update):
    data = issue["m_data"]
    if "TargetUnit" not in data:
        return next(iter(data))
    unit = data["TargetUnit"]
    if unit == update["m_target"]:
        return "same_unit_record"
    if unit["m_tag"] == update["m_target"]["m_tag"]:
        return "same_tag_new_snapshot"
    return "different_tag"


def transition(c, rows, i, prior, indices, ordinary):
    e = rows[i]
    c["updates"] += 1
    pos = bisect_right(indices, i)
    if pos != 1:
        c["ambiguous_or_missing_earlier_order"] += 1
        return
    actual = rows[indices[0]]
    if len(indices) > 1:
        c["also_later_order"] += 1
    if descriptor(actual) == ordinary:
        c["earlier_ordinary"] += 1
    c["earlier_" + relation(actual, e)] += 1
    if descriptor(actual) != descriptor(rows[prior]):
        c["latest_descriptor_differs"] += 1
        if rows[prior]["m_abil"] is not None:
            c["latest_explicit"] += 1


def score(rows, build, totals):
    orders = defaultdict(list)
    for i, e in enumerate(rows):
        if e["_eventid"] == 27:
            orders[e["m_sequence"]].append(i)
    ordinary = (0x100108 if build <= 42178 else 0x80108, None, None, None, None)
    prior = None
    seen = set()
    for i, e in enumerate(rows):
        kind = e["_eventid"]
        if kind == 27:
            prior = i
            seen.clear()
        if kind in MARKERS:
            seen.add(kind)
        if kind == 105 and e["m_sequence"] is not None:
            totals["coverage"]["keyed_units"] += 1
            if build >= 66488:
                transition(totals["transition"], rows, i, prior, orders.get(e["m_sequence"], []), ordinary)
        if kind != 103 or e["m_state"] not in (1, 2) or e["m_sequence"] is None:
            continue
        seq, state = e["m_sequence"], e["m_state"]
        t = rows[i-1] if i else None
        paired = (t is not None and t["_eventid"] == 105 and t["m_sequence"] == seq
                  and t["_gameloop"] == e["_gameloop"])
        if state == 1 and prior is not None and rows[prior]["m_cmdFlags"] == 0x10a:
            totals["coverage"]["state1_prior_0x10a"] += 1
            if paired:
                totals["coverage"]["unit_state1_prior_0x10a"] += 1
        if not paired:
            continue
        totals["coverage"]["paired"] += 1
        if prior is None:
            totals["coverage"]["no_prior_order"] += 1
            continue
        a = rows[prior]
        indices = orders.get(seq, [])
        pos = bisect_right(indices, i)
        end = indices[pos] if pos < len(indices) else None
        history = "prior_order" if pos else ("never_issued" if end is None else "returns")
        label = "ordinary" if descriptor(a) == ordinary else ("explicit" if a["m_abil"] else "other")
        c = totals[f"state{state}_{label}_{history}"]
        c["records"] += 1
        c["prior_flags_" + hex(a["m_cmdFlags"])] += 1
        c["prior_" + relation(a, t)] += 1
        markers(c, "before", seen)
        if state == 2 and a["m_abil"] is not None:
            c["prior_ability_link_" + str(a["m_abil"]["m_abilLink"])] += 1
        if end is not None:
            later = rows[end]
            markers(c, "after", {o["_eventid"] for o in rows[i+1:end]})
            if len(indices) == 1:
                c["unique_return"] += 1
            if descriptor(a) != descriptor(later):
                c["changed_descriptor"] += 1
            c["return_" + relation(later, t)] += 1
        if i < 2:
            continue
        close = rows[i-2]
        if close.get("m_state") != 0 or close["m_sequence"] is not None:
            continue
        c["after_close"] += 1
        if e["_gameloop"] <= close["_gameloop"]:
            continue
        c["gap"] += 1
        if seq != a["m_sequence"] + 1 or len(orders[a["m_sequence"]]) != 1:
            continue
        c["unique_previous_plus_one"] += 1
        if not all(o["_eventid"] in (104, 105) and o["m_sequence"] is None for o in rows[prior+1:i-2]):
            continue
        c["strict"] += 1
        if end is not None:
            c["strict_return_" + relation(later, t)] += 1
            if descriptor(a) != descriptor(later):
                c["strict_changed_descriptor"] += 1
            if len(indices) == 1:
                c["strict_unique_return"] += 1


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
    with ProcessPoolExecutor(args.workers) as pool:
        for group, counts in pool.map(analyze, cases(args.ten, args.controls, args.public)):
            dest = totals.setdefault(group, {"recordings": 0})
            dest["recordings"] += 1
            for name, c in counts.items():
                dest.setdefault(name, Counter()).update(c)
    print(json.dumps(totals, sort_keys=True, indent=2))
