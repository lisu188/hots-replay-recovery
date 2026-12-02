"""Rebuild Nova's historical middle-tier selectors and selected talent modifiers on the 98785 Barbs map."""

import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, TALENTS, one, require
from runtime_catalog_probe import Storm


PARENT = "c35918857033c4746352e4b499d4595f5f4c5bba4f51b0c5f26dd91a857cd850"
STOCK = "721086138a01ff65659616556ea617c85f968d8bd28ec888fa6397bde0ce113a"
COMMON = "e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"
EFFECTS = r"Base.StormData\GameData\EffectData.xml"
DELIVERY = "NovaNewRemoteDelivery"
SHOT = "NovaMasteryExplosiveShot"
PRIMARY = "StormSnipeDamage"
SPLASH = "SnipeExplosiveDamage"
DECOY_DIRECT = "NovaHoloDecoySnipeDamage"
DECOY_SPLASH = "NovaHoloDecoySnipeExplosiveShotDamage"
SHARED_RECORDS = {DELIVERY, SHOT, PRIMARY, SPLASH, DECOY_DIRECT, DECOY_SPLASH, "NovaHoloClone",
                  "NovaHoloDecoy", "NovaHoloDecoyRangeSplat", "StormBasicHeroicUnit", "SnipeExplosiveShotSearch"}


def load(path, length, fingerprint):
    raw = path.read_bytes()
    require(len(raw) == length and digest(raw) == fingerprint, "Unknown " + path.name)
    return raw


def idnode(doc, kind, name):
    return one(doc, f"{kind}[@id='{name}']")


def val(node, child):
    return one(node, child).get("value")


def append(root, nodes):
    require(root.count(b"</Catalog>") == 1, "Ambiguous XML terminator")
    return root.replace(b"</Catalog>", b"\r\n".join(ET.tostring(n, encoding="us-ascii") for n in nodes)
                        + b"\r\n</Catalog>")


def patch_tree(raw, historical, stock):
    catalog = ET.fromstring(raw)
    hero = idnode(catalog, "CHero", "Nova")
    rows = {int(r.get("index")): r for r in hero.findall("TalentTreeArray")}
    require(set(rows) == set(range(3, 22)), "Unexpected Nova map selectors")
    new = {}
    for level, tier, first in ((4, 2, 4), (7, 3, 7), (13, 5, 12), (16, 6, 15)):
        names = [c["id"] for c in historical["talents"][str(level)]]
        require(len(names) == 3, "Unexpected historical tier")
        for col, name in enumerate(names, 1):
            new[first+col-1] = (name, tier, col)
    new[22] = ("NovaCovertMission", 2, 4)
    new[23] = ("NovaIonicForceField", 5, 4)
    require(new[4][0] == DELIVERY and new[14][0] == SHOT, "Source selectors differ")
    original = {r.get("Talent") for r in rows.values()}
    for i, (name, tier, column) in new.items():
        idnode(stock, "CTalent", name)
        if i >= 22:
            row = ET.SubElement(hero, "TalentTreeArray", index=str(i))
        else:
            row = rows[i]
            require(len(row) == 0 or (i == 17 and name == row.get("Talent")),
                    "Unaccounted prerequisite relocation")
        row.set("Talent", name)
        row.set("Tier", str(tier))
        row.set("Column", str(column))
    after = [r.get("Talent") for r in hero.findall("TalentTreeArray")]
    require(len(after) == len(set(after)) and set(after) == original | {DELIVERY,"NovaSnipeMaster"},
            "Lost or repeated talent")
    # Keep every other map record and preserve the already-corrected prerequisite children.
    before_node = idnode(ET.fromstring(raw), "CHero", "Nova")
    before_node.tail = hero.tail = None
    before_wire = ET.tostring(before_node, encoding="us-ascii")
    require(raw.count(before_wire) == 1, "Cannot identify Nova record")
    return raw.replace(before_wire, ET.tostring(hero, encoding="us-ascii"), 1)


def effects(historical, stock, shared):
    talent = {c["id"]: c for group in historical["talents"].values() for c in group}
    require(talent[DELIVERY]["description"] == "Increases Holo Decoy cast range by 100% and its sight range by 50%" and
            talent[SHOT]["description"] == "Snipe also deals 50% damage to enemies near the impact.",
            "Historical percentages differ")
    ranged = idnode(stock, "CAbilEffectTarget", "NovaHoloDecoy")
    splat = idnode(stock, "CActorSplat", "NovaHoloDecoyRangeSplat")
    require(val(ranged,"Range") == val(splat,"Scale") == "$NovaHoloDecoyRange", "Different stock range source")
    radius = Decimal(idnode(stock, "const", "$NovaHoloDecoyRange").get("value"))
    clone = idnode(stock,"CUnit","NovaHoloClone")
    base = idnode(shared,"CUnit","StormBasicHeroicUnit")
    require(clone.get("parent") == base.get("id") and clone.find("Sight") is None, "Different decoy sight source")
    sight = Decimal(val(base,"Sight"))
    expected = [(None, "NovaHoloDecoy", "Range[0]", "8.000000"),
                ("Actor", "NovaHoloDecoyRangeSplat", "Scale", "8.000000"),
                ("Unit", "NovaHoloClone", "Sight", "3.000000")]
    mods = one(idnode(stock,"CTalent",DELIVERY),"AbilityModificationArray")
    require(mods.get("ModifyAbil") == "NovaHoloDecoy" and len(mods) == 3, "Different modifier owner")
    patch = ET.Element("CTalent",id=DELIVERY)
    root = ET.SubElement(patch,"AbilityModificationArray",index="0")
    for i, (node, (cat, record, field, original), addition) in enumerate(zip(mods, expected, (radius,radius,sight/2), strict=True)):
        values = {e.tag:e.get("value") for e in node}
        require(node.tag == "Modifications" and values.get("Type") == "FlatModification" and
                (values.get("Catalog"),values.get("Entry"),values.get("Field"),values.get("Value")) ==
                (cat,record,field,original), "Different retained Remote Delivery modifier")
        ET.SubElement(ET.SubElement(root,"Modifications",index=str(i)),"Value",value=f"{addition:.6f}")
    ability = idnode(stock,"CTalent",SHOT)
    switch = idnode(stock,"CEffectSwitch","NovaSnipeExplosiveShotDamageSwitch")
    search = idnode(stock,"CEffectEnumArea","SnipeExplosiveShotSearch")
    require(val(search,"Chance") == "0" and one(search,"AreaArray").get("Effect")=="NovaSnipeExplosiveShotImpactSet" and
            one(search,"ExcludeArray").get("Value") == "Target" and
            val(one(ability,"AbilityModificationArray"),"Modifications[1]/Entry") == "SnipeExplosiveShotSearch" and
            val(one(ability,"AbilityModificationArray"),"Modifications[1]/Field") == "Chance" and
            val(one(ability,"AbilityModificationArray"),"Modifications[1]/Value") == "1.000000" and
            val(switch,"CaseDefault") == SPLASH and one(switch,"CaseArray").attrib ==
            {"Validator":"CasterIsNovaHoloDecoy","Effect":DECOY_SPLASH}, "Different splash dispatch")
    scaling = idnode(stock,"CHero","Nova").findall("LevelScalingArray/Modifications")
    for tag in (PRIMARY,SPLASH,DECOY_DIRECT,DECOY_SPLASH):
        scale, = [s for s in scaling if s.find("Entry") is not None and val(s,"Entry") == tag]
        require(val(scale,"Catalog")=="Effect" and val(scale,"Field")=="Amount" and
                val(scale,"Value")=="0.040000","Different Nova damage progression")
    damage = []
    for direct, splash in ((PRIMARY,SPLASH),(DECOY_DIRECT,DECOY_SPLASH)):
        rows = [idnode(stock, "CEffectDamage", x) for x in (direct,splash)]
        left, right = [{node.get("index"):node.attrib for node in r.findall("MultiplicativeModifierArray")} for r in rows]
        if splash == SPLASH:
            require(right.pop("ExplosiveSnipe") == {"index":"ExplosiveSnipe","Modifier":"-0.1"},
                    "Unexpected independent splash modifier")
        require(left == right and rows[0].get("parent") == rows[1].get("parent") == "StormSpell" and
                one(rows[0],"DamageModifierSource").attrib == one(rows[1],"DamageModifierSource").attrib,
                "Direct and splash modifiers differ")
        record = ET.Element("CEffectDamage", id=splash)
        ET.SubElement(record,"Amount",value=str(Decimal(val(rows[0],"Amount"))/2))
        if splash == SPLASH:
            ET.SubElement(record,"MultiplicativeModifierArray",index="ExplosiveSnipe",removed="1")
        damage.append(record)
    require((radius,sight) == (Decimal("8.5"),12), "Unexpected stock dimensions")
    return patch, damage


def build(parent, historical, stock, shared, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = load(parent,2213147,PARENT)
    old, = [h for h in json.loads(load(historical,417280,HISTORICAL)) if h["id"] == "Nova"]
    xml = ET.fromstring(load(stock,185225,STOCK))
    shared_xml = ET.fromstring(load(shared,188555,COMMON))
    remote, splash = effects(old,xml,shared_xml)
    storm = Storm(stormlib)
    before, initial = inventory(parent,storm)
    for path, data in before.items():
        if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
            require(all(n.get("id") not in SHARED_RECORDS for n in ET.fromstring(data)),
                    "Parent map overrides an assessed record")
    changes = {HERO:patch_tree(before[HERO],old,xml), TALENTS:append(before[TALENTS],[remote]),
               EFFECTS:append(before[EFFECTS],splash)}
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"delivery.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate,changes)
        after, final = inventory(candidate,storm)
        require(after == {**before,**changes} and parent.read_bytes() == source, "Unaccounted archive change")
        image=candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,parent_bytes=len(source),candidate_sha256=digest(image),
                candidate_bytes=len(image),unchanged_members=len(after)-len(changes),
                changes={k:dict(before=digest(before[k]),after=digest(v)) for k,v in changes.items()},
                historical_catalog_sha256=HISTORICAL,stock_catalog_sha256=STOCK,stock_common_sha256=COMMON,
                parent_checks=initial,candidate_checks=final,live_simulation_verified=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","historical","stock","shared","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
