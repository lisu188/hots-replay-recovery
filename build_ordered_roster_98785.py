"""Reorder existing custom hero talent cells by tier and column on the Locust Swarm map."""

import argparse
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, one, pinned, require
from runtime_catalog_probe import Storm
from talent_path_98785 import catalogs


PARENT = "023f1d4e5eb7c9809a374a50b12469aff006e968b6db660d51adad02b0b618fd"
PARENT_TREE = "5470ca3978b7ff9aeb25b077e10ba404db2a05dfc9925a0ec98cb4ffa2a0b54b"


def patch(member, stock, effective):
    root = ET.fromstring(member)
    changes = {}
    for key, old in sorted(effective.items()):
        target = sorted(old, key=lambda cell:(cell.tier,cell.column))
        if target == list(old):
            continue
        hero = key.removeprefix("Hero")
        previous = one(root, f"CHero[@id='{hero}']")
        require(previous.attrib == {"id":hero} and all(c.tag == "TalentTreeArray" for c in previous),
                "Unassessed non-tree override")
        pattern = rb'<CHero id="' + re.escape(hero.encode("ascii")) + rb'">.*?</CHero>'
        match, = re.finditer(pattern, member, re.S)
        previous.tail = None
        require(ET.tostring(ET.fromstring(match[0])) == ET.tostring(previous), "Cannot isolate prior hero")
        natural = ET.Element("CHero", id=hero)
        base = stock[key]
        for i, cell in enumerate(target):
            if i < len(base) and base[i] == cell:
                continue
            row = ET.SubElement(natural, "TalentTreeArray", index=str(i), Talent=cell.talent,
                                Tier=str(cell.tier), Column=str(cell.column))
            before = base[i].requires if i < len(base) else ()
            require(len(before) <= 1 and len(cell.requires) <= 1, "Unsupported prerequisite shape")
            if before != cell.requires:
                change = {"value":cell.requires[0]} if cell.requires else {"removed":"1"}
                ET.SubElement(row, "PrerequisiteTalentArray", index="0", **change)
        member = member[:match.start()] + ET.tostring(natural, encoding="us-ascii") + member[match.end():]
        changes[hero] = [dict(talent=c.talent, tier=c.tier, column=c.column, old_index=old.index(c), new_index=i)
                         for i,c in enumerate(target) if old[i] != c]
    require({h:len(rows) for h,rows in changes.items()} == {"Anubarak":4,"Nova":17}, "Unexpected roster edits")
    return member, changes


def build(parent, manifest, directory, game_script, parent_reader, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent, PARENT)
    check = json.loads(parent_reader.read_bytes())
    require(len(source) == 2219548 and check["resolved_tree_sha256"] == PARENT_TREE and check["cells"] == 176,
            "Different parent tree or size")
    stock, effective, _ = catalogs(parent, manifest, directory, game_script, parent_reader)
    require(sum(len(t) for t in effective.values()) == 176 and len(effective) == 8, "Unexpected roster")
    storm = Storm(stormlib)
    before,left = inventory(parent,storm)
    data, moves = patch(before[HERO],stock,effective)
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"ordered.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate,{HERO:data})
        after,right = inventory(candidate,storm)
        require(after == {**before,HERO:data} and parent.read_bytes() == source, "Unexpected file change")
        image = candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,candidate_sha256=digest(image),candidate_bytes=len(image),
                parent_tree_sha256=PARENT_TREE,moves=moves,changed_member=HERO,
                before_member_sha256=digest(before[HERO]),after_member_sha256=digest(after[HERO]),
                unchanged_members=len(before)-1,parent_checks=left,candidate_checks=right,engine_verified=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","manifest","directory","game_script","parent_reader","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
