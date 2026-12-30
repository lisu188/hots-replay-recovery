"""Build the separate 98858 TEN locust variant from the two-hero map with StormLib."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import inventory
from build_ten_bomb_map_98858 import STORM
from build_ten_hero_map_98858 import ABILITY, BEHAVIOR, EFFECT, FOLDER, HERO, append
from literal_inputs_98785 import check, digest, pinned
from native_controls_98858 import ROOT
from runtime_catalog_probe import Storm
from ten_locust_data_98858 import (CELLS, EFFECTS, HEAL, SPECIAL, SWARM, TIMER, inspect)

UNIT = FOLDER+"UnitData.xml"
PARENT = (2246996, "bff17b362c715c4fc406f125661083190e8d51b3335df27aaf8d30ea9aa1804e")
TERMS = (1642, "6e224eb7c3554c2f02455aceb7e990aa7f8d79355314e334c95c18a8fba85ce9")
TRACE = (1460, "21bdfaffafa4397aa4d779172cfa71a7bcd1c8ed66099c7938db50cdbb013bcc")


def patches(files):
    hero = ET.Element("CHero", id="Abathur")
    for slot, (tier, column, _, name) in CELLS.items():
        ET.SubElement(hero, "TalentTreeArray", index=str(slot), Talent=name, Tier=str(tier), Column=str(column))
    brood = ET.Element("CAbilEffectTarget", id=SWARM)
    ET.SubElement(ET.SubElement(brood, "Cost"), "Cooldown", TimeUse="45")
    timer = ET.Element("CBehaviorBuff", id=TIMER)
    ET.SubElement(timer, "Duration", value="25")
    units = [ET.Element("CUnit", id=k) for k in ("AbathurLocust", SPECIAL)]
    for unit in units:
        ET.SubElement(unit, "LifeRegenRate", value="0")
    effects = [ET.Element("CEffectDamage", id=k) for k in EFFECTS]
    for event in effects:
        ET.SubElement(event, "LeechFraction", index="Life", value="0")
    cure = ET.Element("CEffectCreateHealer", id=HEAL)
    ET.SubElement(cure, "RechargeVitalFraction", value="0")
    return {k: append(files[k], values) for k, values in ((HERO, [hero]), (ABILITY, [brood]),
            (BEHAVIOR, [timer]), (UNIT, units), (EFFECT, effects+[cure]))}


def produce(parent, expected, output, stormlib, transform):
    """Write a new file, verify every member, and preserve the original."""
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    original = pinned(parent, *expected)
    pinned(stormlib, *STORM)
    engine = Storm(str(stormlib.resolve()))
    before, initial = inventory(parent, engine)
    check(len(before) == 73, "Unexpected input inventory")
    changed = transform(before.copy())
    check(changed and all(before[k] != v for k, v in changed.items()), "Missing or redundant change")
    with TemporaryDirectory(dir=output.parent) as temp:
        result = Path(temp)/"candidate.s2ma"
        result.write_bytes(original)
        engine.replace(result, changed)
        after, final = inventory(result, engine)
        check(after == {**before, **changed} and original == parent.read_bytes(), "Unexpected member mutation")
        image = result.read_bytes()
        os.link(result, output)
    return dict(source_map=expected[1], build=98858, root=ROOT, candidate_bytes=len(image),
                candidate_sha256=digest(image), before_checks=initial, after_checks=final,
                changed={k: dict(before=digest(before[k]), after=digest(v)) for k, v in changed.items()},
                unchanged_members=len(before)-len(changed), conditional=True, target_sync_values=0,
                simulation_verified=False, native_playback_verified=False)


def checked_report(path, pin):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check((len(raw), digest(raw)) == pin, "Unexpected evidence")
    return json.loads(raw)


def build(parent, roster, archive, texts, data, trace, output, stormlib):
    check(checked_report(data, TERMS) == inspect(roster, archive, texts), "Changed stock comparison")
    study = checked_report(trace, TRACE)
    check(study["core_loss"] == 19521 and study["evolution_handoffs"] == 6 and
          study["recorder_frames_checked"] == 14 and study["schedules"]["nest_counts"] == [4, 4, 4, 1],
          "Different source series")
    result = produce(parent, PARENT, output, stormlib, patches)
    return dict(result, format="ten-locust-map-v1", source_trace=TRACE[1], catalog_evidence=TERMS[1],
                new_catalog_ids=0, changed_talent_positions=3, normal_and_bombard_timer_seconds=25,
                brood_cooldown=45, health_and_damage_restored=False, outcome_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "roster", "archive", "texts", "data", "trace", "output", "stormlib"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
