"""Restore the original Envenomed Nest damage path on the 98785 Greymane map."""

import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HISTORICAL, one, pinned, require
from build_greymane_talent_map import EFFECTS
from runtime_catalog_probe import Storm

PARENT = "14e5c1d281300c2947712a2e70e1335dadb977727ba24b329b434fb421ca21bf"
ABATHUR = "757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea"
TALENT = "AbathurMasteryEnvenomedNestsToxicNest"
HIT = "ToxicNestSearchSet"
DOT = "AbathurToxicNestEnvenomedNest"
ARMOR = DOT+"ArmorDebuff"


def plan(historical,abathur):
    hero, = [h for h in json.loads(pinned(historical,HISTORICAL)) if h["id"]=="Abathur"]
    old = hero["talents"]["1"][3]
    require(old["id"]==TALENT and old["description"]=="Toxic Nests deal 75% (+0.0588% per level) more damage over 3 seconds.",
            "Different historical talent description or position")
    ability, = [a for v in hero["abilities"].values() for a in v if a["id"]=="AbathurToxicNest"]
    require("Deals 153 (+0.04 per level) damage" in ability["description"],"Historical direct damage differs")
    xml=ET.fromstring(pinned(abathur,ABATHUR))
    tree=one(xml,"CHero[@id='Abathur']").findall("TalentTreeArray")
    require(tree[1].attrib=={"Talent":TALENT,"Tier":"1","Column":"2"} and not len(tree[1]),"Different target selector")
    apply="AbathurToxicNestApplyEnvenomedNestDamage"
    mods=one(xml,f"CTalent[@id='{TALENT}']/AbilityModificationArray").findall("Modifications")
    require(len(mods)==1 and {c.tag:c.get("value") for c in mods[0]}==
            dict(Type="FlatModification",Catalog="Effect",Entry=apply,Field="Chance",Value="1.000000"),
            "Different purchase gate on poison")
    poison=one(xml,f"CBehaviorBuff[@id='{DOT}']")
    tick_damage=one(poison,"PeriodicEffect").get("value")
    require(one(xml,f"CEffectApplyBehavior[@id='{apply}']/Behavior").get("value")==DOT and
            [one(poison,t).get("value") for t in ("Duration","Period","PeriodCount")]==["3","1","3"],
            "Different damage schedule")
    base=Decimal(one(xml,"CEffectDamage[@id='ToxicNestDamage']/Amount").get("value"))
    per_tick=Decimal(one(xml,f"CEffectDamage[@id='{tick_damage}']/Amount").get("value"))
    require(base==153 and per_tick==Decimal("38.25") and per_tick*3/base==Decimal("0.75"),"Base damage differs")
    effects=[e.get("value") for e in one(xml,f"CEffectSet[@id='{HIT}']").findall("EffectArray")]
    armor_apply=ARMOR+"ApplyBehavior"
    require(effects==["ToxicNestDamage","ToxicNestApplySlowBehavior",apply,"ToxicNestApplyVisionBehavior",armor_apply],
            "Target impact effects differ")
    debuff=one(xml,f"CEffectApplyBehavior[@id='{armor_apply}']")
    require(one(debuff,"Behavior").get("value")==ARMOR and
            TALENT.replace("Abathur","HasAbathur",1) in [e.get("value") for e in debuff.findall("ValidatorArray")],
            "Armor is not gated by Envenomed Nest")
    actual=one(xml,f"CBehaviorBuff[@id='{ARMOR}']")
    require(one(actual,"Duration").get("value")=="4" and one(actual,"ArmorModification/AllArmorBonus").get("value")=="-15",
            "Different armor debuff")
    patch=ET.Element("CEffectSet",id=HIT)
    ET.SubElement(patch,"EffectArray",index=str(effects.index(armor_apply)),removed="1")
    return patch,effects[:-1]


def build(parent,historical,abathur,output,stormlib=None):
    require(not output.exists() and not output.is_symlink(),"Choose a new map output")
    original=pinned(parent,PARENT)
    patch,effects=plan(historical,abathur)
    storm=Storm(stormlib)
    before,left=inventory(parent,storm)
    for name,data in before.items():
        if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
            require(not any(e.get("id") in {HIT,TALENT,DOT,ARMOR} for e in ET.fromstring(data)),
                    "Map already overrides this talent")
    raw=before[EFFECTS]
    require(raw.count(b"</Catalog>")==1,"Unexpected effect catalog")
    corrected=raw.replace(b"</Catalog>",ET.tostring(patch,encoding="us-ascii")+b"\r\n</Catalog>")
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate=Path(temp)/"nest.s2ma"
        candidate.write_bytes(original)
        storm.replace(candidate,{EFFECTS:corrected})
        after,right=inventory(candidate,storm)
        require(after=={**before,EFFECTS:corrected} and parent.read_bytes()==original,"Unaccounted change")
        image=candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                target_talent=TALENT,source_selector=3,target_selector=1,retained_effects=effects,
                removed_armor_index=4,base_direct_damage=153,base_periodic_damage="38.25",periods=3,
                period_seconds=1,changed_member=EFFECTS,unchanged_members=len(before)-1,
                parent_checks=left,candidate_checks=right,source_level_scaling_proven=False,
                actual_hit_set_or_engine_state_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("parent","historical","abathur","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
