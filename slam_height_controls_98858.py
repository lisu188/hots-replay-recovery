"""Measure fractional snapshot heights against two-stage fixed-point interpolation."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import json
import struct
from concurrent.futures import ProcessPoolExecutor
from argparse import ArgumentParser

from command_authored_xy import get_target
from literal_inputs_98785 import digest, check, native_row
from native_game_events import encode_game_events as native_encode
from native_controls_98858 import ROOT, EXPECTED
from opening_birth_wire import target_protocol
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from unit_issues_98785 import identity, OwnerHistory, timeline, OWNER_FIELDS, terrain
from repair_r8_command_sequences import iter_frames


def heights(plane,x,y):
    base,rem = plane.sample(x,y)
    i,u = divmod(x,4096)
    j,v = divmod(y,4096)
    a,b,c,d = [16*struct.unpack_from("<H",plane.raw,64+4*((j+dy)*plane.width+i+dx))[0]
               for dx,dy in ((0,0),(1,0),(0,1),(1,1))]
    def lerp(lo,hi,t):
        return lo+((hi-lo)*t//4096)
    xy = lerp(lerp(a,b,u),lerp(c,d,u),v)
    yx = lerp(lerp(a,c,v),lerp(b,d,v),u)
    return xy,base,yx,rem


def measure(job):
    path,stock = job
    sha = digest(path.read_bytes())
    check(sha in EXPECTED and path.stat().st_size==EXPECTED[sha],"Unknown Dragon Shire capture")
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[98858]*3 and
              head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native game")
        wire = read_member(arc,"replay.game.events")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        det = p.decode_replay_details(read_member(arc,"replay.details"))
    check(det["m_cacheHandles"][-1][8:].hex()==digest(stock.read_bytes()),"Wrong geometry")
    plane = terrain(stock)
    states,owners = timeline(tracker),OwnerHistory(tracker)
    counts = Counter()
    types = Counter()
    unique = set()
    for i,(r,prev,frame) in enumerate(iter_frames(p,wire)):
        t = get_target(r)
        if not t:
            continue
        live = identity(r["_gameloop"],t["m_tag"],states,owners,22)
        if not live or live[2]!=tuple(t[field] for field in OWNER_FIELDS) or not live[1].startswith("Hero"):
            continue
        x,y,z = [t["m_snapshotPoint"][k] for k in "xyz"]
        try:
            xy,base,yx,rem = heights(plane,x,y)
        except ValueError as exc:
            if str(exc)!="Unverified sign of terrain height":
                raise
            counts["unsupported_signed_sample"]+=1
            continue
        if not rem:
            continue
        check(native_encode([native_row(r,prev,p)])==frame,"Current physical frame differs")
        counts["fractional"]+=1
        counts["xy"]+=int(xy==z)
        counts["single"]+=int(base==z)
        counts["yx"]+=int(yx==z)
        if xy==z:
            counts["against_single"]+=int(base!=z)
            counts["against_yx"]+=int(yx!=z)
            types[live[1]]+=1
            unique.add((x,y,z))
        if z in (base,yx) and z!=xy:
            counts["alternative_only"]+=1
    return sha,dict(counts=counts,exact_by_type=types,unique_matching_positions=len(unique))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stock",type=Path)
    cli.add_argument("refs",nargs="+",type=Path)
    cli.add_argument("--out",required=True,type=Path)
    a=cli.parse_args()
    with ProcessPoolExecutor(max_workers=2) as pool:
        for sha,row in pool.map(measure,[(path,a.stock) for path in a.refs]):
            print(sha[:8],row,flush=True)
            (a.out/(sha+".json")).write_bytes((json.dumps(row,indent=2,sort_keys=True)+"\n").encode())
