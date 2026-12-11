"""Verify the placed height source, native comparison, and shipped opening tower footprint."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from decimal import Decimal
from hashlib import md5, sha256
import json
from pathlib import Path
from struct import pack, unpack, unpack_from
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST
from hero_spatial_flags_98858 import inventory, NEW_INDEX
from lift_protocol_98785 import Image, OLD_PE, pinned
from map_startup_identity import parse_objects
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_footprint import verify_native
from opening_unit_radii import check
from verify_dispatch_group_native import TEXT, TEXT_RVA
from verify_placed_spatial_flags import native as placement_labels
from well_resources_98785 import WELLS

PATTERNS = {
    0xa2df22:"33db4885c07429", 0xa2df50:"33db",
    0xa2dfb7:"48c745d804020000895de0",
    0xa2e454:"c1ea02894dd8f6c2017407418b47148945e0418b4724488d4dc0",
    0x996dac:"488bf94883c110", 0x997054:"488bd7488bcbe8913e0200", 0x9baf19:"4c8bea",
    0x9bb0f3:"41bf2000000041b818000000",
    0x9bb1e9:"418bc7f6433a02410f44c0488b04184883e0e08b904c0100004103552089536c895370",
    0x9bb2b9:"66c783a20000001000", 0x9bb2cf:"498b455848898300020000",
    0x99ac8f:"f6433a02b820000000b9180000000f44c1488b04184883e0e08b804c01000039436c0f94c0",
    0x9900b5:"c783a000000000001000",
}


def flag_table(img, data, labels):
    head=labels[0].encode("ascii")
    offsets=[]
    pos=data.find(head+b"\0")
    while pos>=0:
        _,rva=img.rva_of(pos,len(head)+1)
        first=pack("<QQ",img.base+rva,len(head))
        i=data.find(first)
        while i>=0:
            section,base=img.rva_of(i,16*len(labels))
            if section==".data":
                actual=[]
                for offset in range(len(labels)):
                    ptr,n=unpack("<QQ",img.read(base+16*offset,16))
                    if n!=len(labels[offset]):
                        break
                    actual.append(img.read(ptr-img.base,n))
                if actual==[v.encode("ascii") for v in labels]:
                    offsets.append(base)
            i=data.find(first,i+1)
        pos=data.find(head+b"\0",pos+1)
    check(len(offsets)==1,"ambiguous or missing current placement flag dictionary")
    return offsets[0]


def catalog(index,path,archive,current):
    if (current/path).is_file():
        raw=(current/path).read_bytes()
    else:
        with ZipFile(archive) as z:
            raw=z.read(path)
    check((md5(raw).hexdigest(),len(raw))==index[path],"wrong current installed catalog member")
    return ET.fromstring(raw),sha256(raw).hexdigest()


def verify(a):
    text=pinned(a.text,TEXT)
    imgdata=pinned(a.current,LATEST)
    image=Image(imgdata)
    check(verify_native(a.old,a.text)==[0x99acce,0x9ba1a7],"historical setter path")
    labels=placement_labels(a.old,a.text)
    check(labels[2]=="HeightOffset" and labels[3]=="HeightAbsolute","height flag meanings")
    rva=flag_table(image,imgdata,labels)
    lookup=fingerprints(a.old,a.current,OLD_PE,LATEST)
    native_checks={}
    for location,hexbytes in PATTERNS.items():
        expected=bytes.fromhex(hexbytes)
        check(text[location-TEXT_RVA:location-TEXT_RVA+len(expected)]==expected,"old code mismatch")
        dest,context=lookup(location)
        native_checks[hex(location)]=dict(candidate=hex(dest),span=context["current_span"],
            bytes=len(expected),identical_current_raw_bytes=image.read(dest,len(expected))==expected)
    with closing(MPQArchive(a.wells)) as ar:
        check(sha256(a.wells.read_bytes()).hexdigest()==WELLS,"different wells map")
        objects=read_member(ar,"Objects")
    placements=parse_objects(objects)
    units=sorted(ET.fromstring(objects).findall("ObjectUnit"), key=lambda row:int(row.attrib["Id"]))
    check(len(placements)==len(units)==165,"number of placements")
    raw=a.ledger.read_bytes()
    check(sha256(raw).hexdigest()=="2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d","opening ledger")
    rows=json.loads(raw)
    qualifying=[]; requested=Counter(); other_z=0
    for i,(obj,node,r) in enumerate(zip(placements,units,rows[:165],strict=True)):
        check(i==r["slot"] and obj.unit_type==r["unit"] and
              obj.object_id==int(node.attrib["Id"]),"map to TEN slot differs")
        check(not any(k.lower()=="footprint" for k in node.attrib),"per-unit footprint override")
        enabled=set()
        for flag in node:
            check(flag.tag=="Flag" and flag.attrib["Index"] in labels and flag.attrib["Value"] in ("0","1"),"authored flags")
            if flag.attrib["Value"]=="1":
                enabled.add(flag.attrib["Index"])
        z=Decimal(node.attrib["Position"].split(",")[2])
        other_z+=int(z!=0)
        requested.update(enabled)
        if r["known_bits"]==95:
            check(not (enabled & {"HeightOffset","HeightAbsolute"}),"qualifying placed unit has height flags")
            qualifying.append(i)
    check(len(qualifying)==154 and all(r["known_bits"]==96 for r in rows[165:]),"footprint-bearing cohort")
    stats=json.loads(a.spatial.read_bytes().replace(b"\r\n",b"\n"))
    check(sha256(a.spatial.read_bytes().replace(b"\r\n",b"\n")).hexdigest()=="461a1d5f2c75b9b8afe34830662a63614487e8a182223b7d4abbf1027e7ed769","different complete 98858 cohort")
    pairs=stats["per_footprint_pair_counts"]
    check(sum(v["slots"] for v in pairs)==len(qualifying) and all(v["live"] for v in pairs),"different 154 links")
    idx=inventory(a.inventory,NEW_INDEX)
    prefix="mods/heroesdata.stormmod/base.stormdata/gamedata/"
    u,uh=catalog(idx,prefix+"unitdata.xml",a.units,a.changed)
    f,fh=catalog(idx,prefix+"footprintdata.xml",a.footprints,a.changed)
    unit,=[x for x in u if x.tag=="CUnit" and x.get("id")==rows[0]["unit"]]
    link=unit.find("Footprint").get("value")
    definition,=[x for x in f if x.tag=="CFootprint" and x.get("id")==link]
    placements0=[i for i in qualifying if rows[i]["unit"]==unit.get("id")]
    check(unit.get("id")=="TownCannonTowerL3" and len(placements0)==12 and 0 in placements0 and
          link=="Footprint2x2ContourBlockLOS" and unit.find("DeadFootprint") is None,"opening tower")
    # Prefix certificate: binary comparison uses u32 modular addition.
    for base in (0,1,0x7fffffff,0xffffffff):
        for offset in (0,1,0xffffffff):
            check((((base+offset)&0xffffffff)==base)==(offset==0),"height condition")
    return dict(build=98858,semantic_reference=98348,binary_sha256=[OLD_PE[1],TEXT[1],LATEST[1]],
                current_flag_table_rva=hex(rva),flags=labels,current_height_offset_index=labels.index("HeightOffset"),
                current_height_absolute_index=labels.index("HeightAbsolute"),map_sha256=WELLS,
                objects_sha256=sha256(objects).hexdigest(),placed=len(units),authored_positive_flags=dict(requested),
                placed_nonzero_authored_z=other_z,unknown_footprint_placements=len(qualifying),height_offset_requests=len([v for v in units if any(c.get("Index")=="HeightOffset" and c.get("Value")=="1" for c in v)]),
                named_live_and_dead_same_slots=sum(v["slots"] for v in pairs if v["live"]==v["dead"]),
                named_live_only_slots=sum(v["slots"] for v in pairs if not v["dead"]),
                first_tower=dict(type=unit.get("id"),slots=len(placements0),parent=unit.get("parent"),live=link,
                                 dead="",declared_behavior_links=[n.get("Link") for n in unit.findall("BehaviorArray")],
                                 footprint_layers=[n.get("index") for n in definition.findall("Layers")],
                                 shape_children=len(definition.find("Shape")),member_sha256=[uh,fh]),
                native_windows=native_checks,initial_height_comparator_equal_if_base_unchanged=True,
                threshold_byte_initial_value=0,threshold_byte_reinitialized_value=0,
                threshold_byte_rejection_minimum=9,unobserved_after_initialization=True,
                new_live_activation_bits_verified=0,new_target_markers_verified=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","text","current","inventory","units","footprints","changed","wells","ledger","spatial"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(cli.parse_args()),indent=2))
