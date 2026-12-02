"""Rebuild the level-sixteen Concentrated Blast choice and its damage-time caster gates."""

import argparse
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import TALENTS, digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, one, pinned, require
from build_greymane_talent_map import EFFECTS
from build_incendiary_98785 import GENN, Q, VALIDATOR as ELIXIR
from runtime_catalog_probe import Storm
from talent_path_98785 import Choice, catalogs


PARENT = "377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1"
TREE = "6b018c6ab4a660ed49b26e735e3a3fd601fe2e380a9ef6920d280e2d0afe6df1"
T = Q+"ConcentratedBlast"
FACE = T+"Talent"
OWNS = "TEN41810GreymaneOwnsConcentratedBlast"
READY = "TEN41810GreymaneConcentratedBlastActive"
BUFF = "GreymaneInnerBeastCasterHasBuff"
BUTTONS = r"Base.StormData\GameData\ButtonData.xml"
VALIDATORS = r"Base.StormData\GameData\ValidatorData.xml"
ENGLISH = r"enUS.StormData\LocalizedData\GameStrings.txt"
DAMAGE = (Q+"Damage", Q+"SpreadDamage")


def sources(historical, stock):
    hero, = [h for h in json.loads(pinned(historical,HISTORICAL)) if h["id"] == "Greymane"]
    record = hero["talents"]["16"][0]
    require(record["id"] == T and not record.get("prerequisite") and record["name"] == "Concentrated Blast" and
            record["description"] == "Increases Gilnean Cocktail's damage by 80% while Inner Beast is active." and
            record["icon"] == "storm_ui_icon_Greymane_QAttack.dds", "Different original talent")
    xml = ET.fromstring(pinned(stock,GENN))
    require(not any(e.get("id") in {T,FACE,OWNS,READY} for e in xml), "Unexpected retained declaration")
    buff = one(xml,f"CValidatorUnitCompareBehaviorCount[@id='{BUFF}']")
    require(one(buff,"WhichUnit").get("Value") == "Caster" and one(buff,"Behavior").get("value") == "GreymaneInnerBeast"
            and one(buff,"Value").get("value") == "1", "Different Inner Beast gate")
    active = one(xml,"CAbilEffectInstant[@id='GreymaneInnerBeast']/Effect").get("value")
    setnode = one(xml,f"CEffectSet[@id='{active}']")
    require(any(n.get("value") == "GreymaneInnerBeastApplyBehavior" for n in setnode.findall("EffectArray")) and
            one(xml,"CEffectApplyBehavior[@id='GreymaneInnerBeastApplyBehavior']/Behavior").get("value") ==
            "GreymaneInnerBeast", "Different activation chain")
    return record


def hero_catalog(raw, native, previous):
    require(len(native) == 21 and len(previous) == 22 and [c.column for c in previous if c.tier == 6] == [1,2,3],
            "Unexpected parent tree")
    target = [Choice(c.talent,c.tier,c.column + (c.tier == 6),c.requires) for c in previous]
    target.insert(15, Choice(T,6,1,()))
    require([(c.tier,c.column) for c in target] == sorted({(c.tier,c.column) for c in target}) and
            len({c.talent for c in target}) == len(target), "Duplicate or unordered target choice")
    rebuilt = ET.Element("CHero",id="Greymane")
    for i,c in enumerate(target):
        if i < len(native) and native[i] == c:
            continue
        n = ET.SubElement(rebuilt,"TalentTreeArray",index=str(i),Talent=c.talent,Tier=str(c.tier),Column=str(c.column))
        old = native[i].requires if i < len(native) else ()
        if old != c.requires:
            require(len(old) <= 1 and len(c.requires) <= 1, "Unsupported prerequisite")
            ET.SubElement(n,"PrerequisiteTalentArray",index="0",**({"value":c.requires[0]} if c.requires else {"removed":"1"}))
    match, = re.finditer(rb'<CHero id="Greymane">.*?</CHero>', raw, re.S)
    original = ET.fromstring(match[0])
    require(all(n.tag == "TalentTreeArray" for n in original), "Unrelated local hero field")
    return raw[:match.start()]+ET.tostring(rebuilt,encoding="us-ascii")+raw[match.end():]


def append(raw, *nodes):
    require(raw.count(b"</Catalog>") == 1, "Ambiguous catalog")
    return raw.replace(b"</Catalog>",b"\r\n".join([*(ET.tostring(n,encoding="us-ascii") for n in nodes),b"</Catalog>"]))


def edits(members, record, native, previous):
    for path, data in members.items():
        if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
            ids = {e.get("id") for e in ET.fromstring(data)}
            require(not ids.intersection({T,FACE,OWNS,READY,BUFF}), "Conflicting map declaration")
    talent = ET.Element("CTalent",id=T)
    ET.SubElement(talent,"Face",value=FACE)
    ET.SubElement(talent,"Abil",value=Q)
    button = ET.Element("CButton",id=FACE,parent="StormButtonParent")
    ET.SubElement(button,"Icon",value="Assets\\Textures\\"+record["icon"])
    keys = [("Name",record["name"]),("Tooltip",record["description"])]
    labels = members[ENGLISH]
    require(labels.endswith(b"\r\n"), "Different localization newline")
    for field,text in keys:
        key = f"Button/{field}/{FACE}"
        require(key.encode("ascii") not in labels, "Conflicting label")
        ET.SubElement(button,field,value=key)
        labels += f"{key}={text}\r\n".encode("ascii")
    owner = ET.Element("CValidatorPlayerTalent",id=OWNS)
    ET.SubElement(owner,"WhichPlayer",Value="Caster")
    ET.SubElement(owner,"Find",value="1")
    ET.SubElement(owner,"Value",value=T)
    both = ET.Element("CValidatorCombine",id=READY)
    ET.SubElement(both,"Type",value="And")
    for gate in (OWNS,BUFF):
        ET.SubElement(both,"CombineArray",value=gate)
    effects = members[EFFECTS]
    for id_,base in zip(DAMAGE,("59","177"),strict=True):
        effect = one(ET.fromstring(effects),f"CEffectDamage[@id='{id_}']")
        mods = [n.attrib for n in effect.findall("MultiplicativeModifierArray")]
        expected = [dict(index="IncendiaryElixir",Validator=ELIXIR,Modifier="2")] if id_ == DAMAGE[0] else []
        require(one(effect,"Amount").get("value") == base and mods == expected, "Different inherited Cocktail")
        effect.tail = None
        old = ET.tostring(effect,encoding="us-ascii")
        require(effects.count(old) == 1, "Ambiguous damage effect")
        ET.SubElement(effect,"MultiplicativeModifierArray",index="ConcentratedBlast",Validator=READY,Modifier="0.8")
        effects = effects.replace(old,ET.tostring(effect,encoding="us-ascii"))
    return {HERO:hero_catalog(members[HERO],native,previous), TALENTS:append(members[TALENTS],talent),
            BUTTONS:append(members[BUTTONS],button), VALIDATORS:append(members[VALIDATORS],owner,both),
            EFFECTS:effects, ENGLISH:labels}


def build(parent,historical,manifest,directory,game_script,parent_reader,output,stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent,PARENT)
    require(len(source) == 2220850 and json.loads(parent_reader.read_bytes())["resolved_tree_sha256"] == TREE,
            "Different parent size or effective tree")
    stock, prior, _ = catalogs(parent,manifest,directory,game_script,parent_reader)
    record = sources(historical,directory/"mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/genndata/genndata.xml")
    storm = Storm(stormlib)
    before,left = inventory(parent,storm)
    changes = edits(before,record,stock["HeroGreymane"],prior["HeroGreymane"])
    with TemporaryDirectory(dir=output.parent) as temp:
        trial = Path(temp)/"blast.s2ma"
        trial.write_bytes(source)
        storm.replace(trial,changes)
        after,right = inventory(trial,storm)
        require(after == {**before,**changes} and parent.read_bytes() == source, "Unexpected file change")
        image = trial.read_bytes()
        os.link(trial,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                historical_catalog_sha256=HISTORICAL,stock_catalog_sha256=GENN,talent=T,selector=15,tier=6,column=1,
                bonus_fraction="0.8",gated_damage_effects=list(DAMAGE),validators=[OWNS,BUFF],new_english_strings=2,
                changed_members={n:dict(before=digest(before[n]),after=digest(after[n])) for n in sorted(changes)},
                unchanged_members=len(before)-len(changes),parent_checks=left,candidate_checks=right,
                historical_gate_timing_and_modifier_order_verified=False,engine_verified=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","historical","manifest","directory","game_script","parent_reader","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
