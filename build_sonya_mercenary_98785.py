"""Reinstate Sonya's fourth level-four choice in native talent-array order."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, one, pinned, require
from runtime_catalog_probe import Storm


PARENT = "b758f7822374fd0bf90ff46e7f13ecfbdc50dedcda38baf7aa7399aa031c2301"
STOCK = "1e4bc827d905d70772f6e3cd06707b147fa2e8349e94ae9c659b6aa91a79444f"
TALENT = "GenericTalentMercenaryLord"


def patch(before, historical, stock):
    hero, = [h for h in json.loads(pinned(historical, HISTORICAL)) if h["id"] == "Barbarian"]
    old = hero["talents"]["4"]
    require(len(old) == 4 and old[3]["id"] == TALENT and not old[3].get("prerequisite") and
            old[3]["description"] == "Friendly non-Boss Mercenaries near you deal 50% more damage. "
                                     "Reduces damage taken from Minions and Mercenaries by 50%.",
            "Historical talent or position differs")
    for path, data in before.items():
        if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
            ids = {e.get("id","") for e in ET.fromstring(data)}
            require("Barbarian" not in ids and not any("MercenaryLord" in name for name in ids),
                    "Unassessed existing hero or talent override")
    root = ET.fromstring(pinned(stock, STOCK))
    tree = one(root, "CHero[@id='Barbarian']").findall("TalentTreeArray")
    prior = []
    for cell in tree:
        require(set(cell.attrib) == {"Talent","Tier","Column"} and len(cell) <= 1 and
                all(c.tag == "PrerequisiteTalentArray" and set(c.attrib) == {"value"} for c in cell),
                "Unassessed stock field")
        prior.append((int(cell.get("Tier")), int(cell.get("Column")), cell.get("Talent"),
                      tuple(c.get("value") for c in cell)))
    added = (2,4,TALENT,())
    target = sorted([*prior,added])
    require(len(prior) == 21 and prior == sorted(prior) and target[6] == added and
            len({(t,c) for t,c,_,_ in target}) == len({name for _,_,name,_ in target}) == 22,
            "Unexpected stock tree")
    overlay = ET.Element("CHero", id="Barbarian")
    for index in range(6,len(target)):
        tier, col, name, needs = target[index]
        cell = ET.SubElement(overlay, "TalentTreeArray", index=str(index), Talent=name, Tier=str(tier), Column=str(col))
        inherited = prior[index][3] if index < len(prior) else ()
        if inherited != needs:
            change = {"value":needs[0]} if needs else {"removed":"1"}
            ET.SubElement(cell,"PrerequisiteTalentArray",index="0",**change)
    require(before[HERO].count(b"</Catalog>") == 1, "Ambiguous parent hero catalog")
    return before[HERO].replace(b"</Catalog>", ET.tostring(overlay,encoding="us-ascii") + b"\r\n</Catalog>")


def build(parent, historical, stock, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent, PARENT)
    require(len(source) == 2216766, "Different parent size")
    storm = Storm(stormlib)
    before,left = inventory(parent,storm)
    data = patch(before,historical,stock)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"sonya.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate,{HERO:data})
        after,right = inventory(candidate,storm)
        require(after == {**before,HERO:data} and parent.read_bytes() == source, "Unexpected file change")
        image = candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                target_catalog_sha256=STOCK,historical_catalog_sha256=HISTORICAL,inserted_talent=TALENT,
                tier=2,column=4,selector=6,shifted_prior_rows=15,changed_member=HERO,
                before_member_sha256=digest(before[HERO]),after_member_sha256=digest(after[HERO]),
                unchanged_members=len(before)-1,parent_checks=left,candidate_checks=right,engine_verified=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","historical","stock","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
