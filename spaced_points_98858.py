"""Assign sequences to complete point-only runs with a separated preceding close."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from historical_point_delta_98858 import distance2, RADIUS
from input_revive_windows_98858 import windows as revive_windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, history
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical
from slam_height_controls_98858 import heights
from snapshot_wire import terrain

BASE = (263954, "4c8a25a2bf5f12f3953b5f319ae175cf5a4ec5a527609d806d740fb13fe3bde2")
INDEX = (427234, "bda01a0bbd0cd8f131b71c1457c0cd1a2a08d0e8d5e8b13a92dba37baf4ecb5a")


def runs(items, parent, tracks):
    uses = Counter(e["m_sequence"] for _,e in items if e["_eventid"] in FAMILY)
    high = 0
    for j,(i,order) in enumerate(items):
        k = order["_eventid"]
        if k not in FAMILY:
            continue
        key = order["m_sequence"]
        fresh = (key or 0) > high
        high = max(high,key or 0)
        if (k!=27 or not j or not fresh or uses[key]!=1 or i not in parent or descriptor(order)!=LEGACY
                or set(order["m_data"])!={"TargetPoint"}):
            continue
        previous = items[j-1][1]
        if (previous.get("m_state")!=0 or order["_gameloop"]-previous["_gameloop"]<3):
            continue
        c = j+1
        while c<len(items) and items[c][1]["_eventid"]==104 and items[c][1]["m_sequence"] is None:
            c += 1
        if c==j+1 or c+1>=len(items):
            continue
        z,close = items[c]
        if z in parent or close.get("m_state")!=0 or close["m_sequence"] is not None:
            continue
        end = c+1
        pair = None
        if items[end][1]["_eventid"] in (104,105):
            pair=items[end]
            end += 1
        if end==len(items):
            continue
        b,following=items[end]
        q=following.get("m_sequence")
        if (following.get("m_state")!=2 or q!=key+1 or uses[q]!=1+int(bool(pair))
                or following["_gameloop"]<=close["_gameloop"]):
            continue
        if pair and (pair[0]+1!=b or pair[1]["m_sequence"]!=q or
                     pair[1]["_gameloop"]!=following["_gameloop"]):
            continue
        updates = [n for n,_ in items[j+1:c]]
        missing = [n for n in updates if n not in parent]
        if not missing or tracks.get(key)!=[i]+[n for n in updates if n in parent] or tracks.get(q):
            continue
        check(parent[i]==dict(order,m_cmdFlags=0x80108,m_vector=None),"Different point issuer")
        for n,r in items[j+1:c]:
            if n in parent:
                check(parent[n]==dict(r,m_sequence=key),"Changed projected update")
        yield items[j-1:end+1], [i,z,b,key,q,updates,missing]


def actor(items, choices, owner, states, conflicts):
    tag = divmod(next(iter(choices)),1<<18) if choices and len(choices)==1 else None
    check(tag is not None,"Unknown actor selection")
    lo,hi = items[0][1]["_gameloop"],items[-1][1]["_gameloop"]
    history = states[tag]
    living = at(history,lo)
    check(living and living[0]<lo and living[2:]==(owner,True) and living[1].startswith("Hero")
          and at(history,hi)==living,"Actor lifetime or ownership")
    check(all(hi<a or lo>b for a,b,*_ in conflicts.get(tag,())),"Unresolved current revive window")
    return living[1]


def verify_points(points, planes, gaps, offsets):
    previous = None
    for point in points:
        x,y,z = (point[s] for s in "xyz")
        samples=[]
        for plane in planes:
            check(0<=x<(plane.width-1)*4096 and 0<=y<(plane.height-1)*4096,"Point outside map")
            samples.append(heights(plane,x,y))
        check(samples[0]==samples[1],"Different terrain at the recorded aim point")
        if previous is not None:
            d=distance2(previous,point)
            check(d>RADIUS**2,"Below the recorded XY update threshold")
            gaps.append(d)
            offsets.append(z-samples[0][0])
        previous=point


def project(source, gate, wells, intervals, parent_dir, output):
    return project_runs(source,gate,wells,intervals,parent_dir,output,BASE,INDEX,runs)


def project_runs(source, gate, wells, intervals, parent_dir, output, base, index_pin, selector, accept=None):
    check(not output.exists(),"Use a fresh output directory")
    pinned(source,635140,SOURCE)
    binding=verify_map(gate,wells)
    planes=terrain(gate),terrain(wells)
    old,raw,users,_,conflicts=revive_windows(source,intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source")
    with closing(MPQArchive(source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    target=target_protocol()
    parent=read_parent(parent_dir,base,index_pin,target)
    tracks=defaultdict(lambda:defaultdict(list))
    for n,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(n)
    histories,frames=history(old,raw)
    additions,links,actors={},[],Counter()
    gaps,offsets=[],[]
    for u,items in histories.items():
        selected=set()
        by_order={}
        for i,r in items:
            k=r["_eventid"]
            if k in (25,29,101,102):
                selected=None
            if k==28 and r["m_controlGroupId"]==10:
                delta=r["m_delta"]
                if selected is not None or delta["m_removeMask"]=={"ZeroIndices":[]}:
                    survivors=remove_items(sorted(selected or ()),delta["m_removeMask"])
                    selected=set(survivors)|set(delta["m_addUnitTags"])
            if k==27:
                by_order[i]=selected
        for seq,link in selector(items,parent,tracks[u]):
            i,z,b,key,q,updates,missing=link
            body=seq[1:3+len(updates)]
            check(body[-1][0]==z and body[0][0]==i,"Wrong body")
            if accept is not None and not accept(body[0][1],by_order[i],states):
                continue
            actors[actor(body,by_order[i],users[u],states,conflicts)]+=1
            points=[body[0][1]["m_data"]["TargetPoint"],*[r["m_target"] for n,r in body[1:-1]]]
            verify_points(points,planes,gaps,offsets)
            for n,r in seq:
                prior,wire=frames[n]
                check(encode_physical(old,r,prior)==wire,"Source frame does not reproduce")
            for n,r in body[1:]:
                if n in parent:
                    continue
                check(n not in additions,"Overlapping runs")
                additions[n]=dict(r,m_sequence=key)
            links.append(link)
    check(links and additions,"No complete windows")
    rows=[additions[n] for n in sorted(additions)]
    ledger=[[n,additions[n]["_gameloop"],additions[n]["_eventid"]] for n in sorted(additions)]
    wire=encode_game_events(rows,target)
    native=delta_rows(rows,target)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in target.decode_replay_game_events(wire)]==rows,"Wire mismatch")
    index=json.dumps(ledger,separators=(",",":")).encode()
    anchors=json.dumps(sorted(links),separators=(",",":")).encode()
    report=dict(source=SOURCE,baseline=len(parent),geometry=binding,actors=actors,rows=len(rows),
                updates=len(rows)-len(links),closes=len(links),minimum_xy_squared=min(gaps),
                aim_minus_ground=[min(offsets),max(offsets)],aim_equal_ground=offsets.count(0),
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(index),
                ledger_sha256=digest(index),anchors_sha256=digest(anchors),
                state_two_translated=False,sync_added=0,playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issue-anchors.private.json").write_bytes(anchors)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent_dir","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
