"""Check on 24 recordings of build 41810 how a short fire record has to be read.

1. The old recorder sometimes wrote a full order under a number that a fire record had opened. That order shows
   which command the number stands for, so it tests the rule "a fire record repeats the last full order" directly.
2. For commands that fire once, abilities that create a unit at their target show the same. One row per ability.
3. An ordinary fire record without a target update leaves its target open. The smallest recorded move bounds the
   error. Abilities record their target every time, so they are counted separately.
4. The converter accepts one command grammar. It is tried on every recording.
"""
from argparse import ArgumentParser
from bisect import bisect_left, insort
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from fire_record_evidence_98858 import MIN_ORDERS, SHARE, old_recording
from fire_records_98858 import commands
from literal_inputs_98785 import SOURCE, check, digest
from recorder_rules_98858 import BOUNDARIES, FAMILY, ORDER, POINT, RADIUS2, STATE, UNIT, descriptor, total


def meaning(rows):
    """Compare what a fire record repeats with the later full order that carries its number."""
    seen, full, numbers, opened = Counter(), defaultdict(list), defaultdict(list), defaultdict(dict)
    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            for table in (full, numbers, opened):
                table.pop(user, None)
        elif kind == STATE and e["m_state"] and e["m_sequence"] is not None and full[user]:
            near = bisect_left(numbers[user], e["m_sequence"], key=lambda v: v[0])
            opened[user][e["m_sequence"]] = {
                "last_full_order": full[user][-1], "full_order_before_the_last": full[user][-2] if len(full[user]) > 1 else None,
                "full_order_with_the_next_smaller_number": full[user][numbers[user][near - 1][1]] if near else None}
        elif kind == ORDER:
            for name, order in opened[user].pop(e["m_sequence"], {}).items():
                seen["compared"] += name == "last_full_order"
                seen["same_as/" + name] += order is not None and descriptor(order) == descriptor(e)
            if e["m_sequence"] is not None:
                insort(numbers[user], (e["m_sequence"], len(full[user])))
            full[user].append(e)
    return seen


def moves(rows):
    """Measure how far a target had moved when a fire record came with a target update of its own."""
    seen, last, pending, ordinary, nearest = Counter(), {}, {}, {}, None
    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            last.pop(user, None)
            ordinary.pop(user, None)
        if kind not in FAMILY:
            continue
        if kind == STATE:
            update, before = pending.pop(user, None), last.get(user)
            if e["m_state"] and user in ordinary and before is not None and before["_eventid"] == POINT:
                group = "ordinary" if ordinary[user] else "ability"
                if update is None:
                    seen[group + "/point_not_recorded"] += 1
                elif update["_eventid"] == POINT:
                    distance = sum((update["m_target"][k] - before["m_target"][k]) ** 2 for k in "xy")
                    seen[group + "/point_recorded"] += 1
                    seen[group + "/point_recorded_within_256"] += distance <= RADIUS2
                    if ordinary[user]:
                        nearest = distance if nearest is None else min(nearest, distance)
            if update is not None:
                last[user] = update
            continue
        if kind == ORDER:
            name, target = next(iter(e["m_data"].items()))
            kinds = {"TargetPoint": POINT, "TargetUnit": UNIT}
            last[user], ordinary[user] = {"_eventid": kinds.get(name), "m_target": target}, e["m_abil"] is None
        elif e["m_sequence"] is None:
            last[user] = e
        else:
            pending[user] = e
            before = last.get(user)
            if kind == UNIT:
                seen["unit_target_recorded"] += 1
                seen["unit_target_recorded_again_unchanged"] += (
                    before is not None and before["_eventid"] == UNIT and before["m_target"] == e["m_target"])
    return dict(seen), nearest


def abilities(recordings):
    """List every ability that creates a unit, learned from full orders only, with its fire records."""
    units, rows = defaultdict(Counter), [row for part in recordings for row in part]
    for full, link, types in rows:
        for name in types if full else ():
            units[name][link] += 1
    owner = {}
    for name, links in units.items():
        link, n = links.most_common(1)[0]
        if link is not None and n >= MIN_ORDERS and n >= SHARE * sum(links.values()):
            owner[name] = link
    result = {}
    for link in sorted(set(owner.values())):
        mine = [(full, any(owner.get(t) == link for t in types)) for full, at, types in rows if at == link]
        result[str(link)] = dict(
            units=sorted(name for name, v in owner.items() if v == link),
            full_orders=sum(full for full, _ in mine), full_orders_that_created=sum(full and made for full, made in mine),
            fire_records=sum(not full for full, _ in mine), fire_records_that_created=sum(made and not full for full, made in mine))
    return result


def grammar(rows):
    try:
        commands(rows)
    except ValueError as error:
        return str(error)
    return "accepted"


def recording(job):
    from mpq_reader import MPQArchive
    from protocol_loader import load_protocol
    path, key, _ = job
    summons = old_recording(job)  # also checks both digests
    with closing(MPQArchive(Path(path))) as archive:
        rows = list(load_protocol(41810).decode_replay_game_events(archive.read_file("replay.game.events")))
    counts, nearest = moves(rows)
    return key, dict(summons=summons, meaning=meaning(rows), moves=counts, nearest=nearest, grammar=grammar(rows))


def summary(parts):
    near = [p["nearest"] for p in parts if p["nearest"] is not None]
    return dict(recordings=len(parts), later_full_order=total(p["meaning"] for p in parts), targets=total(p["moves"] for p in parts),
                smallest_squared_move_of_an_ordinary_order=min(near) if near else None,
                grammar=dict(Counter(p["grammar"] for p in parts).most_common()))


def measure(source, controls, public, workers):
    from command_descriptor_history_98858 import cases
    jobs = [(str(path), key, member) for path, _, build, key, member, _ in cases(source, controls, public) if build == 41810]
    check(jobs[0][1] == SOURCE and len({key for _, key, _ in jobs}) == len(jobs), "Repeated recording")
    with ProcessPoolExecutor(workers) as pool:
        found = dict(pool.map(recording, jobs))
    parts = [found[key] for _, key, _ in jobs]
    return dict(format="fire-record-checks-v1", build=41810, recordings_sha256=digest(json.dumps([k for _, k, _ in jobs]).encode()),
                creating_abilities=abilities([p["summons"] for p in parts]), ten=summary(parts[:1]), others=summary(parts[1:]))


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "controls", "public"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    cli.add_argument("--output", type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    text = json.dumps(measure(**args), indent=2) + "\n"
    if output:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
