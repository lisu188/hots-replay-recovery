"""Verify the second, owner-qualified footprint read and its effect on live tower radius."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path
from struct import unpack, pack

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST
from first_sync_state_98858 import NEW_INDEX
from footprint_activation_98858 import catalog
from footprint_registry_98858 import routes
from hero_spatial_flags_98858 import inventory
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from opening_unit_radii import HEROES
from verify_dispatch_group_native import TEXT, TEXT_RVA


def native(old, text):
    routes(text)

    def at(pc, count):
        return text[pc-TEXT_RVA:pc-TEXT_RVA+count]

    def rel(pc, expected):
        op = bytes.fromhex(expected)
        check(at(pc,len(op)) == op, "bad reference at %x" % pc)
        end = pc+len(op)+4
        return end+unpack("<i",at(end-4,4))[0]

    for pc,dest in ((0x97d927,0x320a60),(0x97d976,0x9a3b80),(0x9a3bf7,0x9a2c30),
                    (0x9a2d77,0x2d2460),(0x9a2d95,0x98c5a0),(0x98b8b5,0x30b960),
                    (0x59465e,0x1601160),(0x97b5dc,0x9a38a0)):
        check(rel(pc,"e8")==dest, "bad caller at %x" % pc)
    check(rel(0x9a3b8e,"488b05")==rel(0x9a2d87,"488b05")==0x3388b18,"different owner root")
    check(old.read(rel(0x594626,"488d0d"),7)==b"Radius\0","radius name")
    check(rel(0x97b0e0,"0f84")==0x97bc8c, "different view skip")
    for pc, expected in {
        0x97d893:"488bd9",0x97d924:"4c8bc3",0x97d973:"488bcb",0x9a3b97:"4c8bf94c8bb0a0020000",
        0x9a3bee:"4c397b187538488bcb",0x9a2c71:"41bd00ffffff",0x9a2d0e:"498b89f8050000",
        0x9a2d6d:"41b845362718",0x9a2d8e:"488b88f0050000",0x9a2dd2:"4885db743c8b839c400000",
        0x9a2deb:"05ff0000004123c5",0x9a2dfb:"413b80f00000007e0f418980f0000000",
        0x594645:"41b9f0000000",0x98b018:"4981c360010000",0x98b040:"458b442408498d54240c",
        0x98b7f0:"4c630e4c8d5e044d6313",0x98b7fd:"480fafd24d8bc24d0fafc04c03c2",
        0x98b812:"4d3bc74d0f46c7",0x98b8c0:"4189959c400000",0x98b8dc:"72f24189959c400000",
        0x97b0d5:"48f781b0000000e0ffffff",
    }.items():
        check(at(pc,len(expected)//2)==bytes.fromhex(expected),"bad operand at %x" % pc)
    return {hex(start):sha256(at(start,end-start)).hexdigest() for start,end in [
        (0x97d870,0x97daf9),(0x9a3b80,0x9a3c59),(0x9a2c30,0x9a2e13),(0x98afc0,0x98b8e5),
        (0x30b960,0x30bbfc),(0x594621,0x594663),(0x97b090,0x97b5e1)]}


def exact(raw):
    n=Decimal(raw)*4096
    check(n==int(n),"fractional offset lacks exact 12-bit representation")
    return int(n)


def radius(points):
    square=max(x*x+y*y for x,y in points)
    check(0<square<1<<30,"outside the verified low-range square-root path")
    remainder=square
    root=0
    for i in reversed(range(15)):
        cost=((root<<1)+(1<<i))<<i
        if remainder>=cost:
            remainder-=cost
            root+=1<<i
    check(root==isqrt(square),"independent floor root differs")
    ceiling=root+int(root*root<square)
    return square,ceiling,(ceiling+255)&~255


def verify(a):
    old=Image(pinned(a.old,OLD_PE))
    current=Image(pinned(a.current,LATEST))
    text=pinned(a.text,TEXT)
    windows=native(old,text)
    mapping=fingerprints(a.old,a.current,OLD_PE,LATEST)
    candidates={}
    for site in (0x97d976,0x9a3bf7,0x9a2d95,0x9a2e04,0x98b8c0,0x594645,0x97b0d5):
        pc,_=mapping(site)
        candidates[hex(site)]=dict(rva=hex(pc),same_raw_16=current.read(pc,16)==text[site-TEXT_RVA:site-TEXT_RVA+16])
    index=inventory(a.index,NEW_INDEX)
    units,uh=catalog(index,HEROES+"gamedata/unitdata.xml",a.units,a.changed)
    feet,fh=catalog(index,HEROES+"gamedata/footprintdata.xml",a.footprints,a.changed)
    link="Footprint2x2ContourBlockLOS"
    towers=("TownCannonTowerL2","TownCannonTowerL3")
    for name in towers:
        tower,=[n for n in units if n.tag=="CUnit" and n.get("id")==name]
        check(tower.find("Footprint").get("value")==link and exact(tower.find("Radius").get("value"))==4096,
              "unexpected authored tower")
    fp,=[n for n in feet if n.tag=="CFootprint" and n.get("id")==link]
    offsets=fp.find("Shape/Offsets").get("value").split(";")
    points=[tuple(map(exact,p.split(","))) for p in offsets]
    check(len(points)==8 and all(sorted(map(abs,p))==[2048,4096] for p in points),"different shape")
    square,ceiling,effective=radius(points)
    check(effective==4608 and radius([(4096,0)])[-1]==4096,"shape rounding mismatch")
    data=a.ledger.read_bytes()
    check(sha256(data).hexdigest()=="2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d",
          "wrong projection")
    rows=[r for r in json.loads(data) if r["unit"] in towers]
    check(len(rows)==24 and rows[0]["slot"]==0,"wrong tower cohort")
    changes=[]
    for r in rows:
        word,x,y,before=unpack("<IHHI",bytes.fromhex(r["value"]))
        check(before==4096 and ((word>>24)&15)==4 and r["known_bits"]==95,"different prior radius")
        word=(word & ~(15<<24)) | (((effective+1023)>>10)<<24)
        result=pack("<IHHI",word,x,y,effective)
        changes.append(dict(slot=r["slot"],conditional_descriptor=result.hex(),mask=r["mask"]))
    return dict(build=98858,semantic_reference=98348,binary_pins=[OLD_PE,TEXT,LATEST],
                old_windows=windows,current_candidates=candidates,member_hashes=[uh,fh],
                owner_filtered_unit_lookup=True, separate_derived_view_skip_branch=True,
                shape=link,vertices=len(points),max_squared_distance=square,shape_radius_ceil=ceiling,
                authored_radius=4096,conditional_radius=effective,conditional_towers=len(changes),
                conditional_changes=changes,active_owner_verified=False,actual_insertion_verified=False,
                new_footprint_bits=0,new_sync_markers=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("old","text","current","index","units","footprints","changed","ledger"):
        cli.add_argument(key,type=Path)
    print(json.dumps(verify(cli.parse_args()),indent=2))
