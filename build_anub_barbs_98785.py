"""Restore the documented Bed of Barbs base damage and its historical talent choice."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, one, pinned, require
from build_greymane_talent_map import EFFECTS
from runtime_catalog_probe import Storm


PARENT = "d05bf75cc5f3d636b3c25929f749a6e4375fa374c07743d54f567dc9d3cfa942"
STOCK = "dc93090a22364084ffdbdfe1186af51efa5bca6fa0bec9ee6b98705a753acd9f"
BARBS = "AnubarakMasteryBedOfBarbs"
UNDER = "AnubarakMasteryUnderkingBurrowCharge"
LEECH = "AnubarakMasteryLeechingScarabs"
SPIKES = "AnubarakMasteryExtendedSpikesImpale"
EFFECT = "AnubarakImpaleBedOfBarbs"
DAMAGE = EFFECT + "PeriodicDamage"
SLOW = EFFECT + "Slow"
MOVES = ((3, BARBS, 2, 1, 3, 3), (5, UNDER, 2, 3, 2, 1), (8, LEECH, 3, 3, 3, 4))


def plan(historical, stock):
    hero, = [h for h in json.loads(pinned(historical, HISTORICAL)) if h["id"] == "Anubarak"]
    root = ET.fromstring(pinned(stock, STOCK))
    owner = one(root, "CHero[@id='Anubarak']")
    rows = owner.findall("TalentTreeArray")
    require(len(rows) == 21, "Unexpected stock tree")
    for i, talent, old_tier, old_col, tier, col in MOVES:
        require(rows[i].attrib == dict(Talent=talent, Tier=str(old_tier), Column=str(old_col)) and not len(rows[i]),
                "Different stock choice")
        level = "4" if tier == 2 else "7"
        record = hero["talents"][level][col-1]
        require(record["id"] == talent and record.get("prerequisite") is None, "Historical talent cell differs")
    description = hero["talents"]["7"][2]["description"]
    require("30%" in description and "26 (+0.04 per level) damage per second." in description
            and "Spikes persist for 3.5 seconds." in description, "Different documented effect")
    scale = [dict((c.tag, c.get("value")) for c in m) for m in
             owner.findall("LevelScalingArray[@Ability='AnubarakImpale']/Modifications")
             if one(m, "Entry").get("value") == DAMAGE]
    require(scale == [dict(Catalog="Effect", Entry=DAMAGE, Field="Amount", Value="0.040000",
            AffectedByAbilityPower="1", AffectedByOverdrive="1")], "Different damage scaling")
    amount = one(root, f"CEffectDamage[@id='{DAMAGE}']")
    require(amount.get("parent") == "StormSpell" and one(amount, "Amount").get("value") == "21",
            "Different base damage")
    talent = one(root, f"CTalent[@id='{BARBS}']")
    one(root, "CAbilEffectTarget[@id='AnubarakImpale']")
    require(one(talent, "Abil").get("value") == "AnubarakImpale" and
            one(talent, "AbilityModificationArray").get("ModifyAbil") == "AnubarakImpale", "Wrong ability")
    pulse = one(root, f"CEffectCreatePersistent[@id='{EFFECT}CreatePersistent']")
    require(one(pulse, "PeriodCount").get("value") == "28" and
            one(pulse, "PeriodicPeriodArray").get("value") == "0.125" and
            one(pulse, "PeriodicEffectArray").get("value") == EFFECT+"SearchArea", "Different pulses")
    dot = one(root, f"CBehaviorBuff[@id='{EFFECT}DoT']")
    require(one(dot,"Period").get("value") == "1" and one(dot,"InitialEffect").get("value") == DAMAGE and
            one(dot,"PeriodicEffect").get("value") == DAMAGE, "Different damage application")


def replacement(before):
    slow = []
    for path, raw in before.items():
        if not (path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml")):
            continue
        root = ET.fromstring(raw)
        ids = {e.get("id") for e in root}
        require(not ids.intersection({DAMAGE, BARBS, EFFECT+"CreatePersistent", EFFECT+"DoT"}),
                "Unassessed map-local effect or talent")
        if "Anubarak" in ids:
            require(path == HERO, "Unexpected map hero catalog")
        slow.extend(root.findall(f"CBehaviorBuff[@id='{SLOW}']/Modification/UnifiedMoveSpeedFactor"))
    require(len(slow) == 1 and slow[0].get("value") == "-0.30", "Missing prior 30% slow correction")
    anub = one(ET.fromstring(before[HERO]), "CHero[@id='Anubarak']")
    require(len(anub) == 1 and one(anub, "TalentTreeArray").attrib == dict(index="0", Talent=SPIKES),
            "Unexpected parent hero edits")
    anub.tail = None
    old = ET.tostring(anub, encoding="us-ascii")
    require(before[HERO].count(old) == 1 and before[EFFECTS].count(b"</Catalog>") == 1,
            "Ambiguous parent serialization")
    for i, _, old_tier, _, tier, col in MOVES:
        row = ET.SubElement(anub, "TalentTreeArray", index=str(i), Column=str(col))
        if tier != old_tier:
            row.set("Tier", str(tier))
    damage = ET.Element("CEffectDamage", id=DAMAGE)
    ET.SubElement(damage, "Amount", value="26")
    return {HERO:before[HERO].replace(old, ET.tostring(anub, encoding="us-ascii")),
            EFFECTS:before[EFFECTS].replace(b"</Catalog>", ET.tostring(damage, encoding="us-ascii")+b"\r\n</Catalog>")}


def build(parent, historical, stock, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent, PARENT)
    plan(historical, stock)
    storm = Storm(stormlib)
    before, left = inventory(parent, storm)
    changes = replacement(before)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"barbs.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate, changes)
        after, right = inventory(candidate, storm)
        require(after == {**before, **changes} and parent.read_bytes() == source, "Unaccounted change")
        image = candidate.read_bytes()
        os.link(candidate, output)
    return dict(target_build=98785, parent_sha256=PARENT, parent_bytes=len(source), candidate_sha256=digest(image),
                candidate_bytes=len(image), historical_catalog_sha256=HISTORICAL, target_catalog_sha256=STOCK,
                moved_cells=[dict(selector=i, talent=name, old=[a,b], new=[c,d]) for i,name,a,b,c,d in MOVES],
                base_damage=26, level_scaling="0.040000", inherited_move_factor="-0.30",
                search_period_count=28, search_period_seconds="0.125", damage_period_seconds=1,
                changed_members={k:dict(before=digest(before[k]), after=digest(after[k])) for k in sorted(changes)},
                unchanged_members=len(before)-2, parent_checks=left, candidate_checks=right,
                historical_runtime_effect_chain_verified=False, engine_selection_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("parent", "historical", "stock", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())), indent=2))
