"""Measure how recordings of build 98858 write one command, from its order to its release.

`review` follows every command number through one decoded stream and counts what it sees. The same function runs on
genuine recordings and on converted streams, so both are held to one standard. `returns` describes the counterpart in
build 41810, where updates and releases had no number and a full order was repeated to make an open command current.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest

ORDER, STATE, POINT, UNIT = 27, 103, 104, 105
FAMILY = (ORDER, STATE, POINT, UNIT)
BOUNDARIES = (25, 101, 102)  # manager reset, leave, join
OLD_HOLD, NEW_HOLD = 1 << 20, 1 << 19
RADIUS2 = 256 ** 2  # the recorder writes a point only when it is farther than 1/16 of a cell from the last one

# None of these occurs in a genuine recording of build 98858.
BREACHES = ("order_on_a_used_number", "fire_record", "record_without_a_number", "point_update_within_256",
            "unit_update_to_the_same_unit", "queued_order_not_released_at_once", "ordinary_order_over_an_open_one",
            "held_at_the_end")


def order_target(e):
    (kind, value), = e["m_data"].items()
    return kind, value


def update_target(e):
    return "TargetPoint" if e["_eventid"] == POINT else "TargetUnit", e["m_target"]


def same_target(old, new):
    """Would the current recorder treat the new target as unchanged?"""
    if old[0] != new[0]:
        return False
    if new[0] == "TargetPoint":
        return sum((old[1][axis] - new[1][axis]) ** 2 for axis in "xy") <= RADIUS2
    if new[0] == "TargetUnit":
        return old[1]["m_tag"] == new[1]["m_tag"] and (new[1]["m_tag"] != 0 or old[1] == new[1])
    return True


def review(rows):
    """Count the life of every command in a stream of build 98858, including each breach of the measured rules."""
    seen, live, used, waiting = Counter({name: 0 for name in BREACHES}), defaultdict(dict), defaultdict(set), {}

    def settle(user, e):
        """The record after a queued order must be its own release on the same tick."""
        key, loop = waiting.pop(user)
        done = e is not None and e["_eventid"] == STATE and (e["m_sequence"], e["_gameloop"]) == (key, loop)
        seen["queued_order_released_at_once" if done else "queued_order_not_released_at_once"] += 1

    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind not in FAMILY and kind not in BOUNDARIES:
            continue
        if user in waiting:
            settle(user, e)
        if kind in BOUNDARIES:
            seen["held_at_a_boundary"] += sum(c["held"] for c in live.pop(user, {}).values())
            used.pop(user, None)
            continue
        key, mine = e["m_sequence"], live[user]
        if key is None:
            seen["record_without_a_number"] += 1
        elif kind == ORDER:
            seen["orders"] += 1
            seen["order_on_a_used_number"] += key in used[user]
            held, ordinary = bool(e["m_cmdFlags"] & NEW_HOLD), e["m_abil"] is None
            for other in mine.values():
                if other["held"]:
                    if other["displaced"] is None:
                        other["displaced"] = e["_gameloop"]
                    seen["ordinary_order_over_an_open_one"] += ordinary and other["ordinary"]
            mine[key] = dict(held=held, ordinary=ordinary, target=order_target(e), displaced=None, continued=False)
            used[user].add(key)
            seen["held_orders"] += held
            seen["most_open"] = max(seen["most_open"], sum(c["held"] for c in mine.values()))
            if ordinary and not held:
                seen["queued_orders"] += 1
                waiting[user] = key, e["_gameloop"]
        elif key not in mine:
            seen["reference_without_an_earlier_order"] += 1
        else:
            c = mine[key]
            if c["displaced"] is not None and not c["continued"]:
                c["continued"] = True
                name = {STATE: "release", POINT: "point", UNIT: "unit"}[kind]
                if kind == STATE and c["displaced"] == e["_gameloop"]:
                    name = "release_on_the_same_tick"
                seen["displaced_then/" + name] += 1
            if kind == STATE:
                seen["fire_record"] += e["m_state"] != 0
                seen["releases"] += 1
                del mine[key]
                continue
            target = update_target(e)
            repeated = same_target(c["target"], target)
            if kind == POINT:
                seen["point_updates"] += 1
                seen["point_update_within_256"] += repeated
            else:
                seen["unit_updates"] += 1
                seen["unit_update_to_the_same_unit"] += repeated
            c["target"] = target
    for user in list(waiting):
        settle(user, None)
    seen["held_at_the_end"] += sum(c["held"] for mine in live.values() for c in mine.values())
    return seen


def descriptor(e):
    return e["m_cmdFlags"], e["m_abil"], e["m_otherUnit"], e["m_unitGroup"]


def returns(rows):
    """Count the full orders of build 41810 that reuse the number of a command which is still held."""
    seen, live, last, current, after = Counter(), defaultdict(dict), {}, {}, {}

    def abandon(user):
        """A held command that is no longer current gets no further record."""
        seen["displaced_and_never_continued"] += sum(key != current.get(user) for key in live[user])

    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            abandon(user)
            for table in (live, last, current, after):
                table.pop(user, None)
            continue
        if kind not in FAMILY or kind in (POINT, UNIT) and e["m_sequence"] is not None:
            continue  # a numbered update belongs to the fire record behind it
        if after.pop(user, False):
            seen["then/" + ("release" if kind == STATE and not e["m_state"] else
                            "update" if kind in (POINT, UNIT) else "another_command")] += 1
        mine = live[user]
        if kind == ORDER:
            key, last[user] = e["m_sequence"], e
            if key in mine:
                seen["returns"] += 1
                seen["returns_that_repeat_the_descriptor"] += descriptor(mine[key]) == descriptor(e)
                after[user] = True
        elif kind == STATE and e["m_state"]:
            key = e["m_sequence"]
            seen["fire_records_on_an_open_number"] += key is not None and key in mine
        else:
            if kind == STATE:
                mine.pop(current.get(user), None)
            continue
        current[user] = key
        if user in last and key is not None and last[user]["m_cmdFlags"] & OLD_HOLD:
            mine[key] = last[user]
    for user in list(live):
        abandon(user)
    return seen


def decoded(job):
    from mpq_reader import MPQArchive
    path, key, build = job
    raw = Path(path).read_bytes()
    check(digest(raw) == key, "Different recording")
    with closing(MPQArchive(Path(path))) as archive:
        if build == 41810:
            from protocol_loader import load_protocol
            return key, returns(load_protocol(41810).decode_replay_game_events(archive.read_file("replay.game.events")))
        from mpq_mixed_sectors import read_member
        from opening_birth_wire import target_protocol
        return key, review(target_protocol().decode_replay_game_events(read_member(archive, "replay.game.events")))


def total(parts):
    result = Counter()
    for part in parts:
        for name, n in part.items():
            result[name] = max(result[name], n) if name == "most_open" else result[name] + n
    return dict(sorted(result.items()))


def measure(source, index, observations, controls, public, workers):
    from command_descriptor_history_98858 import cases
    from reference_cohort_98858 import PINS, recordings
    current = [(str(path), key, 98858) for _, key, path in recordings(index, observations)]
    old = [(str(path), key, 41810) for path, _, build, key, _, _ in cases(source, controls, public) if build == 41810]
    check(old[0][1] == SOURCE and len({key for _, key, _ in current + old}) == len(current + old), "Repeated recording")
    with ProcessPoolExecutor(workers) as pool:
        found = dict(pool.map(decoded, current + old))
    parts = [found[key] for _, key, _ in current]
    summary = total(parts)
    check(all(summary[name] == 0 for name in BREACHES), "A genuine recording breaks a rule")
    return dict(
        format="recorder-rules-v1", build=98858, cohort_sha256=PINS[1], recordings=len(parts), current=summary,
        recordings_with_queued_orders=sum(p["queued_orders"] > 0 for p in parts),
        recordings_with_unit_updates=sum(p["unit_updates"] > 0 for p in parts),
        recordings_with_a_displaced_command=sum(any(k.startswith("displaced_then") for k in p) for p in parts),
        old=dict(ten=total([found[SOURCE]]), others=dict(recordings=len(old) - 1, **total(found[k] for _, k, _ in old[1:]))))


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "index", "observations", "controls", "public"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    cli.add_argument("--output", type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    text = json.dumps(measure(**args), indent=2, sort_keys=True) + "\n"
    if output:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
