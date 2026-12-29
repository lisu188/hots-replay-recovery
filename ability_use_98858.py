"""Count which abilities players used, how they aimed them and which talents they had, in recordings of several builds.

An order names its ability by number, never by name. The recording does show the hero of the sender, the kind of target,
the flags and the talents chosen so far. `ability_numbers_98858.py` compares all this with the catalogs. In build 41810 an
active talent was an item, a unit of its own, so its uses are listed under the type of that unit.

Recordings of other builds are used for a second purpose: they show units and abilities that no recording of build 98858
contains. For these builds the module lists the numbers of three heroes' abilities and of a few unit types.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import check, digest
from match_selections import at, timeline
from target_situations_98858 import groups_of, unit_of

OLD, NEW = 41810, 98858
OTHER = {98348: 52, 97605: 1, 66488: 1, 59799: 1}  # recordings of other builds
HEROES = {"HeroAbathur", "HeroBarbarian", "HeroFaerieDragon"}  # whose abilities are looked up in other builds
NUMBERS = "unit-numbers-98858.json"
SETTING = 1 << 25  # set in every order of some players on recent builds
CLONE, SOON = "NovaHoloClone", 24  # ticks from an order to the clone that it creates, cloaked or not


def talent(e):
    """Return (player, talent) of a tracker record that reports a choice."""
    values = {x["m_key"]: x["m_value"] for x in e["m_intData"] + e["m_stringData"]}
    return values[b"PlayerID"], values[b"PurchaseName"].decode()


def inspect(game, tracker, bits):
    """Return {ability: (forms, uses followed by a clone, [(hero, talents before the first use)])} and the exact flags."""
    players = {e["m_userId"]: e["m_playerId"] for e in tracker if e["_eventid"] == 9}
    born, heroes, talents, clones = {}, {}, defaultdict(list), defaultdict(list)
    for e in tracker:
        if e["_eventid"] in (1, 6):
            name, owner = e["m_unitTypeName"].decode(), e["m_controlPlayerId"]
            born[e["m_unitTagIndex"] << bits | e["m_unitTagRecycle"]] = name
            if name.startswith("Hero"):
                heroes.setdefault(owner, name)
            if name.startswith(CLONE):
                clones[owner].append(e["_gameloop"])
        elif e.get("m_eventName") == b"TalentChosen":
            player, name = talent(e)
            talents[player].append((e["_gameloop"], name))
    forms, followed, users, flags = defaultdict(Counter), Counter(), defaultdict(dict), Counter()
    for e in game:
        if e["_eventid"] != 27 or e["m_abil"] is None:
            continue
        player, loop, (kind,) = players[e["_userid"]["m_userId"]], e["_gameloop"], e["m_data"]
        what = e["m_abil"]["m_abilLink"] if e["m_otherUnit"] is None else born[e["m_otherUnit"]]
        key = "%s/%d" % (what, e["m_abil"]["m_abilCmdIndex"])
        forms[key]["%s/%#x" % (kind, e["m_cmdFlags"] & ~SETTING)] += 1
        flags["%s/%#x" % (kind, e["m_cmdFlags"])] += 1
        followed[key] += any(0 <= born_at - loop <= SOON for born_at in clones[player])
        users[key].setdefault(player, (heroes[player], [name for since, name in talents[player] if since <= loop]))
    return {key: (seen, followed[key], list(users[key].values())) for key, seen in forms.items()}, flags


def types(game, tracker, bits, wanted):
    """Count the numbers under which units of some types are recorded."""
    history, found = timeline(tracker), defaultdict(Counter)
    for e in game:
        seen = [(unit_of(e)["m_snapshotUnitLink"], [unit_of(e)["m_tag"]])] if unit_of(e) else []
        if e["_eventid"] == 28:
            seen = zip([g["m_unitLink"] for g in e["m_delta"]["m_addSubgroups"]], groups_of(e["m_delta"]), strict=True)
        for number, tags in seen:
            for tag in tags:
                states = history.get(divmod(tag, 1 << bits))
                state = at(states, e["_gameloop"]) if states else None
                if state and state[3] and state[1] in wanted:
                    found[state[1]][number] += 1
    return found


def read(job):
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from opening_birth_wire import target_protocol
    from protocol_loader import load_protocol
    path, key, build, wanted = job
    check(digest(Path(path).read_bytes()) == key, "Another recording")
    with closing(MPQArchive(Path(path))) as archive:
        header = load_protocol(OLD).decode_replay_header(archive.header["user_data_header"]["content"])
        check(header["m_version"]["m_baseBuild"] == header["m_dataBuildNum"] == build, "Another build")
        codec = target_protocol() if build > 96477 else load_protocol(build)
        game = list(codec.decode_replay_game_events(read_member(archive, "replay.game.events")))
        tracker = list(codec.decode_replay_tracker_events(read_member(archive, "replay.tracker.events")))
    bits = 18 if build == OLD else 22
    return *inspect(game, tracker, bits), types(game, tracker, bits, wanted) if build in OTHER else {}


def summary(cases, heroes=None):
    """Add up the recordings of one build. Every count comes with the number of recordings that contain it."""
    forms, games, clones, users = defaultdict(Counter), defaultdict(Counter), Counter(), defaultdict(list)
    for found in cases:
        for key, (seen, followed, who) in found.items():
            if heroes is None or {hero for hero, _ in who} <= heroes:
                forms[key].update(seen)
                games[key].update(seen.keys())
                clones[key] += followed
                users[key] += who
    return {key: dict(forms={k: [n, games[key][k]] for k, n in sorted(seen.items())},
                      heroes=dict(sorted(Counter(hero for hero, _ in users[key]).items())),
                      talents=sorted(set.intersection(*(set(names) for _, names in users[key]))),
                      **{"followed_by_a_clone": clones[key]} if clones[key] else {})
            for key, seen in sorted(forms.items())}


def measure(source, index, observations, controls, public, others, workers):
    from command_descriptor_history_98858 import cases
    from reference_cohort_98858 import PINS, recordings
    derived = json.loads((observations/NUMBERS).read_bytes())["derived"]
    wanted = {name for found in filter(None, derived.values()) for name in (*found["before"], *found["after"])} | derived.keys()
    jobs = [(str(path), key, OLD, wanted) for path, _, build, key, _, _ in cases(source, controls, public) if build == OLD]
    jobs += [(str(path), key, NEW, wanted) for _, key, path in recordings(index, observations)]
    more = json.loads(others.read_bytes())
    check({int(build): len(paths) for build, paths in more.items()} == OTHER, "Other recordings of other builds")
    jobs += [(path, key, int(build), wanted) for build, paths in more.items() for key, path in paths.items()]
    check(len({job[1] for job in jobs}) == len(jobs), "Repeated recording")
    with ProcessPoolExecutor(workers) as pool:
        found = list(zip(jobs, pool.map(read, jobs)))
    of = {build: [case for job, case in found if job[2] == build] for build in (OLD, NEW, *OTHER)}
    flags, games, numbers = Counter(), Counter(), {}
    for _, seen, _ in of[NEW]:
        flags.update(seen)
        games.update(seen.keys())
    for build in OTHER:
        total = defaultdict(Counter)
        for _, _, seen in of[build]:
            for name, count in seen.items():
                total[name].update(count)
        numbers[str(build)] = {name: {str(k): n for k, n in sorted(count.items())} for name, count in sorted(total.items())}
    return dict(format="ability-use-v1", cohort_sha256=PINS[1], recordings={str(build): len(cases) for build, cases in of.items()},
                other_recordings_sha256=digest(json.dumps(sorted(key for paths in more.values() for key in paths)).encode()),
                flags={k: [n, games[k]] for k, n in sorted(flags.items())}, unit_types=numbers,
                abilities={str(build): summary([case[0] for case in cases], HEROES if build in OTHER else None)
                           for build, cases in of.items()})


def lines(value, depth):
    """Write nested dictionaries with one entry per line down to the given depth."""
    if depth == 0 or not isinstance(value, dict) or not value:
        return json.dumps(value, sort_keys=True)
    return "{\n" + ",\n".join(json.dumps(k) + ": " + lines(v, depth - 1) for k, v in sorted(value.items())) + "\n}"


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "index", "observations", "controls", "public", "others"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    print(lines(measure(**vars(cli.parse_args())), 3))
