"""Audit returning same-key orders and their intervening physical histories."""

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


def target(e):
    if e["_eventid"] == 27:
        return e["m_data"]
    return {"TargetPoint" if e["_eventid"] == 104 else "TargetUnit": e["m_target"]}


def compare(c, start, end, unkeyed, nxt, close, clean):
    before, after = target(start), target(end)
    c["target_pairs"] += 1
    changed = before != after
    if "TargetPoint" in before:
        relation = "point_changed" if changed else "point_equal"
    elif "TargetUnit" not in after:
        relation = "unit_to_other_kind"
    elif before["TargetUnit"]["m_tag"] != after["TargetUnit"]["m_tag"]:
        relation = "unit_tag_changed"
    else:
        relation = "unit_snapshot_changed" if changed else "unit_equal"
    c[relation] += 1
    if clean:
        c["clean_" + relation] += 1
    prefix = "changed_" if changed else "equal_"
    c[prefix + "pairs"] += 1
    if close:
        c[prefix + "with_close"] += 1
    if unkeyed:
        c[prefix + "with_unkeyed"] += 1
        if any(target(e) == after for e in unkeyed):
            c[prefix + "matches_any_unkeyed"] += 1
    if not close and not unkeyed:
        c[prefix + "neither_close_nor_unkeyed"] += 1
    if nxt is not None:
        c[prefix + "next_explicit_available"] += 1
        if target(nxt) == after:
            c[prefix + "matches_next_explicit"] += 1
            if nxt["m_sequence"] == end["m_sequence"]:
                c[prefix + "next_match_same_key"] += 1


def score(rows, totals):
    orders, history, explicit = defaultdict(list), defaultdict(list), []
    for i, e in enumerate(rows):
        seq, kind = e["m_sequence"], e["_eventid"]
        if seq is not None:
            history[seq].append(i)
            if kind == 27:
                orders[seq].append(i)
            elif kind in (104, 105):
                explicit.append(i)
    prior = None
    for i, e in enumerate(rows):
        seq, kind = e["m_sequence"], e["_eventid"]
        if kind == 27:
            prior = e
        elif e.get("m_state") not in (1, 2):
            continue
        if seq is None or seq not in orders:
            continue
        pos = bisect_right(orders[seq], i)
        if pos == len(orders[seq]):
            continue
        j = orders[seq][pos]
        c = totals["order_to_order" if kind == 27 else "manager_to_order"]
        c["windows"] += 1
        after = pos + 1 < len(orders[seq])
        if after:
            c["further_same_key_order"] += 1
        start = None
        if kind == 27:
            if "TargetUnit" in e["m_data"] or "TargetPoint" in e["m_data"]:
                start = e
        else:
            c[f"state_{e['m_state']}"] += 1
            earlier = history[seq][:bisect_right(history[seq], i) - 1]
            if not earlier:
                c["no_prior_same_key_record"] += 1
            elif (earlier == [i - 1] and rows[i-1]["_eventid"] in (104, 105)
                  and rows[i-1]["_gameloop"] == e["_gameloop"]):
                start = rows[i-1]
                c["paired_first_update"] += 1
            else:
                c["other_prior_history"] += 1
            if pos:
                c["prior_same_key_order"] += 1
            if any(k > j and rows[k]["_eventid"] != 27 for k in history[seq]):
                c["later_same_key_non_order"] += 1
        end, between = rows[j], rows[i+1:j]
        if prior is not None and descriptor(prior) == descriptor(end):
            c["descriptor_restored"] += 1
        others = [o for o in between if o["_eventid"] == 27]
        if others:
            c["interposed_order"] += 1
            if len(others) > 1:
                c["multiple_interposed_orders"] += 1
            last = others[-1]
            if last["m_sequence"] == seq + 1:
                c["last_interposed_key_plus_one"] += 1
            if descriptor(last) != descriptor(end):
                c["different_interposed_descriptor"] += 1
                if last["m_cmdFlags"] == end["m_cmdFlags"]:
                    c["different_descriptor_same_flags"] += 1
            last_idx = max(k for k in range(i+1, j) if rows[k]["_eventid"] == 27)
            if any(o["_eventid"] in (104, 105) and o["m_sequence"] == seq
                   for o in rows[last_idx+1:j]):
                c["same_key_update_after_interposed_order"] += 1
        if any(o["m_sequence"] == seq for o in between):
            c["same_key_between"] += 1
        close = any(o.get("m_state") == 0 for o in between)
        unkeyed = [o for o in between if o["_eventid"] in (104, 105) and o["m_sequence"] is None]
        if close:
            c["with_close"] += 1
        if unkeyed:
            c["with_unkeyed_update"] += 1
        if start is not None:
            clean = (not after and history[seq][0] == (i if kind == 27 else i - 1)
                     and len(between) == 1 and others and others[0]["m_sequence"] == seq + 1)
            p = bisect_right(explicit, j)
            nxt = rows[explicit[p]] if p < len(explicit) else None
            compare(c, start, end, unkeyed, nxt, close, clean)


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
        if e["_eventid"] in (27, 103, 104, 105):
            users[e["_userid"]["m_userId"]].append(e)
    if bits != len(raw) * 8:
        raise ValueError("Partial decode")
    counts = defaultdict(Counter)
    for rows in users.values():
        score(rows, counts)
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
