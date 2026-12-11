"""Collect typed selection rows and first Dragon Knight owner transfers in physical recordings."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events, encode_tracker_events
from first_sync_selections import encode_frame, opening_members
from literal_inputs_98785 import check, digest, pinned
from match_selections import at, groups, mask_key, stream, timeline, WANTED
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def cases(path, build):
    p = load_protocol(41810) if build == 41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = header["m_version"]
        check((v["m_build"],v["m_baseBuild"],header["m_dataBuildNum"]) == (build,)*3, "Unexpected replay build")
        if build == 98858:
            check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong replay data root")
    players, wire, tracker = opening_members(path, p, build)
    tr = list(p.decode_replay_tracker_events(tracker))
    histories = timeline(tr)
    events, updates = stream(p, wire)
    return p, players, tr, histories, events, updates


def field_shape(row):
    d = row["m_delta"]
    return (row["m_controlGroupId"], d["m_subgroupIndex"], *mask_key(d["m_removeMask"]))


def control(job):
    path, key, size = job
    pinned(path,size,key)
    p, players, tr, histories, events, updates = cases(path, 98858)
    setup = {r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9 and r["m_userId"] in players}
    check(players == setup, "Tracker and lobby controller mismatch")
    activations = [r["_gameloop"] for r in tr if r.get("m_eventName")==b"DragonKnightActivated"]
    initial = {k for k,v in histories.items() if v[0][0:2]==(0,"VehicleDragon")}
    found, forms, delays, singletons = Counter(), Counter(), [], Counter()
    physical_bytes = 0
    for ordinal,row,prior,frame in events:
        check(encode_frame(row,prior,p)==frame, "Captured selection payload differs")
        physical_bytes += len(frame)
        tick, user = row["_gameloop"],row["_userid"]["m_userId"]
        shape = field_shape(row)
        forms[shape] += 1
        for group,tag in groups(row["m_delta"]):
            pair = divmod(tag,1<<22)
            state = at(histories.get(pair,()),tick)
            if not (state and state[0]<tick and state[3] and state[2]==players.get(user) and state[1] in WANTED):
                continue
            entry = (state[1],group["m_unitLink"],group["m_subgroupPriority"],group["m_intraSubgroupPriority"],group["m_count"])
            found[entry] += 1
            if len(row["m_delta"]["m_addUnitTags"])==1:
                singletons[(entry,shape)] += 1
            if pair in initial and activations and state[0]==activations[0] and state[1]=="VehicleDragon":
                delays.append(tick-activations[0])
    return dict(sha256=key,bytes=size,selection_frames=len(events),selection_bytes=physical_bytes,group_updates=updates,
                units=[[*k,n] for k,n in sorted(found.items())],masks=[[*k,n] for k,n in sorted(forms.items())],
                singleton_shapes=[[list(entry),list(shape),n] for (entry,shape),n in sorted(singletons.items())],
                first_vehicle_delays=delays)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("replays",nargs="+",type=Path)
    cli.add_argument("--jobs",type=int,default=3)
    a=cli.parse_args()
    declared=json.loads(a.manifest.read_bytes())
    indexed={digest(p.read_bytes()):p for p in a.replays}
    check(len(indexed)==len(a.replays)==19 and set(indexed)==set(declared),"Incomplete control cohort")
    with ProcessPoolExecutor(a.jobs) as pool:
        result=list(pool.map(control,[(indexed[k],k,declared[k]) for k in sorted(indexed)]))
    with a.output.open("xb") as file:
        file.write((json.dumps(result,indent=2)+"\n").encode())
    print([(r["sha256"][:8],r["selection_frames"],[e[0] for e in r["units"]],r["first_vehicle_delays"]) for r in result])
