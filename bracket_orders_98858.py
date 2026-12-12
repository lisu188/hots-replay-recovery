"""Re-encode recorded ordinary hero orders corroborated by two other issuing users."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from encoders import encode_game_events
from fractional_unit_orders_98858 import ISSUES, UPDATES
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_updates_98858 import OWNER_FIELDS, at, components, geometry, json_report, pack

BASE = (259379,"f42ee07e6a0ce03d8c8294e3d123a153f1cb2f95bb289c88ceca8d4c5c7de717")
LEDGER = (417485,"c267f83bc10a818cf780118971e679c6fa0cc2c1df66ad9f257661b052b2d316")


def bracket(records,tick,issuer,snapshot):
    """Include both boundary ticks in full, even outside the two endpoint ordinals."""
    peers = [(j,t,u) for j,t,u,k,s in records if k==27 and u!=issuer and s==snapshot]
    pairs = [(b-a,i,j,a,b) for i,a,u in peers if a<tick
             for j,b,v in peers if b>tick and u!=v]
    for _,i,j,a,b in sorted(pairs):
        span = [r for r in records if a<=r[1]<=b]
        if all(r[4]==snapshot for r in span):
            return i,j,a,b,span
    return None


def translate(src,lo,hi,geo,evidence,witnesses):
    owners,_,labels,reverse,selections,_,_,heroes,cut,plane = geo
    tag = src["m_tag"]
    key = components(tag,18)
    name,pair,predicted,physical = heroes[key]
    life = at(predicted,lo)
    check(hi<=cut and life and life[0]<lo and life[1],"Outside active hero interval")
    for tick in range(lo,hi+1):
        actual,status = owners.lookup(tag,tick,18)
        check(at(predicted,tick)==at(physical,tick)==life and actual==pair and
              status in ("alive","revived"),"Lifetime or ownership changes inside interval")
    xyz = src["m_snapshotPoint"]
    x,y,z = (xyz[k] for k in "xyz")
    check(0<=x<(plane.width-1)*4096 and 0<=y<(plane.height-1)*4096
          and plane.sample(x,y)==(z,0),"Terrain mismatch")
    link = src["m_snapshotUnitLink"]
    check(labels[name]==selections[name]=={link} and reverse[link]=={name},
          "Ambiguous source type")
    check(src==dict(m_tag=pack(*key,18),m_targetUnitFlags=111,m_timer=0,m_snapshotUnitLink=link,
                    m_snapshotPoint=xyz,**dict(zip(OWNER_FIELDS,pair))),"Unexpected snapshot fields")
    proof = evidence[name]
    check(proof["matched_implicit_issues"]>0 and proof["distinct_issue_replays"]>0 and
          witnesses[name]["current_labelled_updates"]>0 and
          proof["native_link_reference"]["link"]==proof["type_link"] and
          not proof["native_link_reference"]["observed_aliases"],"No current target witnesses")
    return name,dict(src,m_tag=pack(*key,22),m_snapshotUnitLink=proof["type_link"])


def project(a):
    old,p = load_protocol(41810),target_protocol()
    parent = read_parent(a.parent,BASE,LEDGER,p)
    evidence = json_report(a.issues,*ISSUES)["confirmed_source_snapshot_types"]
    updates = json_report(a.updates,*UPDATES)
    binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    check(binding==updates["map"],"Different map or timer evidence")
    with closing(MPQArchive(a.source)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==SOURCE_GAME_SHA256,"Different original game member")
    records,frames = defaultdict(list),{}
    candidates = []
    for i,(r,prev,frame) in enumerate(iter_frames(old,raw)):
        k = r["_eventid"]
        src = r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if src is None:
            continue
        tag,t,u = src["m_tag"],r["_gameloop"],r["_userid"]["m_userId"]
        records[tag].append((i,t,u,k,src))
        frames[i] = r,prev,frame
        if k==27 and i not in parent and r["m_abil"] is None:
            candidates.append((i,t,u,src))
    check(i==104256 and len(parent)==25259 and len(candidates)==657,"Input population differs")
    ledger,rows,intervals = [],[],[]
    counts = Counter()
    checked = set()
    for i,t,u,src in candidates:
        tag = src["m_tag"]
        if components(tag,18) not in geo[7]:
            continue
        window = bracket(records[tag],t,u,src)
        if not window:
            continue
        left,right,lo,hi,span = window
        name,snap = translate(src,lo,hi,geo,evidence,updates["snapshot_witnesses"])
        check(right in parent and parent[right]["m_data"]=={"TargetUnit":snap},
              "Projected later witness differs")
        for j,*_ in span:
            r,prev,wire = frames[j]
            check(encode_physical(old,r,prev)==wire,"Source witness does not round trip")
            checked.add(j)
        r = frames[i][0]
        check(r["m_cmdFlags"]==0x100108 and r["m_otherUnit"] is None and r["m_unitGroup"] is None
              and 1<=r["m_sequence"]<=2**32,"Different ordinary order")
        flags, = {delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
        check(flags==0x80108,"Different flags")
        rows.append(dict(strip(r),m_data={"TargetUnit":snap},m_cmdFlags=flags,m_vector=None))
        ledger.append([i,t,27])
        intervals.append([i,left,right,t-lo,hi-t,len(span)])
        counts[name] += 1
    check(len(rows)==3 and len(checked)==25,"Different bracket coverage")
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    wire = encode_game_events(rows,p)
    idx = json.dumps(ledger,separators=(",",":")).encode()
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Detached codec mismatch")
    result = dict(source=SOURCE,baseline=len(parent),withheld_implicit=len(candidates),added=len(rows),
                  targets=counts,intervals=intervals,physical_witness_frames=len(checked),
                  wire_bytes=len(wire),wire_sha256=digest(wire),index_bytes=len(idx),index_sha256=digest(idx),
                  cast_outcomes_verified=False,synchronization_verified=False,playback_verified=False)
    a.output.mkdir()
    (a.output/"game-inputs.private.bin").write_bytes(wire)
    (a.output/"ordinals.private.json").write_bytes(idx)
    (a.output/"receipt.json").write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","issues","updates","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(cli.parse_args())))
