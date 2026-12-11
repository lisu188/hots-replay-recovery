"""Reproduce the opening creation-only spatial model without executing a client."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from operator import xor
from functools import reduce
from pathlib import Path
from struct import pack, unpack
from zlib import crc32

from dispatch_layout_98785 import check_table
from dispatch_layout_98858 import LATEST
from hero_spatial_flags_98858 import inventory, catalogs, inputs, OLD_INDEX, NEW_INDEX
from lift_protocol_98785 import Image, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_collision import collision_mask
from opening_footprint import resolved_links
from opening_missile_flag import missile
from opening_unit_radii import CORE, HEROES, TRY_MODE, index_nodes, resolve_radius, check
from unit_spatial_descriptor import advance


def enum(img, start, count):
    names = []
    for i in range(count):
        j, ptr, length = unpack("<QQQ", img.read(start + i*24, 24))
        check(i == j and 0 < length < 80, "invalid target enumeration")
        names.append(img.read(ptr-img.base, length).decode("ascii"))
    return names


def reduced(values):
    basis = {}
    for col in values:
        while col:
            bit = col.bit_length()-1
            if bit not in basis:
                basis[bit] = col
                break
            col ^= basis[bit]
    return len(basis)


def material(path, digest, text=False):
    raw = path.read_bytes()
    if text:
        raw = raw.replace(b"\r\n", b"\n")
    check(sha256(raw).hexdigest()==digest, "wrong input " + path.name)
    return raw


def verify(a):
    img = Image(pinned(a.exe, LATEST))
    table = check_table(img.read(0x264b210,4096))
    flags = enum(img, 0x2bf80f8, 71)
    collision = enum(img, 0x2bf7a58, 32)
    check(flags[19]=="Missile" and collision[24:26]==["Flying","FlyingImmobile"],"wrong enums")
    previous, current = inventory(a.old_index,OLD_INDEX), inventory(a.new_index,NEW_INDEX)
    nodes,feet,modifiers,nxml,ndelta,ninc = catalogs(a,previous,current,collision)
    mapped,map_feet,nlibs,_ = inputs(a,current,collision)
    check(modifiers["CollideEnableFlags"]==0 and set(modifiers)<=
          {"CollideEnableFlags","CollideDisableFlags"}, "unknown collision behavior")
    active = index_nodes([(p,n) for p,n in nodes if p.startswith((CORE,HEROES))]+mapped)
    wide = index_nodes([(p,n) for p,n in nodes if p!=TRY_MODE]+mapped)
    defs = {f.get("id") for f in feet+map_feet}
    oldrows = json.loads(material(a.ledger,"2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d"))
    heroes = json.loads(material(a.heroes,"c5c9ef1b95465c2607d448280abe368d301412ea0e4089c52520987842c0cfc2",True))["ordinary_hero_creations"]
    check([r['slot'] for r in oldrows]==list(range(172)) and [r["unit_index"] for r in heroes]==list(range(172,176)), "wrong slot order")
    with closing(MPQArchive(a.wells)) as ar, closing(MPQArchive(a.gate)) as gate:
        check(sha256(a.gate.read_bytes()).hexdigest()=="bda7aafd1d63c77b3b4d29ff2afee96da09a3104b54b4a1d625bb299607d9008","wrong reference map")
        for key in ["Objects","Regions"]:
            check(read_member(ar,key)==read_member(gate,key), "map member changed " + key)
    fields = {}
    def cat(index,u):
        return (resolve_radius(index,u)["radius_fixed4096"], missile(index,u,flags),
                collision_mask(index,u,collision))
    chunks = []
    unresolved = {}
    for r in oldrows:
        u, value, mask = r['unit'],bytes.fromhex(r['value']),bytes.fromhex(r['mask'])
        if u not in fields:
            resolved=cat(active,u)
            check(resolved==cat(wide,u),"additional packages override radius, missile or collision for "+u)
            links=resolved_links(active,u)
            if not any(links):
                check(links==resolved_links(wide,u),"additional package supplies previously empty footprint for "+u)
            fields[u]=(*resolved,links)
        radius,m,coll,links=fields[u]
        has_link = bool(any(links))
        check(all((not link or link in defs) for link in links), "undefined footprint for "+u)
        check(radius==int.from_bytes(value[8:12],"little") and not m and coll<1<<24 and
              value[3]>>4 == 0, "source descriptor contradicts current type "+u)
        check(mask == bytes.fromhex("ffffffdfffffffffffffffff" if has_link else "ff"*12),"link classification changed "+u)
        if has_link:
            unresolved[r["slot"]]=(u,links)
        chunks.append(value+pack("<I",r["hypothetical_handle_in_empty_grid"]))
    for r in heroes:
        chunks.append(bytes.fromhex(r["ordinary_descriptor"])+pack("<I",int(r["empty_immediate_handle"],16)))
    def raw(data, seed=0):
        return crc32(data,seed^0xffffffff)^0xffffffff
    def physical_table(data, seed):
        for v in data:
            seed = (seed>>8)^table[(seed^v)&255]
        return seed
    joined=b"".join(chunks)
    check(len(joined)==176*16 and all(physical_table(joined,s)==raw(joined,s) for s in [0,1,0xdeadbeef,0xffffffff]),"CRC disagrees with current table")
    base=raw(joined)
    cols={}
    by_type=defaultdict(list)
    by_pair=defaultdict(list)
    for i,(name,links) in unresolved.items():
        alt=bytearray(joined)
        alt[i*16+3]^=32
        cols[i]=raw(alt)^base
        check(cols[i]==physical_table(alt,0xdeadbeef)^physical_table(joined,0xdeadbeef),"competing implementation")
        by_type[name].append(cols[i])
        by_pair[links].append(cols[i])
    type_cols=[reduce(xor,g) for g in by_type.values()]
    pair_cols=[reduce(xor,g) for g in by_pair.values()]
    def slot_effect(d):
        return crc32(pack("<I",d)+bytes(16))^crc32(bytes(20))
    def vec_effect(d):
        return crc32(pack(">I",slot_effect(d))+bytes(284))^crc32(bytes(288))
    def summary(v):
        return {"sources":len(v), "spatial_rank":reduced(v),
                "slot0_rank":reduced(map(slot_effect,v)), "vector_crc_rank":reduced(map(vec_effect,v))}
    prefix_len=next((k for k in range(1,len(chunks)+1) if reduced(c for i,c in cols.items() if i<k)==32),None)
    seed = 0
    for chunk in chunks:
        seed=advance(seed,chunk[:12],int.from_bytes(chunk[12:],"little"))
    check(seed==base,"independent framing mismatch")
    return dict(build=98858,pe_bytes=LATEST[0],pe_sha256=LATEST[1],closure_modifiers=dict(modifiers),
                catalog_files=nxml,changed_files=ndelta,changed_includes=ninc,map_libraries=nlibs,opening_types=len(fields),
                opening_births=len(oldrows),fully_known_opening_descriptors=len(oldrows)-len(cols),hero_births=len(heroes),
                independent_object_footprint=summary(list(cols.values())),shared_per_unit_type=summary(type_cols),
                shared_per_live_dead_footprint=summary(pair_cols),
                earliest_slot_count_for_rank_32=prefix_len,rank_before_last_witness=reduced(c for i,c in cols.items() if i<prefix_len-1),
                first_uncertain_slot=min(cols),first_influence_after_176=hex(cols[min(cols)]),
                first_influence_on_slot0=hex(slot_effect(cols[min(cols)])),
                first_influence_on_vector_crc=hex(vec_effect(cols[min(cols)])),
                four_hero_chunk_bytes=len(joined[172*16:]),four_hero_raw_crc_from_zero=hex(raw(joined[172*16:])),
                zero_seed_all_footprints_clear_creation_only_raw=hex(base),
                per_type_counts={name:len(vals) for name,vals in sorted(by_type.items())},
                per_footprint_pair_counts=[dict(live=pair[0],dead=pair[1],slots=len(v)) for pair,v in sorted(by_pair.items())],
                live_footprint_state_observed=False, creation_only_is_live_trace=False,
                current_instruction_identity_verified=False,target_sync_records_emitted=0)


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("exe","old_index","new_index","projection","units","modifiers","footprints","changed","scripts",
                "wells","old_delta","new_delta","includes","ledger","heroes","gate"):
        p.add_argument(arg,type=Path)
    print(json.dumps(verify(p.parse_args()),indent=2))
