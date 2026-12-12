"""Reconstruct whole point-only runs and their closes after a separated unit issue."""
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
from hero_snapshot_orders_98858 import selected_orders, mapped
from spaced_points_98858 import verify_points, actor
from input_revive_windows_98858 import windows as revive_windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, timeline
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

BASE = (271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX = (432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")
CONTROLS = "ccdc37708daf89d5143176ea85ac213ee0dc93a1d032d2e2850fc92f812093d9"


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
                or set(order["m_data"])!={"TargetUnit"}):
            continue
        previous = items[j-1][1]
        if (order["_gameloop"]-previous["_gameloop"]<3):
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
        if updates!=missing or tracks.get(key)!=[i] or tracks.get(q):
            continue
        src=order["m_data"]["TargetUnit"]
        index,recycle=divmod(src["m_tag"],1<<18)
        link=parent[i]["m_data"]["TargetUnit"]["m_snapshotUnitLink"]
        unit=dict(src,m_tag=(index<<22)|recycle,m_snapshotUnitLink=link)
        check(parent[i]==dict(order,m_data={"TargetUnit":unit},m_cmdFlags=0x80108,m_vector=None),
              "Different projected unit issuer")
        yield items[j-1:end+1], [i,z,b,key,q,updates,missing]


def target_life(src,lo,hi,states,conflicts,planes):
    tag=divmod(src["m_tag"],1<<18)
    living=at(states[tag],lo)
    check(living and living[0]<lo and living[3] and at(states[tag],hi)==living
          and living[2]==src["m_snapshotControlPlayerId"]==src["m_snapshotUpkeepPlayerId"]
          and src["m_targetUnitFlags"]==111 and src["m_timer"]==0,"Target life or owner")
    check(all(hi<a or lo>b for a,b,*_ in conflicts.get(tag,())),"Unresolved target revival")
    x,y,z=(src["m_snapshotPoint"][k] for k in "xyz")
    offset=4096 if living[1]=="HeroFaerieDragon" else 0
    check(all(heights(p,x,y)[0]+offset==z for p in planes),"Different unit elevation")
    return living[1]


def project(source, gate, wells, intervals, parent_dir, output, controls):
    raw=controls.read_bytes().replace(b"\r\n",b"\n")
    check(digest(raw)==CONTROLS,"Different masked unit controls")
    check(not output.exists(),"Use a fresh output directory")
    pinned(source,635140,SOURCE)
    binding=verify_map(gate,wells)
    planes=terrain(gate),terrain(wells)
    old,raw,users,_,conflicts=revive_windows(source,intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source")
    with closing(MPQArchive(source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    target=target_protocol()
    parent=read_parent(parent_dir,BASE,INDEX,target)
    tracks=defaultdict(lambda:defaultdict(list))
    for n,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(n)
    histories,frames=history(old,raw)
    additions,links,actors={},[],Counter()
    gaps,offsets=[],[]
    targets,boundaries=Counter(),Counter()
    for u,items in histories.items():
        by_order={i:(tag,anchor) for i,r,tag,anchor in selected_orders(items)}
        for seq,link in runs(items,parent,tracks[u]):
            i,z,b,key,q,updates,missing=link
            body=seq[1:3+len(updates)]
            check(body[-1][0]==z and body[0][0]==i,"Wrong body")
            tag,anchor=by_order[i]
            check(tag and anchor in parent and mapped(tag,parent[anchor],u),"Missing projected selection")
            actors[actor(body,{(tag[0]<<18)|tag[1]},users[u],states,conflicts)]+=1
            src=body[0][1]["m_data"]["TargetUnit"]
            name=target_life(src,body[0][1]["_gameloop"],body[-1][1]["_gameloop"],states,conflicts,planes)
            targets[name]+=1
            boundaries["bare" if seq[-2][0]==z else str(seq[-2][1]["_eventid"])]+=1
            points=[src["m_snapshotPoint"],*[r["m_target"] for n,r in body[1:-1]]]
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
    check(len(parent)==26125 and len(links)==14 and len(additions)==38,"Unexpected complete windows")
    rows=[additions[n] for n in sorted(additions)]
    ledger=[[n,additions[n]["_gameloop"],additions[n]["_eventid"]] for n in sorted(additions)]
    wire=encode_game_events(rows,target)
    native=delta_rows(rows,target)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in target.decode_replay_game_events(wire)]==rows,"Wire mismatch")
    index=json.dumps(ledger,separators=(",",":")).encode()
    anchors=json.dumps(sorted(links),separators=(",",":")).encode()
    report=dict(source=SOURCE,baseline=len(parent),geometry=binding,actors=actors,rows=len(rows),
                controls=CONTROLS,targets=targets,boundaries=boundaries,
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
    cli.add_argument("--controls",type=Path,
                     default=Path(__file__).parent/"observations"/"unit-point-controls-98858.json")
    print(json.dumps(project(**vars(cli.parse_args()))))
