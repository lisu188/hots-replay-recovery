"""Rebind TEN's five-second Disengage correction to the actual 98785 heroic effects."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import inventory
from build_greymane_talent_map import DEFAULT, EFFECTS, HEROIC, SWITCH, catalog_overrides, one
from runtime_catalog_probe import Storm

PARENT = "fa349ed928b649ea203133237999e8d4202a6e13b328224619eb1399cff23d6c"
MODERN = "9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df"
RETAIL = "GreymaneDisengageHeroicUseModifyCooldown"
CORRECTED = "TEN41810GreymaneHeroicDisengageCooldown"
CALLS = {HEROIC+"CastSet":0, HEROIC+"FreeCastCastSet":1}


def require(condition,reason):
    if not condition: raise ValueError(reason)


def patch_effects(parent_files,old_catalog,new_catalog,historical):
    _,overlay,_,_ = catalog_overrides(old_catalog,historical)
    require(sha256(new_catalog).hexdigest()==MODERN,"Unexpected 98785 Greymane data")
    old,new = ET.fromstring(old_catalog),ET.fromstring(new_catalog)
    require(new.find(f"./*[@id='{SWITCH}']") is None and new.find(f"./*[@id='{DEFAULT}']") is None,
            "The earlier dispatch or its target still exists")
    guard=one(old,f"CEffectSwitch[@id='{SWITCH}']/ValidatorArray")
    active=one(new,f"CEffectModifyUnit[@id='{RETAIL}']")
    require(guard.attrib==one(active,"ValidatorArray").attrib=={"value":"GreymaneNotInWorgenForm"},
            "Different form predicate")
    require(one(active,"Cost").attrib=={"Abil":"GreymaneDisengage,Execute","CooldownOperation":"Set"} and
            one(active,"Cost/Fraction").attrib=={"Cooldown":"1"} and
            one(active,"ImpactUnit").attrib=={"Value":"Caster"},"Unexpected fractional cooldown route")
    fixed=deepcopy(one(old,f"CEffectModifyUnit[@id='{DEFAULT}']"))
    require([n.tag for n in fixed]==["ImpactUnit","Cost"] and
            one(fixed,"Cost").attrib=={"Abil":"GreymaneDisengage,Execute","CooldownOperation":"Set","CooldownTimeUse":"5"}
            and not len(one(fixed,"Cost")), "Different historical-profile fixed duration")
    fixed.set("id",CORRECTED)
    fixed.insert(0,deepcopy(guard))
    edits=[fixed]
    require({n.get("id") for n in new.findall("CEffectSet") if any(
        e.get("value")==RETAIL for e in n.findall("EffectArray"))}==set(CALLS),"Unassessed call sites")
    for name,i in CALLS.items():
        old_calls=[e.get("value") for e in one(old,f"CEffectSet[@id='{name}']").findall("EffectArray")]
        calls=[e.get("value") for e in one(new,f"CEffectSet[@id='{name}']").findall("EffectArray")]
        require(old_calls[i]==SWITCH and calls[i]==RETAIL and calls[:i]+calls[i+1:]==old_calls[:i]+old_calls[i+1:],
                "Another cast effect or its order changed")
        hit=ET.Element("CEffectSet",id=name)
        ET.SubElement(hit,"EffectArray",index=str(i),value=CORRECTED)
        edits.append(hit)
    source=parent_files[EFFECTS]
    needle=ET.tostring(overlay,encoding="us-ascii")
    require(source.count(needle)==1 and CORRECTED.encode() not in new_catalog,
            "The known 98348 switch correction is missing or the new ID is in use")
    for name,data in parent_files.items():
        if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
            require(not any(n.get("id") in {CORRECTED,*CALLS} for n in ET.fromstring(data)),
                    "Map author already overrode a destination")
    replacement=b"\r\n".join(ET.tostring(e,encoding="us-ascii") for e in edits)
    return source.replace(needle,replacement)


def build(parent,old_catalog,new_catalog,historical,output,stormlib=None):
    require(not output.exists() and not output.is_symlink(),"Choose a new map output")
    original=parent.read_bytes()
    require(len(original)==2204442 and sha256(original).hexdigest()==PARENT,"Different input map")
    storm=Storm(stormlib)
    before,left=inventory(parent,storm)
    member=patch_effects(before,old_catalog.read_bytes(),new_catalog.read_bytes(),historical.read_bytes())
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate=Path(temp)/"candidate.s2ma"
        candidate.write_bytes(original)
        storm.replace(candidate,{EFFECTS:member})
        after,right=inventory(candidate,storm)
        require(after=={**before,EFFECTS:member} and parent.read_bytes()==original,"Unaccounted change")
        data=candidate.read_bytes()
        os.link(candidate,output)
    return dict(target_build=98785,parent_sha256=PARENT,map_bytes=len(data),map_sha256=sha256(data).hexdigest(),
                changed_member=EFFECTS,prior_member_sha256=sha256(before[EFFECTS]).hexdigest(),
                new_member_sha256=sha256(member).hexdigest(),unchanged_members=len(before)-1,
                patched_cast_array_indices=CALLS,old_map_dispatch=SWITCH,retail_dispatch=RETAIL,
                projected_dispatch=CORRECTED,projected_cooldown_seconds=5,
                parent_checks=left,candidate_checks=right,target_runtime_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("parent","old_catalog","new_catalog","historical","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
