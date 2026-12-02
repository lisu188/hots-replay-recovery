"""Compare physical catalog declarations for TEN's eight heroes and shared talents."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

INPUTS = "2e6b15d4ccfb286fb8c66210c8b0488d33970679aee34a6647fcf3e5eac74d7f"
CHOICES = "544321b84e37bd9f25abb743f713e10483d5a0c25e878261e95abe415a76b675"
ROOTS = {"98348":"c3b3c8bc82e3a5a62e550fdde9a40c28", "98785":"3df8639047d04a9cdb8b3afdae20a3d8"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",",":")).encode()


def pinned_json(path, expected):
    data = json.loads(path.read_bytes())
    require(sha256(canonical(data)).hexdigest()==expected, "Different manifest: " + path.name)
    return data


def content(element):
    return [element.tag, dict(element.attrib), (element.text or "").strip(),
            [[content(child),(child.tail or "").strip()] for child in element]]


def entries(raw):
    doc = ET.fromstring(raw)
    require(doc.tag=="Catalog" and not doc.attrib, "Unexpected catalog root")
    seen = Counter()
    result = {}
    for node in doc:
        key = (node.tag,node.get("id",""),node.get("default",""))
        seen[key]+=1
        result[(*key,seen[key])] = sha256(canonical(content(node))).hexdigest()
    return doc,result


def compare(old_dir, new_dir, manifest, historical_choices):
    pins = pinned_json(manifest,INPUTS)
    source = pinned_json(historical_choices,CHOICES)
    rows = []
    stock_trees = {}
    source_names = {r["purchase"] for r in source["source_talent_path"]}
    touched_purchases = set()
    for path,both in sorted(pins.items()):
        raw = []
        for folder,version in [(old_dir,"98348"),(new_dir,"98785")]:
            binary = (folder/path).read_bytes()
            require(len(binary)==both[version]["bytes"] and sha256(binary).hexdigest()==both[version]["sha256"],
                    f"Wrong {version} catalog member {path}")
            raw.append(binary)
        old,prior = entries(raw[0])
        new,current = entries(raw[1])
        ordered_common = [k for k in prior if k in current] == [k for k in current if k in prior]
        changed = []
        for k in sorted(prior.keys()|current.keys()):
            if prior.get(k)==current.get(k):
                continue
            changed.append(dict(kind=k[0],id=k[1],default=k[2],occurrence=k[3],old=prior.get(k),new=current.get(k)))
            if k[0]=="CTalent" and k[1] in source_names:
                touched_purchases.add(k[1])
        if "/heroes/" in path:
            for hero in old.findall("CHero"):
                name = hero.get("id")
                if not name or not hero.findall("TalentTreeArray"):
                    continue
                peer, = new.findall(f"CHero[@id='{name}']")
                old_tree = [content(e) for e in hero.findall("TalentTreeArray")]
                new_tree = [content(e) for e in peer.findall("TalentTreeArray")]
                require(old_tree==new_tree and name not in stock_trees, "Changed or duplicated literal hero tree")
                stock_trees[name] = [e.get("Talent") for e in peer.findall("TalentTreeArray")]
        rows.append(dict(member=path, equal_bytes=raw[0]==raw[1], old_declarations=len(prior),
                         new_declarations=len(current), retained_declaration_order_equal=ordered_common, changes=changed))
    require(len(stock_trees)==8 and len(source["source_talent_path"])==70, "Wrong match scope")
    purchases=[]
    for r in source["source_talent_path"]:
        hero=r["hero"].removeprefix("Hero")
        purchases.append(dict(input=r["game_event_ordinal"],loop=r["selection_loop"],hero=hero,talent=r["purchase"],
                              stock_positions=[i for i,n in enumerate(stock_trees[hero]) if n==r["purchase"]]))
    return dict(roots=ROOTS,files=len(rows),byte_identical_files=sum(r["equal_bytes"] for r in rows),
                changed_declarations=sum(len(r["changes"]) for r in rows),changed_selected_talent_declarations=sorted(touched_purchases),
                literal_hero_trees={k:len(v) for k,v in sorted(stock_trees.items())},
                source_choices_with_stock_name=sum(bool(r["stock_positions"]) for r in purchases),purchases=purchases,
                catalogs=rows,inherited_semantics_or_runtime_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("old_dir","new_dir","manifest","historical_choices"):
        cli.add_argument(name,type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())),indent=2))
