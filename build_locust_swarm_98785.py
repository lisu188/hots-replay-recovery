"""Restore the documented 41810 base damage, healing and cost of Anub'arak's Locust Swarm."""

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


PARENT = "1bf4d31a2e5994817c87ef15411cf40415673fa2dc4d66424bdf91b84d8f6af1"
ANUB = "dc93090a22364084ffdbdfe1186af51efa5bca6fa0bec9ee6b98705a753acd9f"
OLD = "AnubarakHeroicAbilityCarrionSwarm"
Q = "AnubarakLocustSwarm"
ICON = "storm_ui_icon_Anubarak_LocustSwarm.dds"
DESCRIPTION = ("Deal 66 (+0.04 per level) damage per second in an area around yourself. "
               "Each enemy damaged heals you for 18 (+0.04 per level) Health. Lasts 8 seconds.")


def plan(historical, stock):
    hero, = [h for h in json.loads(pinned(historical,HISTORICAL)) if h["id"]=="Anubarak"]
    ability, = [a for a in hero["abilities"]["Anubarak"] if a["id"]=="AnubarakCarrionSwarm"]
    talent, = [t for t in hero["talents"]["10"] if t["id"]==OLD]
    require(all((entry["name"],entry["icon"],entry["cooldown"],entry["description"]) ==
                ("Locust Swarm",ICON,100,DESCRIPTION) for entry in (ability,talent)) and
            ability["manaCost"]==100 and ability["heroic"] is True, "Different historical heroic")
    root = ET.fromstring(pinned(stock,ANUB))
    tree = one(root,"CHero[@id='Anubarak']")
    rows = tree.findall("TalentTreeArray")
    i, = [i for i,row in enumerate(rows) if row.get("Talent")==Q]
    require(rows[i].attrib == dict(Talent=Q,Tier="4",Column="1") and not len(rows[i]), "Different heroic choice")
    current = one(root,f"CTalent[@id='{Q}']")
    abil = one(root,f"CAbilEffectInstant[@id='{Q}']")
    require(one(current,"Face").get("value")==Q and one(current,"Abil").get("value")==Q and
            one(current,"RankArray/BehaviorArray").get("value")=="Ultimate1Unlocked" and
            one(abil,"CmdButtonArray").attrib==dict(index="Execute",DefaultButtonFace=Q,Requirements="Ultimate1Unlocked")
            and one(root,f"CButton[@id='{Q}']/Icon").get("value").split("\\")[-1]==ICON,
            "Current talent, ability, button or unlock differs")
    require(one(abil,"Effect").get("value")==Q+"CreatePersistent" and
            one(abil,"Cost/Vital").attrib==dict(index="Energy",value="75") and
            one(abil,"Cost/Cooldown").attrib==dict(TimeUse="100"), "Different current cast")
    persistent=one(root,f"CEffectCreatePersistent[@id='{Q}CreatePersistent']")
    require(one(persistent,"WhichLocation").get("Value")=="CasterUnit" and
            one(persistent,"InitialEffect").get("value")==Q+"SearchSet" and
            one(persistent,"PeriodicEffectArray").get("value")==Q+"Search" and
            one(persistent,"PeriodicPeriodArray").get("value")=="1" and one(persistent,"PeriodCount").get("value")=="6",
            "Different periodic search")
    search=one(root,f"CEffectEnumArea[@id='{Q}Search']")
    require(one(search,"AreaArray").get("Effect")==Q+"LaunchMissile" and
            one(root,f"CEffectLaunchMissile[@id='{Q}LaunchMissile']/ImpactEffect").get("value")==Q+"ImpactSet",
            "Different missile dispatch")
    impact=one(root,f"CEffectSet[@id='{Q}ImpactSet']")
    require(one(impact,"ValidatorArray").get("value")=="TargetNotDead" and
            [n.get("value") for n in impact.findall("EffectArray")]==[Q+"Heal",Q+"Damage"],"Different impact children")
    damage=one(root,f"CEffectDamage[@id='{Q}Damage']")
    heal=one(root,f"CEffectCreateHealer[@id='{Q}Heal']")
    require(damage.get("parent")=="StormSpell" and one(damage,"ImpactLocation").get("Value")=="TargetUnit" and
            one(damage,"Amount").get("value")=="68" and heal.get("parent")=="StormSelfOnlyHealingSpell" and
            one(heal,"ImpactUnit").get("Value")=="Caster" and one(heal,"RechargeVitalRate").get("value")=="24",
            "Unexpected damage or recipient of healing")
    for effect,field in ((Q+"Damage","Amount"),(Q+"Heal","RechargeVitalRate")):
        mod, = [m for m in tree.findall("LevelScalingArray/Modifications") if
                m.find("Entry") is not None and m.find("Entry").get("value")==effect and
                one(m,"Field").get("value")==field]
        require(one(mod,"Catalog").get("value")=="Effect" and one(mod,"Value").get("value")=="0.040000",
                "Different level scaling")
    return i


def append(data,nodes):
    require(data.count(b"</Catalog>")==1,"Ambiguous XML catalog ending")
    chunks = [ET.tostring(n,encoding="us-ascii") for n in nodes]
    return data.replace(b"</Catalog>",b"\r\n".join([*chunks,b"</Catalog>"]))


def overrides(files):
    for name,data in files.items():
        if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
            for record in ET.fromstring(data):
                require(record.get("id") not in {Q,Q+"Damage",Q+"Heal",Q+"ImpactSet",Q+"CreatePersistent"},
                        "Unassessed existing Locust Swarm override")
    damage=ET.Element("CEffectDamage",id=Q+"Damage")
    ET.SubElement(damage,"Amount",value="66")
    heal=ET.Element("CEffectCreateHealer",id=Q+"Heal")
    ET.SubElement(heal,"RechargeVitalRate",value="18")
    ability=ET.Element("CAbilEffectInstant",id=Q)
    ET.SubElement(ET.SubElement(ability,"Cost"),"Vital",index="Energy",value="100")
    return {EFFECTS:append(files[EFFECTS],[damage,heal]), ABILITIES:append(files[ABILITIES],[ability])}


def build(parent,historical,stock,output,stormlib=None):
    require(not output.exists() and not output.is_symlink(),"Choose a fresh output")
    source=pinned(parent,PARENT)
    index=plan(historical,stock)
    storm=Storm(stormlib)
    before,left=inventory(parent,storm)
    edits=overrides(before)
    with TemporaryDirectory(dir=output.parent) as temp:
        trial=Path(temp)/"swarm.s2ma"
        trial.write_bytes(source)
        storm.replace(trial,edits)
        after,right=inventory(trial,storm)
        require(after=={**before,**edits} and parent.read_bytes()==source,"Unexpected MPQ or parent change")
        image=trial.read_bytes()
        os.link(trial,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                source_talent=OLD,target_talent=Q,stock_index=index,stock_tier=4,stock_column=1,
                historical_catalog_sha256=HISTORICAL,current_catalog_sha256=ANUB,
                damage_per_impact=66,heal_caster_per_impact=18,base_mana=100,base_cooldown=100,level_scaling="0.04",
                unchanged_members=len(before)-2,changed_members={k:dict(before=digest(before[k]),after=digest(after[k])) for k in sorted(edits)},
                parent_checks=left,candidate_checks=right,source_scheduling_reconstructed=False,engine_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("parent","historical","stock","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
