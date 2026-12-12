"""Rebuild the order branch by segmenting per-tag histories at every snapshot change."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from itertools import groupby
import json
from pathlib import Path
import struct

from bracket_orders_98858 import BASE, LEDGER
from command_snapshot_owners import OwnerHistory
from fractional_unit_orders_98858 import ISSUES, UPDATES
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS

LINKS = (23784,"bbe919e0cdb7750c432b63037de39ad91b49d91ddbfa42a74e1bdd81cac47710")


def blocks(records):
    """A conflicting report anywhere on a tick excludes the entire tick."""
    run = []
    for _,same_tick in groupby(records,key=lambda item:item[1]):
        tick = list(same_tick)
        value = tick[0][4]
        conflict = any(r[4]!=value for r in tick)
        if run and (conflict or run[0][4]!=value):
            yield run
            run = []
        if not conflict:
            run.extend(tick)
    if run:
        yield run


def flat(grid,xyz):
    width,height = struct.unpack_from("<II",grid,8)
    x,y = xyz["x"]//4096,xyz["y"]//4096
    check(0<=x<width-1 and 0<=y<height-1,"Grid bounds")
    for v in (y,y+1):
        for u in (x,x+1):
            z, = struct.unpack_from("<h",grid,64+4*(v*width+u))
            check(16*z==xyz["z"],"Different terrain corner")


def recover(source,wells,issues,updates,parent,links):
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    refs = json.loads(pinned(links,*LINKS))
    evidence = json.loads(pinned(issues,*ISSUES))["confirmed_source_snapshot_types"]
    current = json.loads(pinned(updates,*UPDATES))["snapshot_witnesses"]
    old,p = load_protocol(41810),target_protocol()
    parent_raw = pinned(parent/"game-inputs.private.bin",*BASE)
    index = json.loads(pinned(parent/"ordinals.private.json",*LEDGER))
    occupied = {i:r for (i,t,k),r in zip(index,p.decode_replay_game_events(parent_raw),strict=True)
                if (r["_gameloop"],r["_eventid"])==(t,k)}
    check(len(occupied)==25259 and refs["build"]==98858,"Different parent or control build")
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc,"replay.game.events")
        tracker = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source member")
    states,owners = timeline(tracker),OwnerHistory(tracker)
    histories = defaultdict(list)
    candidates = {}
    bits = 0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        bits += r.pop("_bits")
        k = r["_eventid"]
        snap = r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if snap is None:
            continue
        histories[snap["m_tag"]].append((i,r["_gameloop"],r["_userid"]["m_userId"],k,snap))
        if k==27 and i not in occupied and r["m_abil"] is None:
            candidates[i] = r
    check(bits==len(raw)*8 and i==104256 and len(candidates)==657,"Partial source history")
    translated,checked,names = {},set(),Counter()
    for tag,items in histories.items():
        key = divmod(tag,1<<18)
        for span in blocks(items):
            orders = [(i,t,u) for i,t,u,k,_ in span if k==27]
            if len({u for i,t,u in orders})<3:
                continue
            for i,t,u in orders:
                if i not in candidates:
                    continue
                state = at(states.get(key,()),t)
                if not state or not state[1].startswith("Hero"):
                    continue
                choices = [(b-a,l,h,a,b) for l,a,v in orders if a<t and v!=u
                           for h,b,w in orders if b>t and w!=v and w!=u]
                if not choices:
                    continue
                _,left,right,a,b = min(choices)
                checked.update(j for j,tick,*_ in span if a<=tick<=b)
                r = candidates[i]
                src = r["m_data"]["TargetUnit"]
                name = state[1]
                check(state[0]<a and state[3] and state[2]==src["m_snapshotControlPlayerId"]==
                      src["m_snapshotUpkeepPlayerId"],"Tracker state or owner mismatch")
                for tick in range(a,b+1):
                    pair,status = owners.lookup(tag,tick,18)
                    check(at(states[key],tick)==state and pair==(state[2],state[2]) and
                          status in ("alive","revived"),"Life or owner boundary")
                flat(grid,src["m_snapshotPoint"])
                proof = refs["types"][name]
                count = [c["counts"].get(str(proof["link"]),0) for c in refs["controls"].values()]
                check(len(count)==57 and sum(count)==proof["orders"]>0 and
                      sum(bool(n) for n in count)==proof["files"]>0 and
                      evidence[name]["type_link"]==proof["link"] and current[name]["current_labelled_updates"]>0,
                      "Different current link witnesses")
                check((r["m_cmdFlags"],r["m_otherUnit"],r["m_unitGroup"],src["m_targetUnitFlags"],
                       src["m_timer"])==(0x100108,None,None,111,0),"Unexpected order fields")
                converted = dict(src,m_tag=(key[0]<<22)|key[1],m_snapshotUnitLink=proof["link"])
                check(occupied[right]["m_data"]=={"TargetUnit":converted},"Later target mismatch")
                translated[i] = dict(r,m_data={"TargetUnit":converted},m_cmdFlags=0x80108,m_vector=None)
                names[name] += 1
    ledger,native = [],[]
    prior = 0
    for i,r in sorted(translated.items()):
        ledger.append([i,r["_gameloop"],27])
        native.append(native_row(r,prior,p))
        prior = r["_gameloop"]
    check(len(native)==3 and len(checked)==25,"Different eligible population")
    wire = encode_game_events(native)
    check([f.event for f in iter_game_events(wire)]==native,"Native decode mismatch")
    return wire,json.dumps(ledger,separators=(",",":")).encode(),names,len(checked)


def verify(wire,index,branch):
    check((branch/"game-inputs.private.bin").read_bytes()==wire and
          (branch/"ordinals.private.json").read_bytes()==index,"Different detached order or index")


def audit(source,wells,issues,updates,parent,branch,links):
    wire,index,names,checked = recover(source,wells,issues,updates,parent,links)
    verify(wire,index,branch)
    return dict(added=sum(names.values()),targets=names,physical_frames=checked,wire_sha256=digest(wire),
                index_sha256=digest(index),current_ordinary_links=digest(links.read_bytes()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","wells","issues","updates","parent","branch"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--links",type=Path,default=Path(__file__).parent/"observations/paired-unit-links-98858.json")
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
