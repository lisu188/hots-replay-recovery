"""Show that Kael'thas players of build 41810 had endless Living Bombs once they had died with their trait active.

The trait Verdant Spheres makes the next Living Bomb free of mana and cooldown. In build 41810 a player who died while the
trait was active kept this effect: https://www.tentonhammer.com/news/heroes-of-the-storm-kael-thas-disabled-in-hero-league
The module compares recordings of that build with recordings of the next one, 42178.
"""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import check, digest

BUILDS = (41810, 42178)
HERO, BOMB, TRAIT = b"HeroKaelthas", 572, 577  # ability numbers of both builds
COOLDOWN, SOON = 160, 80  # ticks: the ten seconds between two Living Bombs, and five seconds


def orders(game, user):
    """Yield (tick, ability, target) of every order of a user. A record 103 with state 1 or 2 repeats the last order."""
    ability = unit = None
    for e in game:
        if e["_userid"]["m_userId"] != user or e["_eventid"] not in (27, 103, 104, 105):
            continue
        if e["_eventid"] == 27:
            ability, unit = e["m_abil"] and e["m_abil"]["m_abilLink"], e["m_data"].get("TargetUnit", {}).get("m_tag")
        elif e["_eventid"] != 103:  # the target of the repeated order that follows
            unit = e["m_target"]["m_tag"] if e["_eventid"] == 105 else None
            continue
        elif not e["m_state"]:
            continue
        yield e["_gameloop"], ability, unit


def inspect(game, tracker):
    """Describe how each Kael'thas player used the trait and Living Bomb."""
    users = {e["m_playerId"]: e["m_userId"] for e in tracker if e["_eventid"] == 9}
    heroes, deaths = {}, {}
    for e in tracker:
        if e["_eventid"] in (1, 2):
            tag = e["m_unitTagIndex"] << 18 | e["m_unitTagRecycle"]
            if e["_eventid"] == 2:
                deaths.setdefault(tag, []).append(e["_gameloop"])
            elif e["m_unitTypeName"] == HERO and e["m_controlPlayerId"] in users:
                heroes[e["m_controlPlayerId"]] = tag
    for player, hero in sorted(heroes.items()):
        given = list(orders(game, users[player]))
        pressed = [loop for loop, ability, _ in given if ability == TRAIT]
        bombs = [(loop, unit) for loop, ability, unit in given if ability == BOMB]
        died = next((loop for loop in deaths.get(hero, []) if pressed and loop >= pressed[0]), None)
        first = {unit: loop for loop, unit in reversed(bombs) if unit}
        possible, ready = 0, 0
        for loop, _ in bombs:
            if loop >= ready:
                possible, ready = possible + 1, loop + COOLDOWN
        yield dict(player=player, trait_orders=len(pressed), first_trait_order=pressed[0] if pressed else None, next_death=died,
                   living_bomb_orders=len(bombs), possible_with_cooldown=possible, after_that_death=sum(died is not None and loop >= died for loop, _ in bombs),
                   units=len(first), units_dead_within_5_seconds=sum(any(0 <= end - loop <= SOON for end in deaths.get(unit, []))
                                                                     for unit, loop in first.items()),
                   most_units_within_10_seconds=max((len({unit for later, unit in bombs[i:] if unit and later < loop + COOLDOWN})
                                                     for i, (loop, _) in enumerate(bombs)), default=0))


def measure(source, controls, public):
    from command_descriptor_history_98858 import cases
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from protocol_loader import load_protocol
    count, found = dict.fromkeys(BUILDS, 0), {build: [] for build in BUILDS}
    for path, name, build, key, _, _ in cases(source, controls, public):
        if build not in found:
            continue
        check(digest(Path(path).read_bytes()) == key, "Another recording")
        with closing(MPQArchive(Path(path))) as archive:
            game = list(load_protocol(build).decode_replay_game_events(read_member(archive, "replay.game.events")))
            tracker = list(load_protocol(build).decode_replay_tracker_events(read_member(archive, "replay.tracker.events")))
        count[build] += 1
        found[build] += [dict(row, recording="TEN" if name == "TEN" else "other") for row in inspect(game, tracker)]
    return dict(format="living-bomb-bug-v1", recordings=count, players=found)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "controls", "public"):
        cli.add_argument(name, type=Path)
    print(json.dumps(measure(**vars(cli.parse_args())), indent=1, sort_keys=True))
