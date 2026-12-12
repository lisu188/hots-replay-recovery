"""Recover successive point sessions by scanning backward from physical right boundaries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json

from audit_bounded_aim_98858 import clean_prefix, validate, verify_actor
from audit_hero_snapshot_orders_98858 import height
from audit_single_prefix_98858 import compact, historical
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from hero_camera_lifetimes import recorded_histories
from input_revive_windows_98858 import windows
from literal_inputs_98785 import check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_sessions_98858 import verify_map

BASE = (279675,"9cbbaf7d1114c20d37dbe1eefae943829331df8a19fd92c00793a4c53830fc04")
INDEX = (441104,"638e7ed74e1af17c33fea9087caf82478c7215e5a9994c0d252ce28e8c6eb67e")


def reverse(rows,parent):
    seen,tracks = defaultdict(list),defaultdict(list)
    high = [0]
    for i,r in rows:
        key = r.get("m_sequence")
        if key:
            seen[key].append(i)
        if i in parent and parent[i].get("m_sequence"):
            tracks[parent[i]["m_sequence"]].append(i)
        high.append(max(high[-1],key or 0))
    for j in range(len(rows)-1,3,-1):
        b,next_event = rows[j]
        q = next_event.get("m_sequence")
        if not q or q <= 1:
            continue
        last = j-1
        if next_event["_eventid"] == 27:
            if seen[q] != [b] or (tracks[q] and tracks[q][0] != b):
                continue
            check(b not in parent or parent[b]["m_sequence"] == q,"Next order")
        elif next_event.get("m_state") == 2 and not tracks[q]:
            n,prior = rows[last]
            if prior["_eventid"] in (104,105):
                if (seen[q] != [n,b] or n+1 != b or prior["_gameloop"] != next_event["_gameloop"]):
                    continue
                last -= 1
            elif seen[q] != [b]:
                continue
        else:
            continue
        z,close = rows[last]
        if close.get("m_state") != 0 or z in parent or close["m_sequence"] is not None:
            continue
        a = last-1
        while a >= 0 and rows[a][1]["_eventid"] == 104 and rows[a][1]["m_sequence"] is None:
            a -= 1
        if a < 2 or a == last-1:
            continue
        issuer,order = rows[a]
        k = order.get("m_sequence")
        if (order["_eventid"] != 27 or issuer not in parent or not k or seen[k] != [issuer] or high[a] >= k
                or order["m_cmdFlags"] != 0x100108 or order["m_abil"] is not None
                or order["m_unitGroup"] is not None or order["m_otherUnit"] is not None
                or set(order["m_data"]) != {"TargetPoint"}):
            continue
        if q <= k or any(k < n < q for n in seen.keys() | tracks.keys()):
            continue
        held = rows[a-1][1].get("m_state") == 0
        if held:
            if a < 3 or rows[a-1][1]["m_sequence"] is not None or q-k > 2:
                continue
            n,r = rows[a-2]
            if (r["_eventid"] != 27 or seen[k-1] != [n] or high[a-2] >= k-1 or r["m_cmdFlags"] != 1048832
                    or r["m_abil"] is None or r["m_otherUnit"] is not None or r["m_unitGroup"] is not None
                    or r["m_data"] != {"None":None}):
                continue
            pos = a-3
            while pos >= 0 and rows[pos][1]["_eventid"] == 27 and rows[pos][1]["m_abil"] is not None and rows[pos][1]["m_cmdFlags"] in (256,2097408):
                pos -= 1
            if pos < 0 or rows[pos][1].get("m_state") != 0:
                continue
        else:
            if q-k != 2 or not clean_prefix(rows,a):
                continue
            pos = a-1
            while rows[pos][1].get("m_state") != 0:
                n,r = rows[pos]
                if r.get("m_state") == 1:
                    seq = r["m_sequence"]
                    if seq <= high[pos-1] or seen[seq] != [n-1,n]:
                        break
                pos -= 1
            if rows[pos][1].get("m_state") != 0:
                continue
        points = [n for n,_ in rows[a+1:last]]
        missing = [n for n in points if n not in parent]
        if tracks[k] != [issuer]+[n for n in points if n in parent]:
            continue
        check(parent[issuer] == dict(order,m_cmdFlags=0x80108,m_vector=None),"Initial point order")
        yield rows[a:last+1],order["m_data"]["TargetPoint"],[issuer,z,b,k,q,points,missing]


def audit(source,gate,wells,intervals,parent,branch):
    p = target_protocol()
    stream = p.decode_replay_game_events(pinned(parent/"game-inputs.private.bin",*BASE))
    baseline = {}
    for (n,t,k),r in zip(json.loads(pinned(parent/"ordinals.private.json",*INDEX)),stream,strict=True):
        check(n not in baseline and (t,k) == (r["_gameloop"],r["_eventid"]),"Parent index")
        r.pop("_bits")
        baseline[n] = r
    check(len(baseline) == 26639 and list(baseline) == sorted(baseline),"Parent coverage")
    users = historical(source,baseline)
    old,_,players,_,conflicts = windows(source,intervals)
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    primary,states,owners = recorded_histories(tr),timeline(tr),OwnerHistory(tr)
    verify_map(gate,wells)
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    selected,links,deltas,dz = {},[],[],[]
    counts = Counter()
    for uid,items in users.items():
        actor = verify_actor(items,players[uid],states,primary,owners,conflicts)
        for body,pt,link in reverse(items,baseline):
            name = actor(link[0],body[0][1]["_gameloop"],body[-1][1]["_gameloop"])
            if name is None:
                continue
            check(height(grid,pt["x"],pt["y"]) is not None,"Initial coordinate")
            for idx,event in body[1:]:
                if event["_eventid"] == 104:
                    q = event["m_target"]
                    distance = sum((pt[c]-q[c])**2 for c in "xy")
                    ground = height(grid,q["x"],q["y"])
                    check(distance > 65536 and ground is not None,"Update position")
                    deltas.append(distance)
                    dz.append(q["z"]-ground)
                    pt = q
                candidate = dict(event,m_sequence=link[3])
                if idx in baseline:
                    check(candidate == baseline[idx],"Conflicting prior point")
                    counts["retained"] += 1
                    continue
                check(idx not in selected,"Duplicate")
                selected[idx] = candidate
                counts["skip" if link[4] == link[3]+2 else "adjacent"] += 1
            links.append(link)
    check(len(links) == 31 and len(selected) == 59 and len(deltas) == 58,"Coverage")
    links.sort()
    rows = [selected[n] for n in sorted(selected)]
    index = [[n,selected[n]["_gameloop"],selected[n]["_eventid"]] for n in sorted(selected)]
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ordinals = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    validate(rows,index,links,wire,ordinals,anchors,p)
    rejected = []
    for label in ("key","close","x","y","z","ordinal","inserted_key","next","missing","retained"):
        changed,ids,refs = deepcopy(rows),deepcopy(index),deepcopy(links)
        if label == "key":
            changed[0]["m_sequence"] += 1
        elif label == "close":
            next(r for r in changed if r["_eventid"] == 103)["m_state"] = 1
        elif label in ("x","y","z"):
            next(r for r in changed if r["_eventid"] == 104)["m_target"][label] ^= 1
        elif label == "ordinal":
            ids[0][0] += 1
        elif label == "missing":
            changed.pop()
        elif label == "inserted_key":
            next(r for r in refs if r[4] == r[3]+2)[4] -= 1
        elif label == "retained":
            next(r for r in refs if len(r[-1]) < len(r[-2]))[-2].pop()
        else:
            refs[0][2] += 1
        try:
            validate(rows,index,links,encode_game_events(changed,p),compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    return dict(baseline=len(baseline),events=counts,intervals=len(links),minimum_xy_squared=min(deltas),
                aim_minus_ground=[min(dz),max(dz)],wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_sha256=digest(ordinals),anchors_sha256=digest(anchors),rejected=rejected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
