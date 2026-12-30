"""Apply the TEN Sonya and Anub'arak changes on a separate copy of the cost map."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import inventory
from build_ten_bomb_map_98858 import STORM
from literal_inputs_98785 import check, digest, pinned
from native_controls_98858 import ROOT
from runtime_catalog_probe import Storm
from ten_hero_effects_98858 import (ANUB, APPLY, CHARGE, DELTA, EPIC, FINAL, FOLLOW, MYSTIC,
                                     PAIN, RAGE, SONYA, SPEAR, STEEL, UNDER, inspect)

PARENT = (2242323, "5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e")
EVIDENCE = (3542, "3dc961a1d5dd7a165258d4dbee5db70555c1b1349354b27b795c2f1a0a226ba6")
FOLDER = "Base.StormData\\GameData\\"
HERO, ABILITY, EFFECT, TALENT, BEHAVIOR = [FOLDER+s+"Data.xml" for s in ("Hero", "Abil", "Effect", "Talent", "Behavior")]
END = b"</Catalog>\r\n"


def append(xml, rows):
    check(xml.endswith(END) and xml.count(END) == 1, "Different catalog layout")
    defined = {(n.tag, n.get("id")) for n in ET.fromstring(xml)}
    check(len(rows) == len({(n.tag, n.get("id")) for n in rows} - defined), "Duplicate override")
    data = b"".join(ET.tostring(n, encoding="us-ascii")+b"\r\n" for n in rows)
    result = xml[:-len(END)]+data+END
    check(len(ET.fromstring(result)) == len(ET.fromstring(xml))+len(rows), "Invalid overlay")
    return result


def two_positions(xml):
    """Replace one unchosen cell on each tree. Keep every other position and prerequisite intact."""
    before = ET.fromstring(xml)
    check(before.findall("CHero/TalentTierArray") == [], "New level schedule")
    sonya, anub = [before.findall(f"CHero[@id='{key}']") for key in (SONYA, ANUB)]
    check(len(sonya) == len(anub) == 1, "Missing or duplicate hero")
    rows = sonya[0].findall("TalentTreeArray[@index='9']")
    check(len(rows) == 1 and rows[0].attrib == dict(index="9", Talent=DELTA[SONYA][3], Tier="3", Column="3")
          and not len(rows[0]) and not anub[0].findall("TalentTreeArray[@index='11']"), "Tree position changed")
    old = b'TalentTreeArray index="9" Talent="BarbarianBattleRage" Tier="3" Column="3"'
    check(xml.count(old) == 1 and xml.count(b'<CHero id="Anubarak">') == 1, "Other tree bytes")
    result = xml.replace(old, old.replace(b"BarbarianBattleRage", FOLLOW.encode()))
    pos = result.index(b"</CHero>", result.index(b'<CHero id="Anubarak">'))
    row = ET.Element("TalentTreeArray", index="11", Talent=RAGE, Tier="5", Column="1")
    return result[:pos] + ET.tostring(row, encoding="us-ascii") + result[pos:]


def flat_cooldown(array, slot, ability, seconds):
    mod = ET.SubElement(array, "Modifications", index=str(slot))
    for k, v in (("Type", "FlatModification"), ("Entry", ability),
                 ("Field", "Cost[0].Cooldown.TimeUse"), ("Value", f"-{seconds}.000000")):
        ET.SubElement(mod, k, value=v)


def patch(members):
    """Retain the original identifiers and replace fields on existing rows only."""
    hero = two_positions(members[HERO])

    ability = ET.Element("CAbilEffectTarget", id=CHARGE)
    ET.SubElement(ET.SubElement(ability, "Cost"), "Cooldown", TimeUse="16")

    under = ET.Element("CTalent", id=UNDER)
    flat_cooldown(ET.SubElement(under, "AbilityModificationArray", index="0"), 4, CHARGE, 2)
    epic = ET.Element("CTalent", id=EPIC)
    changes = ET.SubElement(epic, "AbilityModificationArray", index="0")
    for idx, val in enumerate(("1.850000", "0.000000", "0.850000")):
        ET.SubElement(ET.SubElement(changes, "Modifications", index=str(idx)), "Value", value=val)
    spear = ET.Element("CTalent", id=MYSTIC)
    flat_cooldown(ET.SubElement(spear, "AbilityModificationArray", index="0", ModifyAbil=SPEAR), 0, SPEAR, 4)

    finish = ET.Element("CEffectSet", id=FINAL)
    ET.SubElement(finish, "EffectArray", index="1", value=APPLY)
    miss = ET.Element("CEffectModifyUnit", id=SPEAR+"MysticalSpearTalentModifyCooldown")
    ET.SubElement(miss, "Cost", index="0", CooldownTimeUse="0")
    impact = ET.Element("CEffectDamage", id=CHARGE+"Damage")
    ET.SubElement(impact, "Amount", value="107")
    ET.SubElement(impact, "MultiplicativeModifierArray", index="Underking", Validator="AnubarakHas"+EPIC,
                  Modifier="0.85")
    slow = ET.Element("CEffectApplyBehavior", id=CHARGE+"ApplySlowBehavior")
    ET.SubElement(slow, "Chance", value="0")
    hurt = ET.Element("CEffectDamage", id="AnubarakLocustSwarmMasteryDamage")
    ET.SubElement(hurt, "Amount", value="153")
    heal = ET.Element("CEffectCreateHealer", id="AnubarakLocustSwarmMasteryCreateHealer")
    ET.SubElement(heal, "RechargeVitalRate", value="37")

    shield = ET.Element("CBehaviorBuff", id=STEEL)
    ET.SubElement(shield, "Duration", value="5")
    ET.SubElement(ET.SubElement(shield, "DamageResponse"), "ModifyLimitVitalMaxFractionArray",
                  index="Life", value="0.30")
    resistance = ET.Element("CBehaviorBuff", id=PAIN)
    ET.SubElement(ET.SubElement(resistance, "ArmorModification"), "AllArmorBonus", value="75")
    return {HERO: hero, ABILITY: append(members[ABILITY], [ability]),
            TALENT: append(members[TALENT], [under, epic, spear]),
            EFFECT: append(members[EFFECT], [finish, miss, impact, slow, hurt, heal]),
            BEHAVIOR: append(members[BEHAVIOR], [shield, resistance])}

def build(parent, roster, archive, texts, script, evidence, output, stormlib):
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    original = pinned(parent, *PARENT)
    confirmed = inspect(roster, archive, texts, script)
    receipt = evidence.read_bytes().replace(b"\r\n", b"\n")
    check((len(receipt), digest(receipt)) == EVIDENCE and json.loads(receipt) == confirmed,
          "The effect comparison has changed")
    pinned(stormlib, *STORM)
    engine = Storm(str(stormlib.resolve()))
    before, initial = inventory(parent, engine)
    check(len(before) == 73, "Unexpected number of members")
    changed = patch(before)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp)/"candidate.s2ma"
        result.write_bytes(original)
        engine.replace(result, changed)
        after, final = inventory(result, engine)
        check(after == {**before, **changed} and parent.read_bytes() == original and
              all(changed[k] != before[k] for k in changed), "Unexpected map changes")
        data = result.read_bytes()
        os.link(result, output)
    return dict(format="ten-two-hero-map-v1", source_map=PARENT[1], build=98858, root=ROOT, effects=EVIDENCE[1],
                candidate_bytes=len(data), candidate_sha256=digest(data), changed={
                    k: dict(before=digest(before[k]), after=digest(v)) for k, v in changed.items()},
                tree_slots={k: list(v) for k, v in DELTA.items()}, unchanged_members=len(before)-len(changed),
                before_checks=initial, after_checks=final, added_catalog_ids=0, conditional=True,
                damage_order_verified=False, armor_interactions_verified=False, simulation_verified=False,
                target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "roster", "archive", "texts", "script", "evidence", "output", "stormlib"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
