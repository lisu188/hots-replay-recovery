"""Verify the setter between construction and footprint evaluation, with a physical tower check."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from command_authored_xy import get_target
from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST
from lift_protocol_98785 import Image, OLD_PE, pinned
from map_startup_identity import parse_objects
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from opening_unit_radii import check
from predict_camp_captures import SOURCE
from project_rank_targets import lifetime_ends
from protocol_loader import load_protocol
from repair_unit_tags import components
from terrain_snapshot_height import SyncTerrain
from verify_dispatch_group_native import TEXT,TEXT_RVA
from well_resources_98785 import WELLS

STOCK="f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"
CONTROLS={"24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a":1510004,
          "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c":943736}

WINDOWS = {
    (0x99024a,0x99025c):"d2b6492446cdadf187c096430f1389d8b8d40d318550a1c752c6ba99efe1df6b",
    (0x9bb3d8,0x9bb3e0):"2822e47dfe00165527b84b278ca1d438b85fca92d5f4760a6222c764500ea544",
    (0xb7e410,0xb7e480):"50ce693de45d7dc8549702bf232a413e98b84ca27ad262ab1d8a2889d7c34e10",
    (0xb88450,0xb884a3):"e46bfbd10540226c216287e4c49ea4c99607c7881c8c6ee797e01365e89b3753",
    (0xb884cd,0xb884f4):"e35fb2a0c964b1e2e28ee2659dc889c8574175d62b15fda0516431f00a96038c",
    (0xb88625,0xb8863b):"032aaa22b01fd76c739429d9184d23ef726f8b24775f639193fa077dde0709c2",
    (0xb88659,0xb88696):"8efe0ed8670ec98048d99b94704086f652d71b7d022e9c809e7d54b4f910556f",
    (0xb887a6,0xb887bf):"d478a30033b4991e19eaa0e5c0e52346a779b047088bc160c3d6803e43eb5b6e",
    (0x9bb46d,0x9bb478):"b62bd34756043dd921e2307a8b72f79bf648d274fc228caa1eb0389d559a6541",
    (0x998714,0x99874e):"7a4a18e8dca3bc07d7c6ffd0a623b054f605098f241095059b1f02126c435675",
    (0x99874e,0x998840):"61c0673656dfe369998af6228726975e4cef26c253928efabfdde8c7687b0346",
    (0x998840,0x998848):"2914361f6e4154a6dbcb3ec19f29f5bf010302fcdf6a1d86206f64b61e9d8a1a",
    (0x99b4ac,0x99b4c8):"056628067e39143c4cd5d868c27dad9420e7cb9d3db5a10c1ce4dca82a2b2ebc",
    (0x99b5c0,0x99b6dc):"f7db78ea46bb12bb1f5d282cae79530dc7710b6c6ff246e71d3e9a119b0c92b5",
    (0x99b6e0,0x99b7bb):"fb529b469a81abad6eb8d3efd487de6f9f0c39248eb719b359cf64d8b1d39e30",
    (0x99b7bb,0x99b809):"c037481a10b7f6397fb9f0fdd23fc5c5eebc2024b01006a91cd01e6f91b1e275",
}


def check_current(path,stock):
    p=target_protocol()
    buf=path.read_bytes()
    digest=sha256(buf).hexdigest()
    check(CONTROLS.get(digest)==len(buf) and sha256(stock.read_bytes()).hexdigest()==STOCK,"physical control identity")
    with closing(MPQArchive(path)) as arc, closing(MPQArchive(stock)) as mpq:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=header["m_version"]
        details=p.decode_replay_details(read_member(arc,"replay.details"))
        check([version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"]]==[98858]*3 and
              header["m_ngdpRootKey"]["m_data"].hex()==ROOT and
              details["m_cacheHandles"][-1][8:].hex()==STOCK,"control build/map")
        authored=parse_objects(read_member(mpq,"Objects"))
        terrain=SyncTerrain(read_member(mpq,"t3SyncHeightMap"))
        tracker=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
    coords={}
    for r in authored:
        if r.unit_type=="TownCannonTowerL3":
            x,y=r.x*4096,r.y*4096
            check(int(x)==x and int(y)==y and (int(r.x),int(r.y)) not in coords,"ambiguous authored control tower")
            z,rem=terrain.sample(int(x),int(y))
            check(rem==0,"control rounding case")
            coords[int(r.x),int(r.y)]=(int(x),int(y),z)
    tagged={(r["m_unitTagIndex"],r["m_unitTagRecycle"]):coords[r["m_x"],r["m_y"]] for r in tracker
            if r["_eventid"]==1 and r["_gameloop"]==0 and r["m_unitTypeName"]==b"TownCannonTowerL3"}
    check(len(coords)==len(tagged)>0,"placed towers absent from control")
    bounds=lifetime_ends(tracker,set(tagged))
    hits=Counter()
    for r in p.decode_replay_game_events(game):
        tgt=get_target(r)
        if not tgt:
            continue
        key=components(tgt["m_tag"],22)
        if key in tagged and 0<r["_gameloop"]<bounds.get(key,float("inf")):
            check(tuple(tgt["m_snapshotPoint"][c] for c in ("x","y","z"))==tagged[key],"current physical snapshot differs")
            hits[key]+=1
    check(hits,"no physical snapshot")
    return dict(sha256=digest,placed_towers=len(coords),observed_slots=len(hits),matching_snapshots=sum(hits.values()))


def verify(a):
    static=pinned(a.text,TEXT)
    img=Image(pinned(a.current,LATEST))
    site=fingerprints(a.old,a.current,OLD_PE,LATEST)
    checks={}
    for (lo,hi),digest in WINDOWS.items():
        old=static[lo-TEXT_RVA:hi-TEXT_RVA]
        check(sha256(old).hexdigest()==digest,"old height writer differs")
        dest,context=site(lo)
        checks[hex(lo)]=dict(candidate=hex(dest),span=context["current_span"],
                            bytes=len(old),current_raw_bytes_match=(img.read(dest,len(old))==old))
    for rva,dest in [(0x9bb3db,0xb7e410),(0xb7e47b,0xb88450),(0x9bb473,0x998610),(0x998843,0x99b4a0),(0x9bb9e1,0x99ac00),
                     (0x9bbb89,0x9a90e0)]:
        off=rva-TEXT_RVA
        check(static[off]==0xe8 and rva+5+unpack_from("<i",static,off+1)[0]==dest,"call mismatch")
    check(sha256(a.map.read_bytes()).hexdigest()==WELLS and sha256(a.ten.read_bytes()).hexdigest()==SOURCE,"map or recording")
    proto=load_protocol(41810)
    with closing(MPQArchive(a.ten)) as rec, closing(MPQArchive(a.map)) as mpq:
        placed=parse_objects(read_member(mpq,"Objects"))
        raw=read_member(mpq,"t3SyncHeightMap")
        terrain=SyncTerrain(raw)
        tracker=list(proto.decode_replay_tracker_events(read_member(rec,"replay.tracker.events")))
        game=read_member(rec,"replay.game.events")
    name="TownCannonTowerL3"
    xyz={}
    for i,unit in enumerate(placed):
        if unit.unit_type==name:
            x,y=unit.x*4096,unit.y*4096
            check(x==int(x) and y==int(y),"unexpected authored tower fractions")
            z,rem=terrain.sample(int(x),int(y))
            check(rem==0,"non-exact terrain sample")
            xyz[i,1]=(int(x),int(y),z)
    ends=lifetime_ends(tracker,set(xyz))
    births={(r["m_unitTagIndex"],r["m_unitTagRecycle"]):(r["m_unitTypeName"],r["m_x"],r["m_y"])
            for r in tracker if r["_eventid"]==1 and r["_gameloop"]==0}
    for key,(x,y,z) in xyz.items():
        check(births[key]==(name.encode(),x//4096,y//4096),"recorded birth mismatch")
    observed=Counter()
    ticks=[]
    for row in proto.decode_replay_game_events(game):
        target=get_target(row)
        if not target:
            continue
        key=components(target["m_tag"],18)
        t=row["_gameloop"]
        if key not in xyz or not 0<t<ends.get(key,float("inf")):
            continue
        point=target["m_snapshotPoint"]
        check(tuple(point[k] for k in ("x","y","z"))==xyz[key],"tower snapshot differs")
        observed[key]+=1
        if key==(0,1):
            ticks.append(t)
    # Signed, non-overflowing fixed point. Center common terrain to avoid dependence on absolute altitude.
    cases=0
    for base in (-4096,0,4096):
        for selected in (-8192,0,8192):
            for other in (-8192,0,8192):
                initial=base+selected
                stored=max(initial,min(base,0)+other)-selected
                check((stored==base)==(other-selected<=max(base,0)),"height discriminator")
                if other==selected:
                    check(stored==base,"same layer should cancel")
                cases+=1
    controls=sorted((check_current(f,a.stock) for f in a.controls),key=lambda r:r["sha256"])
    check({r["sha256"] for r in controls}==set(CONTROLS),"different control cohort")
    return dict(build=98858,historical_semantics=98348,tower=name,tower_count=len(xyz),target_controls=controls,
                terrain_map_sha256=sha256(raw).hexdigest(),stored_terrain_dimensions=[terrain.width,terrain.height],
                slot_zero_static_xyz_fixed4096=xyz[0,1],observed_tower_slots=len(observed),
                matching_source_snapshots=sum(observed.values()),matching_slot_zero_snapshots=len(ticks),
                first_slot_zero_snapshot_loop=min(ticks,default=None),last_slot_zero_snapshot_loop=max(ticks,default=None),
                native_windows=checks,initial_layer_handle_after_mask=0,initial_controller_pointer=0,
                conditional_row_layer_binding=["0x9bb3db","0xb7e410","0xb7e47b","0xb88450"],
                fresh_no_old_layer_skips_relative_height_adjustment="0xb88690",
                recovered_direct_call_chain=["0x9bb473","0x998610","0x998843","0x99b4a0"],
                ordinary_final_relative_height_write="0x99b806",layer_size_bytes=0x20414,
                missing_layer_pointer_fallback=2,comparison_cases=cases,raw_sync_grid_to_engine_all_layers_proven=False,
                slot_zero_current_runtime_layer_proven=False,new_live_activation_bits_verified=0)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("old","text","current","map","ten","stock"):
        p.add_argument(k,type=Path)
    p.add_argument("controls",type=Path,nargs=2)
    print(json.dumps(verify(p.parse_args()),indent=2))
