"""Place Draught Overflow in tier order while preserving every 98785 Greymane choice and prerequisite."""

import argparse
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_draught_98785 import GENN, HERO, HISTORICAL, TALENT, plan
from build_extended_spikes_map import one, pinned, require
from runtime_catalog_probe import Storm


def patch(member, historical, stock):
    slot = plan(historical, stock)
    root = ET.fromstring(pinned(stock, GENN))
    stock_rows = one(root, "CHero[@id='Greymane']").findall("TalentTreeArray")
    require(len(stock_rows)==slot==21, "Unexpected stock tree")
    hero = one(ET.fromstring(member), "CHero[@id='Greymane']")
    appended, = list(hero)
    require(appended.tag=="TalentTreeArray" and appended.attrib==dict(index="21",Talent=TALENT,Tier="2",Column="4")
            and not len(appended), "Map does not have the single reviewed Draught insertion")
    values = []
    for cell in stock_rows:
        require(set(cell.attrib)=={"Talent","Tier","Column"} and
                all(ch.tag=="PrerequisiteTalentArray" and set(ch.attrib)=={"value"} for ch in cell)
                and len(cell)<=1, "Unsupported unreviewed talent fields")
        values.append((int(cell.attrib["Tier"]),int(cell.attrib["Column"]),cell.attrib["Talent"],
                       tuple(ch.attrib["value"] for ch in cell)))
    require(values==sorted(values) and all(tier!=2 or col<4 for tier,col,_,_ in values), "Unexpected stock order")
    natural = sorted(values+[(2,4,TALENT,())])
    require(len({(t,c) for t,c,_,_ in natural})==22 and natural[6][2]==TALENT, "Duplicate or misplaced choice")
    updated = ET.Element("CHero",id="Greymane")
    for i, (tier,col,name,needs) in enumerate(natural):
        if i<len(values) and values[i]==natural[i]:
            continue
        node = ET.SubElement(updated,"TalentTreeArray",index=str(i),Talent=name,Tier=str(tier),Column=str(col))
        old = values[i][3] if i<len(values) else ()
        if needs!=old:
            change = {"value":needs[0]} if needs else {"removed":"1"}
            ET.SubElement(node,"PrerequisiteTalentArray",index="0",**change)
    pattern = rb'<CHero id="Greymane">.*?</CHero>'
    parts = list(re.finditer(pattern,member,re.S))
    require(len(parts)==1 and ET.tostring(ET.fromstring(parts[0][0]))==ET.tostring(hero).strip(),
            "Cannot isolate map Greymane definition")
    match, = parts
    result = member[:match.start()]+ET.tostring(updated,encoding="us-ascii")+member[match.end():]
    return result, [dict(talent=name,tier=tier,column=col,index=i,requires=list(need))
                    for i,(tier,col,name,need) in enumerate(natural)]


def build(parent, parent_receipt, historical, stock, output, stormlib=None):
    receipt = json.loads(parent_receipt.read_bytes())
    source = pinned(parent,receipt["candidate_sha256"])
    require(len(source)==receipt["candidate_bytes"] and not output.exists() and not output.is_symlink(),
            "Parent size differs or destination exists")
    storm = Storm(stormlib)
    before,left = inventory(parent,storm)
    data, choices = patch(before[HERO],historical,stock)
    with TemporaryDirectory(dir=output.parent) as temp:
        trial = Path(temp)/"sorted.s2ma"
        trial.write_bytes(source)
        storm.replace(trial,{HERO:data})
        after,right = inventory(trial,storm)
        require(after=={**before,HERO:data} and parent.read_bytes()==source,"Unexpected member or parent change")
        image=trial.read_bytes()
        os.link(trial,output)
    return dict(target_build=98785,parent_sha256=digest(source),parent_bytes=len(source),
                candidate_sha256=digest(image),candidate_bytes=len(image),catalog_sha256=GENN,
                historical_catalog_sha256=HISTORICAL,changed_member=HERO,unchanged_members=len(before)-1,
                choices=choices,parent_checks=left,candidate_checks=right,engine_selection_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","parent_receipt","historical","stock","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
