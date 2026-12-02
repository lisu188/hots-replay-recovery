"""Verify all seven of TEN Nova's original selections and the corresponding physical tracker awards."""

import argparse
import json
from pathlib import Path

from build_extended_spikes_map import HISTORICAL, require
from initial_talent_tracker import compare, history, load_case, stat
from literal_inputs_98785 import pinned
from predict_camp_captures import SOURCE
from repair_r8_command_sequences import encode_physical, iter_frames


def verify(source, historical):
    pinned(source, 635140, SOURCE)
    historical_heroes = json.loads(pinned(historical, 417280, HISTORICAL))
    nova, = [h for h in historical_heroes if h["id"] == "Nova"]
    tiers = sorted((int(level), choices) for level, choices in nova["talents"].items())
    catalog = [(level, c) for level, choices in tiers for c in choices]
    protocol, game, tracker_data, tracker = load_case(source, SOURCE, 41810)
    setup, heroes, levels = history(tracker)
    player, = [p for p, (_, hero) in heroes.items() if hero == "HeroNova"]
    choices, awards = [], []
    previous_choices = set()
    for ordinal, (event, prior, physical) in enumerate(iter_frames(protocol, game)):
        uid = event["_userid"]["m_userId"]
        if event["_eventid"] != 110 or uid not in setup or setup[uid][1] != player:
            continue
        selector = event["m_index"]
        tick = event["_gameloop"]
        level, item = catalog[selector]
        required = item.get("prerequisite")
        require(level == tiers[len(choices)][0] and
                level <= max(v for t, v in levels[player] if t <= tick) and
                (required is None or required in previous_choices), "Source level or prerequisite differs")
        require(encode_physical(protocol, event, prior) == physical, "Source input differs from its physical frame")
        awards.append(stat(tick+1, player, item["id"]))
        choices.append(dict(ordinal=ordinal, loop=tick, index=selector, tier_level=level, talent=item["id"],
                            requires=required))
        previous_choices.add(item["id"])
    require(len(choices) == 7, "Missing Nova choices")
    for choice, idx in zip(choices, compare(awards, tracker, tracker_data, protocol), strict=True):
        choice["award_ordinal"] = idx
        choice["award_loop"] = choice["loop"] + 1
    require(choices[3]["talent"] == choices[6]["requires"] == "NovaHeroicAbilityTripleTap" and
            choices[6]["talent"] == "NovaMasteryFastReload", "Unexpected TEN heroic pair")
    return dict(source_build=41810, source_sha256=SOURCE, source_choices=choices)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("historical", type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
