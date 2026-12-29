"""Find out which point build 41810 used when a repeated ordinary order came without a target.

The old recorder left a point out when it was at most 256 units from the last recorded one. Either the game kept the
stored point, or it silently went to the new one. Two measurements tell these readings apart:

1. Later points. If the stored point stays in place, no later recorded point of the order can lie within 256 units of
   it. If the game had moved on, the comparison would use the new point, and some later points would come close to the
   stored one again. Recordings of build 98858 contain every click, so they show how many to expect.
2. Resting places. Other players' unit targets contain a hero's exact position. A hero that has arrived and stands
   still shows the point that the game used.
"""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest
from recorder_rules_98858 import BOUNDARIES, FAMILY, OLD_HOLD, ORDER, POINT, RADIUS2, STATE, UNIT, order_target

RESET, NEW, REPEAT, UPDATE = "reset", "new", "repeat", "update"
OMITTED = "omitted"
REST = 8  # ticks without a further target before a position counts as a resting place


def distance2(a, b):
    return sum((a[k] - b[k]) ** 2 for k in "xy")


def point_of(e):
    """The point of an order or update, or None for every other target."""
    if e["_eventid"] == ORDER:
        kind, value = order_target(e)
        return value if kind == "TargetPoint" else None
    return e["m_target"] if e["_eventid"] == POINT else None


def old_gestures(rows):
    """Yield (player, gesture, point) from build 41810. A repeated ordinary order without a target yields OMITTED."""
    pending, ordinary = {}, {}
    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            pending.pop(user, None)
            yield user, RESET, None
        elif kind == ORDER:
            ordinary[user] = e["m_abil"] is None
            yield user, NEW, point_of(e)
        elif kind in (POINT, UNIT) and e["m_sequence"] is not None:
            pending[user] = e
        elif kind in (POINT, UNIT):
            yield user, UPDATE if ordinary.get(user) else NEW, point_of(e)
        elif kind == STATE and e["m_state"]:
            update = pending.pop(user, None)
            point = OMITTED if update is None else point_of(update)
            yield user, REPEAT if ordinary.get(user) else NEW, point


def new_gestures(rows):
    """Yield the same from build 98858, where a repeated order is a full order with its exact point."""
    last = {}
    for e in rows:
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            last.pop(user, None)
            yield user, RESET, None
        elif kind == ORDER:
            form = e["m_cmdFlags"] if e["m_abil"] is None else None
            yield user, REPEAT if form is not None and form == last.get(user) else NEW, point_of(e)
            last[user] = form
        elif kind in (POINT, UNIT):
            yield user, UPDATE if last.get(user) is not None else NEW, point_of(e)


def silently_moving(gestures):
    """Leave points out the way the old recorder would if the game always went to the newest click."""
    used = {}
    for user, gesture, point in gestures:
        before = used.get(user)
        used[user] = point
        if gesture == REPEAT and point is not None and before is not None and distance2(point, before) <= RADIUS2:
            point = OMITTED
        yield user, gesture, point


def later_points(gestures):
    """Count recorded points that follow an omitted one, and those that return to the stored point's neighbourhood."""
    stored, after, seen = {}, {}, Counter({name + "/" + what: 0 for name in (REPEAT, UPDATE) for what in ("points", "within_256")})
    for user, gesture, point in gestures:
        if point == OMITTED:
            if stored.get(user) is not None:
                seen["omitted"] += 1
                after[user] = True
            continue
        if after.pop(user, False) and gesture in (REPEAT, UPDATE) and point is not None:
            seen[gesture + "/points"] += 1
            seen[gesture + "/within_256"] += distance2(point, stored[user]) <= RADIUS2
        stored[user] = point
    return seen


def resting_places(game, tracker):
    """Compare heroes that stand still with the stored point of their player. Every stop counts once."""
    users, hero = {}, {}
    for e in tracker:
        if e["_eventid"] == 9:
            users[e["m_playerId"]] = e["m_userId"]
        elif e["_eventid"] == 1 and e["m_unitTypeName"].startswith(b"Hero"):
            hero[e["m_unitTagIndex"] << 18 | e["m_unitTagRecycle"]] = users.get(e["m_controlPlayerId"])
    state, pending, found = {}, {}, {}
    for n, e in enumerate(game):
        user, kind, loop = e["_userid"]["m_userId"], e["_eventid"], e["_gameloop"]
        if kind in BOUNDARIES:
            state.pop(user, None)
            continue
        if kind not in FAMILY:
            continue
        unit = e["m_target"] if kind == UNIT else e["m_data"].get("TargetUnit") if kind == ORDER else None
        mine = state.get(hero.get(unit["m_tag"])) if unit else None
        if mine and mine["point"] and mine["ordinary"] and not mine["held"] and loop - mine["loop"] >= REST:
            gap = distance2(unit["m_snapshotPoint"], mine["point"])
            if gap <= RADIUS2:
                found[hero[unit["m_tag"]], mine["n"]] = mine["how"], gap == 0
        now = state.setdefault(user, dict(point=None, ordinary=False, held=False, how=None, loop=0, n=0))
        if kind == ORDER:
            now.update(point=point_of(e), ordinary=e["m_abil"] is None, held=bool(e["m_cmdFlags"] & OLD_HOLD))
        elif kind == STATE and not e["m_state"]:
            now["held"] = False
            continue
        elif kind != STATE and e["m_sequence"] is not None:
            pending[user] = e
            continue
        elif kind == STATE:
            update = pending.pop(user, None)
            now.update(held=e["m_state"] == 2, loop=loop, n=n, how=OMITTED if update is None else "recorded")
            if update is not None:
                now["point"] = point_of(update)
            continue
        else:
            now["point"] = point_of(e)
        now.update(loop=loop, n=n, how="recorded")
    return Counter("%s/%s" % (how, "exact" if exact else "within_256") for how, exact in found.values())


def recording(job):
    from mpq_reader import MPQArchive
    path, key, build = job
    check(digest(Path(path).read_bytes()) == key, "Different recording")
    with closing(MPQArchive(Path(path))) as archive:
        if build == 41810:
            from protocol_loader import load_protocol
            p = load_protocol(41810)
            game = list(p.decode_replay_game_events(archive.read_file("replay.game.events")))
            tracker = p.decode_replay_tracker_events(archive.read_file("replay.tracker.events"))
            return key, (later_points(old_gestures(game)), resting_places(game, tracker))
        from mpq_mixed_sectors import read_member
        from opening_birth_wire import target_protocol
        game = target_protocol().decode_replay_game_events(read_member(archive, "replay.game.events"))
        return key, (later_points(silently_moving(new_gestures(game))), Counter())


def total(parts):
    result = Counter()
    for part in parts:
        for name, n in part.items():
            result[name] += n
    return dict(sorted(result.items()))


def measure(source, index, observations, controls, public, workers):
    from command_descriptor_history_98858 import cases
    from reference_cohort_98858 import PINS, recordings
    old = [(str(path), key, 41810) for path, _, build, key, _, _ in cases(source, controls, public) if build == 41810]
    new = [(str(path), key, 98858) for _, key, path in recordings(index, observations)]
    check(old[0][1] == SOURCE and len({key for _, key, _ in old + new}) == len(old + new), "Repeated recording")
    with ProcessPoolExecutor(workers) as pool:
        found = dict(pool.map(recording, old + new))
    seen, model = (total(found[key][0] for _, key, _ in jobs) for jobs in (old, new))
    expected = sum(seen[k + "/points"] * model[k + "/within_256"] / model[k + "/points"] for k in (REPEAT, UPDATE))
    stops = total(found[key][1] for _, key, _ in old)
    check(seen[REPEAT + "/within_256"] == seen[UPDATE + "/within_256"] == 0, "The stored point does not explain the recordings")
    return dict(format="stored-target-evidence-v1", recordings={"41810": len(old), "98858": len(new)}, cohort_sha256=PINS[1],
                later_points=dict(recorded_by_41810=seen, clicks_of_98858_if_the_game_had_moved=model,
                                  expected_within_256_if_the_game_had_moved=round(expected, 1)),
                resting_places=stops, ten=dict(later_points=dict(found[SOURCE][0]), resting_places=dict(found[SOURCE][1])))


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
