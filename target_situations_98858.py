"""Describe every unit that players of build 98858 aimed at, so that TEN's targets can be compared with them.

An order, a target update, a click or a ping can name a unit. It is described by four things: whether the player saw the
unit, whether it was alive, whose unit it was, and whether the same tick contains a second position of it. The module also
records the type number of every unit that was aimed at or selected, the order in which a selection of several unit types
lists its groups, and, on Dragon Shire, how far the recorded height of a unit is from the ground.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import check, digest
from match_selections import at, timeline
from terrain_floor_98858 import blend, vertices

SEEN, UNSEEN = 111, 175  # m_targetUnitFlags. An unseen unit is recorded without its tag.
SOON = 16  # ticks after a death that count as "just died"
LOWEST = 31744  # the ground of the simulation never lies lower
AXES = "xyz"
TAGS = {39: ("click", "m_unitTag"), 36: ("ping", "m_unit")}  # records that name a unit by its tag alone


def unit_of(row):
    kind = row["_eventid"]
    return row["m_data"].get("TargetUnit") if kind == 27 else row["m_target"] if kind == 105 else None


def teams_of(tracker, slots):
    """Return {owner: team} for the ten players and for the owners 11 and 12 of the two teams' other units."""
    players = {e["m_playerId"]: slots[e["m_slotId"]]["m_teamId"] for e in tracker if e["_eventid"] == 9}
    check(sorted(players.values()) == [0] * 5 + [1] * 5, "Not two teams of five players")
    return players | {11: 0, 12: 1}


def relation(teams, player, owner):
    if owner not in teams:
        return "neutral"
    return "own" if owner == player else "ally" if teams[owner] == teams[player] else "enemy"


def life(teams, player, tag, loop, history, bits, owner=None):
    """Was the unit alive, and whose was it? An owner in the record counts more than the one in the tracker."""
    states = history.get(divmod(tag, 1 << bits))
    state = at(states, loop) if states else None
    if state is None:
        return "unknown/" + relation(teams, player, owner)
    since, _, last, alive = state
    owner = last if owner is None else owner
    return "/".join(["alive" if alive else "just died" if loop - since <= SOON else "dead", relation(teams, player, owner)]
                    + ["other owner"] * (last != owner))


def situation(row, teams, player, history, bits):
    """Describe the unit that one record names, apart from second positions."""
    if row["_eventid"] in TAGS:
        kind, name = TAGS[row["_eventid"]]
        return kind + "/" + life(teams, player, row[name], row["_gameloop"], history, bits)
    unit = unit_of(row)
    kind, owner = "order" if row["_eventid"] == 27 else "update", unit["m_snapshotControlPlayerId"]
    if unit["m_targetUnitFlags"] == UNSEEN:
        return "/".join([kind, "unseen" if unit["m_tag"] == 0 else "unseen with a tag", relation(teams, player, owner)])
    check(unit["m_targetUnitFlags"] == SEEN, "Another kind of target")
    return kind + "/" + life(teams, player, unit["m_tag"], row["_gameloop"], history, bits, owner)


def ordered(delta):
    """Are the groups listed by falling priority, then rising type number, and the units in the order of their groups?"""
    keys = [(-g["m_subgroupPriority"], g["m_unitLink"], -g["m_intraSubgroupPriority"]) for g in delta["m_addSubgroups"]]
    return keys == sorted(keys)


def groups_of(delta):
    """Split the added units by the groups they are listed in."""
    tags, parts = iter(delta["m_addUnitTags"]), []
    for group in delta["m_addSubgroups"]:
        parts.append([next(tags) for _ in range(group["m_count"])])
    check(next(tags, None) is None, "Units outside the groups")
    return parts


def inspect(game, tracker, slots, bits):
    """Count situations, type numbers and group orders of one recording."""
    history, teams = timeline(tracker), teams_of(tracker, slots)
    players = {e["m_userId"]: e["m_playerId"] for e in tracker if e["_eventid"] == 9}
    found, numbers, delays, groups, positions = Counter(), defaultdict(Counter), Counter(), Counter(), defaultdict(set)
    rows = [e for e in game if unit_of(e) or e["_eventid"] in TAGS and e[TAGS[e["_eventid"]][1]]]
    for e in rows:
        if unit_of(e):
            positions[e["_gameloop"], unit_of(e)["m_tag"]].add(tuple(unit_of(e)["m_snapshotPoint"][k] for k in AXES))
    for e in rows:
        player, unit = players.get(e["_userid"]["m_userId"]), unit_of(e)
        if player is None:
            found["sender without a player"] += 1
            continue
        kind = situation(e, teams, player, history, bits)
        several = unit is not None and unit["m_tag"] != 0 and len(positions[e["_gameloop"], unit["m_tag"]]) > 1
        found[kind + "/several positions" * several] += 1
        if unit is None:
            continue
        found["with a timer"] += unit["m_timer"] != 0
        if "/unseen" not in kind and "/unknown" not in kind:
            since, name, _, _ = at(history[divmod(unit["m_tag"], 1 << bits)], e["_gameloop"])
            numbers[name][unit["m_snapshotUnitLink"]] += "/dead" not in kind
            if "/just died" in kind:
                delays[e["_gameloop"] - since] += 1
    for e in game:
        if e["_eventid"] != 28:
            continue
        parts = groups_of(e["m_delta"])
        for group, tags in zip(e["m_delta"]["m_addSubgroups"], parts, strict=True):
            for tag in tags:
                numbers[at(history[divmod(tag, 1 << bits)], e["_gameloop"])[1]][group["m_unitLink"]] += 1
        if len(parts) > 1:
            groups["selections of several types"] += 1
            groups["groups by falling priority, then rising number"] += ordered(e["m_delta"])
            groups["units by tag within each group"] += all(part == sorted(part) for part in parts)
            groups["units by tag across groups"] += sorted(sum(parts, [])) == sum(parts, [])
    return found, {name: dict(v) for name, v in numbers.items()}, delays, groups


def heights(game, history, bits, plane):
    """Compare the recorded height of every living unit with the ground below it."""
    found = Counter()
    for e in game:
        unit = unit_of(e)
        states = history.get(divmod(unit["m_tag"], 1 << bits)) if unit and unit["m_tag"] else None
        state = at(states, e["_gameloop"]) if states else None
        if state is None or not state[3]:
            continue
        x, y, z = (unit["m_snapshotPoint"][k] for k in AXES)
        corners = vertices(plane, x, y)
        if corners is not None:
            gap = abs(z - blend(corners, x, y, LOWEST))
            found[("hero" if state[1].startswith("Hero") else "other unit") + "/" +
                  ("on the ground" if gap == 0 else "up to 1024 off" if gap <= 1024 else "more than 1024 off")] += 1
    return found


def read(job):
    from merc_laner_births_98858 import STOCK
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from opening_birth_wire import target_protocol
    from protocol_loader import load_protocol
    from terrain_floor_98858 import CURRENT_GRID, grid
    path, key, build, dragon_shire = job
    check(digest(Path(path).read_bytes()) == key, "Another recording")
    codec = load_protocol(41810) if build == 41810 else target_protocol()
    with closing(MPQArchive(Path(path))) as archive:
        game, tracker, setup, details = [read_member(archive, "replay." + name)
                                         for name in ("game.events", "tracker.events", "initData", "details")]
    slots = codec.decode_replay_initdata(setup)["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    game, tracker = list(codec.decode_replay_game_events(game)), list(codec.decode_replay_tracker_events(tracker))
    bits, ground = 18 if build == 41810 else 22, Counter()
    if codec.decode_replay_details(details)["m_cacheHandles"][-1][8:].hex() == STOCK:
        ground = heights(game, timeline(tracker), bits, grid(dragon_shire, 2228175, STOCK, CURRENT_GRID))
    return *inspect(game, tracker, slots, bits), ground


def summary(cases):
    """Add up the recordings. Every count comes with the number of recordings that contain it."""
    total, games, numbers, delays, groups = Counter(), Counter(), defaultdict(Counter), Counter(), Counter()
    ground, maps = Counter(), Counter()
    for found, links, gaps, order, height in cases:
        ground.update(height)
        maps.update(height.keys())
        total.update(found)
        games.update(k for k, v in found.items() if v)
        delays.update(gaps)
        groups.update(order)
        for name, seen in links.items():
            numbers[name].update(seen)
    return dict(recordings=len(cases), situations={k: [v, games[k]] for k, v in sorted(total.items()) if v},
                ticks_since_death={str(k): v for k, v in sorted(delays.items())}, selections=dict(sorted(groups.items())),
                heights={k: [v, maps[k]] for k, v in sorted(ground.items())},
                type_numbers={name: {str(k): v for k, v in sorted(seen.items()) if v}
                              for name, seen in sorted(numbers.items()) if any(seen.values())})


def measure(source, index, observations, controls, public, dragon_shire, workers):
    from command_descriptor_history_98858 import cases
    from reference_cohort_98858 import PINS, recordings
    jobs = [(str(path), key, 41810) for path, _, build, key, _, _ in cases(source, controls, public) if build == 41810]
    jobs += [(str(path), key, 98858) for _, key, path in recordings(index, observations)]
    check(len({key for _, key, _ in jobs}) == len(jobs), "Repeated recording")
    jobs = [(*job, dragon_shire) for job in jobs]
    with ProcessPoolExecutor(workers) as pool:
        found = list(pool.map(read, jobs))
    return dict(format="target-situations-v1", cohort_sha256=PINS[1], just_died_within=SOON,
                builds={str(b): summary([case for job, case in zip(jobs, found) if job[2] == b])
                        for b in (41810, 98858)})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "index", "observations", "controls", "public", "dragon_shire"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    print(json.dumps(measure(**vars(cli.parse_args())), indent=2, sort_keys=True))
