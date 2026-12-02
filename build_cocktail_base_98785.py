"""Rebuild the historical base damage and mana cost of Gilnean Cocktail on the 98785 custom map."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HISTORICAL, one, pinned, require
from build_greymane_talent_map import ABILITIES, EFFECTS
from runtime_catalog_probe import Storm


PARENT = "0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35"
GENN = "9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df"
Q = "GreymaneGilneanCocktail"
AMOUNTS = {Q+"Damage": (55, 59), Q+"SpreadDamage": (220, 177)}


def plan(historical, stock):
    hero, = [h for h in json.loads(pinned(historical,HISTORICAL)) if h["id"]=="Greymane"]
    ability, = [a for a in hero["abilities"]["Greymane"] if a["id"]==Q]
    require(ability["manaCost"]==70 and ability["cooldown"]==8 and
            "deals 59 (+0.04 per level) damage to the first enemy hit" in ability["description"] and
            "explodes for 177 (+0.04 per level) damage to enemies in a cone behind them" in ability["description"],
            "Historical Cocktail record differs")
    root=ET.fromstring(pinned(stock,GENN))
    scaling=one(root,f"CHero[@id='Greymane']/LevelScalingArray[@Ability='{Q}']")
    entries=[{n.tag:n.get("value") for n in mod} for mod in scaling.findall("Modifications")]
    expected=[dict(Catalog="Effect",Entry=k,Field="Amount",Value="0.040000",AffectedByOverdrive="1") for k in AMOUNTS]
    require(entries==expected,"Different hero level scaling")
    for effect,(current,_) in AMOUNTS.items():
        damage=one(root,f"CEffectDamage[@id='{effect}']")
        require(damage.get("parent")=="StormSpell" and one(damage,"Amount").attrib=={"value":str(current)},
                "Different base damage")
    cost=one(root,f"CAbilEffectTarget[@id='{Q}']/Cost")
    require(one(cost,"Vital").attrib=={"index":"Energy","value":"55"} and one(cost,"Cooldown").get("TimeUse")=="9",
            "Different stock cost or cooldown")
    hit=one(root,f"CEffectCreatePersistent[@id='{Q}ImpactSetPersistent']")
    spread=one(root,f"CEffectSet[@id='{Q}SpreadImpactSet']")
    search=one(root,f"CEffectEnumArea[@id='{Q}SpreadSearchArea']/AreaArray")
    require([n.get("value") for n in hit.findall("PeriodicEffectArray")].count(Q+"Damage")==1 and
            [n.get("value") for n in spread.findall("EffectArray")].count(Q+"SpreadDamage")==1 and
            search.get("Effect")==Q+"SpreadImpactSet","Different impact routes")


def replacement(files):
    for name,raw in files.items():
        if not (name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml")):
            continue
        root=ET.fromstring(raw)
        require(not any(n.get("id") in AMOUNTS for n in root),"Parent map already overrides Cocktail damage")
        for node in root.findall(f"*[@id='{Q}']"):
            require(name==ABILITIES and node.tag=="CAbilEffectTarget","Unassessed ability override")
        for hero in root.findall("CHero[@id='Greymane']"):
            require(not hero.findall("LevelScalingArray"),"Unassessed hero scaling override")
    old_ability=one(ET.fromstring(files[ABILITIES]),f"CAbilEffectTarget[@id='{Q}']")
    cost=one(old_ability,"Cost")
    require(len(old_ability)==1 and len(cost)==1 and one(cost,"Cooldown").attrib=={"TimeUse":"8"},
            "Different prior Cocktail correction")
    old_ability.tail=None
    original=ET.tostring(old_ability,encoding="us-ascii")
    require(files[ABILITIES].count(original)==1,"Ambiguous ability serialization")
    ET.SubElement(cost,"Vital",index="Energy",value="70")
    effects=[]
    for name,(_,amount) in AMOUNTS.items():
        node=ET.Element("CEffectDamage",id=name)
        ET.SubElement(node,"Amount",value=str(amount))
        effects.append(ET.tostring(node,encoding="us-ascii"))
    require(files[EFFECTS].count(b"</Catalog>")==1,"Ambiguous effect catalog end")
    return {ABILITIES:files[ABILITIES].replace(original,ET.tostring(old_ability,encoding="us-ascii")),
            EFFECTS:files[EFFECTS].replace(b"</Catalog>",b"\r\n".join([*effects,b"</Catalog>"]))}


def build(parent,historical,stock,output,stormlib=None):
    require(not output.exists() and not output.is_symlink(),"Choose a fresh map output")
    source=pinned(parent,PARENT)
    plan(historical,stock)
    storm=Storm(stormlib)
    before,left=inventory(parent,storm)
    changes=replacement(before)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate=Path(temp)/"cocktail.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate,changes)
        after,right=inventory(candidate,storm)
        require(after=={**before,**changes} and parent.read_bytes()==source,"Unaccounted change")
        image=candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                historical_catalog_sha256=HISTORICAL,target_catalog_sha256=GENN,
                base_primary_damage=59,base_spread_damage=177,level_scale_each="0.040000",base_mana=70,
                inherited_cooldown_seconds=8,unchanged_members=len(before)-2,
                changed_members={n:{"before":digest(before[n]),"after":digest(after[n])} for n in sorted(changes)},
                parent_checks=left,candidate_checks=right,quest_and_miss_behavior_verified=False,
                engine_target_selection_and_damage_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("parent","historical","stock","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
