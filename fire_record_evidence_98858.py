"""Measure what an old fire record means and which full orders current recordings contain.

Three independent parts feed one receipt:
1. Blizzard's published StarCraft II protocol names manager states 0, 1 and 2.
2. In build 41810 recordings, abilities that create a unit are learned from full orders only. The test then asks
   whether fire records create the unit of the last recorded ability, and whether they ever create one after another.
3. Every full order in the build 98858 recordings is counted by flags, ability, command index and target kind.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import re

from literal_inputs_98785 import SOURCE, check, digest

# Blizzard/s2protocol at commit 45b18b873be0e1c7b5a1b72578f7cabdac0f0dbd, the build nearest to April 2016 with typed names.
DEFINITION = dict(repository="https://github.com/Blizzard/s2protocol",
                  commit="45b18b873be0e1c7b5a1b72578f7cabdac0f0dbd", path="json/protocol51702.json",
                  sha256="4c04d34d103b4e82280694ba3571b68d140181db0820c4a295fc82c7932a0758")
STATES = {"e_fireDone": 0, "e_fireOnce": 1, "e_fireMany": 2}
MIN_ORDERS, SHARE = 10, 0.95  # a unit type belongs to an ability after 10 full orders and 95% of its matches
CELL = 4096


def manager_states(raw):
    """Read the enum members of NNet.Game.ECommandManagerState. The published file is not strict JSON."""
    text = raw.decode("utf-8")
    start = text.index('"fullname": "NNet.Game.ECommandManagerState",')
    block = text[start:text.index('"name": "SCommandManagerStateEvent"', start)]
    found = re.findall(r'"fullname": "NNet\.Game\.ECommandManagerState\.(\w+)",\s*'
                       r'"value": \{ "type": "IntLiteral", "value": "(\d+)" \}', block)
    return {name: int(value) for name, value in found}


def text_name(value):
    return value.decode("utf-8") if isinstance(value, bytes) else value


def old_recording(job):
    """List point commands of one 41810 recording with the unit types born at the target on the same loop."""
    from mpq_reader import MPQArchive
    from protocol_loader import load_protocol
    path, key, member = job
    check(digest(Path(path).read_bytes()) == key, "Historical recording differs")
    p = load_protocol(41810)
    with closing(MPQArchive(Path(path))) as archive:
        game, tracker = archive.read_file("replay.game.events"), archive.read_file("replay.tracker.events")
    check(digest(game) == member, "Historical game member differs")
    users, births = {}, defaultdict(set)
    for e in p.decode_replay_tracker_events(tracker):
        if e["_eventid"] == 9:
            users[e["m_playerId"]] = e["m_userId"]
        elif e["_eventid"] == 1 and e["_gameloop"] and users.get(e["m_controlPlayerId"]) is not None:
            births[users[e["m_controlPlayerId"]], e["_gameloop"], e["m_x"], e["m_y"]].add(text_name(e["m_unitTypeName"]))
    rows, last, moved = [], {}, {}
    for e in p.decode_replay_game_events(game):
        user, kind, loop = e["_userid"]["m_userId"], e["_eventid"], e["_gameloop"]
        if kind == 27:
            last[user], point = e, e["m_data"].get("TargetPoint")
        elif kind == 104 and e["m_sequence"] is not None:
            moved[user] = e
            continue
        elif kind == 103 and e["m_state"]:
            update, point = moved.pop(user, None), None
            if update is not None and update["m_sequence"] == e["m_sequence"] and update["_gameloop"] == loop:
                point = update["m_target"]
        else:
            continue
        if point is None or user not in last:
            continue
        ability = last[user]["m_abil"]
        types = births.get((user, loop, point["x"] // CELL, point["y"] // CELL), ())
        rows.append((kind == 27, None if ability is None else ability["m_abilLink"], sorted(types)))
    return rows


def summons(recordings):
    by_type = defaultdict(Counter)
    for rows in recordings:
        for full, link, types in rows:
            if full:
                for name in types:
                    by_type[name][link] += 1
    ability = {}
    for name, links in by_type.items():
        link, n = links.most_common(1)[0]
        if link is not None and n >= MIN_ORDERS and n >= SHARE * sum(links.values()):
            ability[name] = link
    creators = set(ability.values())
    counts, games, orders, creating = Counter(), set(), 0, 0
    for number, rows in enumerate(recordings):
        for full, link, types in rows:
            made = {ability[name] for name in types if name in ability}
            if full:
                orders += link in creators
                creating += link in made
                continue
            group = "after_a_creating_ability" if link in creators else "after_another_ability"
            result = "created_its_unit" if link in made else "created_another_unit" if made else "no_unit"
            counts[group + "/" + result] += 1
            if link in made:
                games.add(number)
    return dict(recordings=len(recordings), creating_abilities=len(creators), unit_types=len(ability),
                full_orders_of_creating_abilities=orders, full_orders_that_created_their_unit=creating,
                fire_records=dict(sorted(counts.items())), recordings_with_a_match=len(games))


def current_recording(job):
    """Count the full orders of one 98858 recording by their complete shape."""
    from fire_records_98858 import shape
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from opening_birth_wire import target_protocol
    path, key = job
    check(digest(Path(path).read_bytes()) == key, "Current recording differs")
    p = target_protocol()
    with closing(MPQArchive(Path(path))) as archive:
        header = p.decode_replay_header(archive.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (98858,) * 3, "Wrong current build")
        raw = read_member(archive, "replay.game.events")
    orders, states = Counter(), Counter()
    for e in p.decode_replay_game_events(raw):
        if e["_eventid"] == 27:
            orders[shape(e)] += 1
        elif e["_eventid"] == 103:
            states[e["m_state"]] += 1
    return orders, states


def accepted_forms(source, base):
    """Return flags/link/index of every order that the accepted parent contains."""
    from fire_records_98858 import read_parent, shape
    from opening_birth_wire import target_protocol
    parent, _, _ = read_parent(base.read_bytes(), source, target_protocol())
    return {shape(row).rsplit("/", 1)[0] for row in parent.values() if row["_eventid"] == 27}


def measure(source, base, definition, controls, public, current, root, workers):
    from command_descriptor_history_98858 import cases
    raw = definition.read_bytes()
    check(digest(raw) == DEFINITION["sha256"], "Different published definition")
    names = manager_states(raw)
    check(names == STATES, "Published states differ")
    old = [(str(path), key, member) for path, _, build, key, member, _ in cases(source, controls, public) if build == 41810]
    jobs = [(str(root / Path(paths[0].replace("\\", "/"))), key)
            for key, paths in sorted(json.loads(current.read_bytes()).items())]
    check(old[0][1] == SOURCE and len({key for _, key, _ in old}) == len(old) and len({k for _, k in jobs}) == len(jobs),
          "Repeated recording")
    with ProcessPoolExecutor(workers) as pool:
        historical = list(pool.map(old_recording, old))
        modern = list(pool.map(current_recording, jobs))
    forms, orders, seen, states = accepted_forms(source, base), Counter(), Counter(), Counter()
    for counts, manager in modern:
        orders += counts
        seen.update(counts.keys())
        states += manager
    return dict(
        format="fire-record-evidence-v1", build=98858, definition=dict(DEFINITION, states=names),
        summons=summons(historical), summons_without_ten=summons(historical[1:]),
        current=dict(recordings=len(jobs), recordings_sha256=digest(json.dumps([k for _, k in jobs]).encode()),
                     full_orders=sum(orders.values()), manager_states={str(k): n for k, n in sorted(states.items())}),
        order_shapes={k: dict(orders=orders[k], recordings=seen[k]) for k in sorted(orders) if k.rsplit("/", 1)[0] in forms})


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "base", "definition", "controls", "public", "current", "root"):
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
