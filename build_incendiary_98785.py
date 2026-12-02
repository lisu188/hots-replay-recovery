"""Rebuild the original Incendiary Elixir purchase and direct-hit damage on the 98785 custom map."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import TALENTS, digest, inventory
from build_extended_spikes_map import HISTORICAL, one, pinned, require
from build_greymane_talent_map import EFFECTS
from runtime_catalog_probe import Storm


PARENT = "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2"
GENN = "9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df"
COMMON = "c248a15bcc5c6587a9dc8451bc9eebe754829e7a29518848987e5ef74df98160"
Q = "GreymaneGilneanCocktail"
T = Q + "IncendiaryElixir"
DAMAGE = Q + "Damage"
VALIDATOR = T + "HasTalent"


def plan(historical, stock, effects):
    hero, = [h for h in json.loads(pinned(historical, HISTORICAL)) if h["id"] == "Greymane"]
    old = hero["talents"]["7"][1]
    require(old["id"] == T and old["description"] ==
            "Gilnean Cocktail deals 200% more damage to the enemy it impacts and explodes even if it misses.",
            "Different historical talent")
    root = ET.fromstring(pinned(stock, GENN))
    shared = ET.fromstring(pinned(effects, COMMON))
    for label, parent in (("StormSpell", "StormDamage"), ("StormDamage", None)):
        base = one(shared, f"CEffectDamage[@id='{label}']")
        require(base.get("parent") == parent and not base.findall("MultiplicativeModifierArray"),
                "Unassessed inherited damage multiplier")
    damage = one(root, f"CEffectDamage[@id='{DAMAGE}']")
    require(damage.get("parent") == "StormSpell" and len(damage) == 1 and
            one(damage, "Amount").get("value") == "55", "Changed stock direct damage")
    example = one(root, "CEffectDamage[@id='GreymaneRazorSwipeDamage']/MultiplicativeModifierArray")
    require(example.attrib == dict(index="ToothAndClaw", Validator="GreymaneHasToothAndClaw", Modifier="1"),
            "Different native damage multiplier example")
    for name, talent in ((VALIDATOR, T), ("GreymaneHasToothAndClaw", "GreymaneToothAndClaw")):
        gate = one(root, f"CValidatorPlayerTalent[@id='{name}']")
        require(one(gate, "WhichPlayer").get("Value") == "Caster" and one(gate, "Find").get("value") == "1"
                and one(gate, "Value").get("value") == talent and len(gate) == 3, "Changed caster talent gate")
    tree = one(root, "CHero[@id='Greymane']").findall("TalentTreeArray")
    ix, = [i for i, n in enumerate(tree) if n.get("Talent") == T]
    require(tree[ix].attrib == dict(Talent=T, Tier="3", Column="2"), "Different target acquisition")
    talent = one(root, f"CTalent[@id='{T}']")
    require(one(talent, "RankArray/BehaviorArray").get("value") == T + "QuestToken" and
            one(talent, "QuestData").attrib == dict(StackBehavior=T+"QuestToken", TargetCount="15"),
            "Unexpected stock rank or quest")
    mods = [{c.tag: c.get("value") for c in m} for m in one(talent, "AbilityModificationArray").findall("Modifications")]
    require([(r["Entry"], r["Field"], r.get("Value")) for r in mods] == [
        (T+"QuestIncrement", "Chance", "1.000000"), (Q, "Cost[0].Cooldown.TimeUse", "-2.000000"),
        (Q+"SpreadDamage", "AmountArray", None)], "Different stock purchase effects")
    increment = one(root, f"CEffectModifyTokenCount[@id='{T}QuestIncrement']")
    require(one(increment, "Chance").get("value") == "0" and
            one(increment, "ValidatorArray").get("value") == "TargetIsHero", "Changed default quest gate")
    scan = one(root, f"CEffectEnumArea[@id='{Q}PersistentScan']")
    require(one(scan, "AreaArray").get("MaxCount") == "1" and one(scan, "AreaArray").get("Effect") == Q+"ImpactSetPersistent"
            and "Hero" not in one(scan, "SearchFilters").get("value").split(";")[1].split(","), "Changed hit selection")
    hit = one(root, f"CEffectCreatePersistent[@id='{Q}ImpactSetPersistent']")
    require([n.get("value") for n in hit.findall("PeriodicEffectArray")].count(DAMAGE) == 1, "Changed direct-hit effect")
    cone = one(root, f"CEffectEnumArea[@id='{Q}SpreadSearchArea']")
    require(one(cone, "ExcludeArray").attrib == dict(Effect=Q+"ImpactSetPersistent", Value="Target"),
            "Different primary target exclusion")
    return ix


def serialize(node):
    return ET.tostring(node, encoding="us-ascii")


def replacement(files):
    target_ids = {T, VALIDATOR, T+"QuestIncrement", "StormSpell", "StormDamage"}
    for member, raw in files.items():
        if member.lower().startswith("base.stormdata\\gamedata\\") and member.lower().endswith(".xml"):
            for record in ET.fromstring(raw):
                require(record.get("id") not in target_ids, "Parent already overrides a talent prerequisite")
                if record.get("id") == DAMAGE:
                    require(member == EFFECTS and record.tag == "CEffectDamage", "Unexpected direct-hit override")
    damage = one(ET.fromstring(files[EFFECTS]), f"CEffectDamage[@id='{DAMAGE}']")
    damage.tail = None
    old = serialize(damage)
    require(len(damage) == 1 and one(damage, "Amount").attrib == {"value": "59"} and
            files[EFFECTS].count(old) == 1, "Unexpected parent direct-hit damage")
    ET.SubElement(damage, "MultiplicativeModifierArray", index="IncendiaryElixir", Validator=VALIDATOR, Modifier="2")
    talent = ET.Element("CTalent", id=T)
    rank = ET.SubElement(talent, "RankArray", index="0")
    ET.SubElement(rank, "BehaviorArray", index="0", removed="1")
    ET.SubElement(talent, "AbilityModificationArray", index="0", removed="1")
    ET.SubElement(talent, "QuestData", StackBehavior="", TargetCount="0")
    require(files[TALENTS].count(b"</Catalog>") == 1, "Unexpected talent catalog ending")
    return {EFFECTS: files[EFFECTS].replace(old, serialize(damage)),
            TALENTS: files[TALENTS].replace(b"</Catalog>", serialize(talent)+b"\r\n</Catalog>")}


def build(parent, historical, stock, effects, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    original = pinned(parent, PARENT)
    ix = plan(historical, stock, effects)
    storm = Storm(stormlib)
    before, left = inventory(parent, storm)
    edits = replacement(before)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"incendiary.s2ma"
        candidate.write_bytes(original)
        storm.replace(candidate, edits)
        after, right = inventory(candidate, storm)
        require(after == {**before, **edits} and parent.read_bytes() == original, "Unaccounted change")
        image = candidate.read_bytes()
        os.link(candidate, output)
    return dict(target_build=98785, parent_sha256=PARENT, candidate_sha256=digest(image), candidate_bytes=len(image),
                historical_catalog_sha256=HISTORICAL, stock_greymane_sha256=GENN, stock_effects_sha256=COMMON,
                target_tree_index=ix, caster_talent=T, primary_base=59, direct_bonus_fraction=2, spread_base=177,
                changed_members={n: {"before":digest(before[n]), "after":digest(after[n])} for n in sorted(edits)},
                unchanged_members=len(before)-2, parent_checks=left, candidate_checks=right,
                miss_reconstructed=False, playback_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("parent", "historical", "stock", "effects", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--stormlib")
    print(json.dumps(build(**vars(parser.parse_args())), indent=2))
