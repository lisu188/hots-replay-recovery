"""Rebuild two-loop windows backwards and compare every byte, ordinal and link."""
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

BASE = (275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX = (436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")


def baseline(path,p):
    rows = p.decode_replay_game_events(pinned(path/"game-inputs.private.bin",*BASE))
    result = {}
    for (i,t,k),r in zip(json.loads(pinned(path/"ordinals.private.json",*INDEX)),rows,strict=True):
        check((t,k) == (r["_gameloop"],r["_eventid"]) and i not in result, "Invalid ledger")
        r.pop("_bits")
        result[i] = r
    check(len(result) == 26365 and list(result) == sorted(result),"Baseline coverage")
    return result


def reverse(rows,parent):
    high,uses,tracks = [0],defaultdict(list),defaultdict(list)
    for n,r in rows:
        key = r.get("m_sequence")
        if key:
            uses[key].append(n)
        if n in parent and parent[n].get("m_sequence"):
            tracks[parent[n]["m_sequence"]].append(n)
        high.append(max(high[-1],key or 0))
    for right in range(len(rows)-1,4,-1):
        n,r = rows[right]
        q = r.get("m_sequence")
        if not q or q <= 1:
            continue
        c = right-1
        if r["_eventid"] == 27:
            if uses[q] != [n] or (tracks[q] and tracks[q][0] != n):
                continue
            check(n not in parent or parent[n]["m_sequence"] == q,"Different next key")
        elif r.get("m_state") == 2 and not tracks[q]:
            idx,prior = rows[c]
            suffix = [n]
            if prior["_eventid"] in (104,105):
                if (prior["m_sequence"] != q or idx+1 != n or prior["_gameloop"] != r["_gameloop"]):
                    continue
                suffix.insert(0,idx)
                c -= 1
            if uses[q] != suffix:
                continue
        else:
            continue
        z,close = rows[c]
        if (z in parent or close.get("m_state") != 0 or close["m_sequence"] is not None
                or close["_gameloop"] > r["_gameloop"]):
            continue
        a = c-1
        while a >= 0 and rows[a][1]["_eventid"] == 104 and rows[a][1]["m_sequence"] is None:
            a -= 1
        if a < 2 or a+1 == c or any(k in parent for k,_ in rows[a+1:c]):
            continue
        i,order = rows[a]
        orig = q-1
        if (order["_eventid"] != 27 or i not in parent or order["m_sequence"] != orig
                or uses[orig] != [i] or tracks[orig] != [i] or orig <= high[a]
                or order["m_cmdFlags"] != 0x100108 or order["m_abil"] is not None
                or order["m_unitGroup"] is not None or order["m_otherUnit"] is not None
                or order["_gameloop"]-rows[a-1][1]["_gameloop"] != 2
                or rows[a-1][1].get("m_state") == 0 or not clean_prefix(rows,a)):
            continue
        j = a-1
        pending = 0
        ok = True
        while rows[j][1].get("m_state") != 0:
            b,event = rows[j]
            if event["_eventid"] == 27:
                if pending and (event["m_abil"]["m_abilLink"] not in (31,572) or event["m_cmdFlags"] != 256):
                    ok = False
                pending = 0
                j -= 1
            else:
                key = event["m_sequence"]
                if key <= high[j-1] or uses[key] != [b-1,b] or "TargetUnit" in order["m_data"]:
                    ok = False
                pending += 1
                j -= 2
        if not ok or pending:
            continue
        data = order["m_data"]
        if "TargetUnit" in data:
            src = data["TargetUnit"]
            x,y = divmod(src["m_tag"],1<<18)
            check((src["m_snapshotUnitLink"],src["m_targetUnitFlags"],src["m_timer"]) == (64,111,0),
                  "Different original unit")
            data = {"TargetUnit":dict(src,m_snapshotUnitLink=470,m_tag=(x<<22)|y)}
            point = src["m_snapshotPoint"]
        elif "TargetPoint" in data:
            point = data["TargetPoint"]
        else:
            continue
        check(parent[i] == dict(order,m_data=data,m_vector=None,m_cmdFlags=0x80108),"Parent issuer")
        updates = [idx for idx,_ in rows[a+1:c]]
        yield rows[a:c+1],point,[i,z,n,orig,q,updates,list(updates)]


def audit(source,gate,wells,intervals,parent,branch):
    p = target_protocol()
    base = baseline(parent,p)
    users = historical(source,base)
    old,_,players,_,conflicts = windows(source,intervals)
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    primary,states,owners = recorded_histories(tr),timeline(tr),OwnerHistory(tr)
    verify_map(gate,wells)
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    entries,links,distances,dz = {},[],[],[]
    classes = Counter()
    for u,items in users.items():
        actor = verify_actor(items,players.get(u),states,primary,owners,conflicts)
        for body,previous,link in reverse(items,base):
            check(actor(link[0],body[0][1]["_gameloop"],body[-1][1]["_gameloop"]),"Vehicle issuer")
            origin = next(iter(body[0][1]["m_data"]))
            check(height(grid,previous["x"],previous["y"]) is not None,"Initial coordinate")
            for idx,event in body[1:]:
                check(idx not in entries and idx not in base,"Overlap")
                if event["_eventid"] == 104:
                    point = event["m_target"]
                    d = (previous["x"]-point["x"])**2+(previous["y"]-point["y"])**2
                    ground = height(grid,point["x"],point["y"])
                    check(d > 65536 and ground is not None,"Coordinate")
                    distances.append(d)
                    dz.append(point["z"]-ground)
                    previous = point
                    classes[origin] += 1
                entries[idx] = dict(event,m_sequence=link[3])
            links.append(link)
    rows = [entries[i] for i in sorted(entries)]
    index = [[i,entries[i]["_gameloop"],entries[i]["_eventid"]] for i in sorted(entries)]
    links.sort()
    check(classes == {"TargetUnit":4,"TargetPoint":27} and len(links) == 22, "Coverage")
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ordinals = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    validate(rows,index,links,wire,ordinals,anchors,p)
    rejected = []
    for label in ("key","close","x","y","z","ordinal","start","stop","next","missing"):
        changed,ids,refs = deepcopy(rows),deepcopy(index),deepcopy(links)
        if label == "key":
            changed[0]["m_sequence"] += 1
        elif label == "close":
            next(r for r in changed if r["_eventid"] == 103)["m_state"] = 1
        elif label in ("x","y","z"):
            changed[0]["m_target"][label] ^= 1
        elif label == "ordinal":
            ids[0][0] += 1
        elif label == "missing":
            changed.pop()
        else:
            refs[0][("start","stop","next").index(label)] += 1
        try:
            validate(rows,index,links,encode_game_events(changed,p),compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted changed "+label)
    return dict(baseline=len(base),updates=classes,closes=len(links),minimum_xy_squared=min(distances),
                aim_minus_ground=[min(dz),max(dz)],wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_sha256=digest(ordinals),anchors_sha256=digest(anchors),rejected=rejected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
