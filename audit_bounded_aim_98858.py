"""Reconstruct complete point runs by walking backwards from unkeyed state-zero events."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json

from audit_hero_snapshot_orders_98858 import height, selection
from audit_single_prefix_98858 import compact, compare, historical
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from hero_camera_lifetimes import recorded_histories
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_sessions_98858 import verify_map

BASE = (271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX = (432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")
FAMILY = {27,103,104,105}


def baseline(path,p):
    game = pinned(path/"game-inputs.private.bin",*BASE)
    index = json.loads(pinned(path/"ordinals.private.json",*INDEX))
    result = {}
    for (i,t,k),r in zip(index,p.decode_replay_game_events(game),strict=True):
        check(i not in result and (t,k) == (r["_gameloop"],r["_eventid"]), "Parent identity")
        r.pop("_bits")
        result[i] = r
    check(len(result) == 26125 and sorted(result) == list(result), "Parent order")
    return result


def clean_prefix(rows,pos):
    """Consume preceding pairs backwards. An earlier explicit order must justify each chain."""
    need_order = False
    j = pos-1
    while j >= 0:
        idx,r = rows[j]
        if r["_eventid"] == 27 and r["m_abil"] is not None and r["m_cmdFlags"] in (256,2097408):
            need_order = False
            j -= 1
            continue
        if r["_eventid"] != 103:
            return False
        if r["m_state"] == 0:
            return not need_order
        if r["m_state"] != 1 or not j or not r["m_sequence"]:
            return False
        n,target = rows[j-1]
        if (n+1 != idx or target["_eventid"] not in (104,105)
                or target["m_sequence"] != r["m_sequence"] or target["_gameloop"] != r["_gameloop"]):
            return False
        need_order = True
        j -= 2
    return False


def intervals(rows,parent):
    original,projected = defaultdict(list),defaultdict(list)
    high = [0]
    for i,r in rows:
        key = r.get("m_sequence") if r["_eventid"] in FAMILY else None
        if key:
            original[key].append(i)
        if i in parent and parent[i]["_eventid"] in FAMILY:
            projected[parent[i]["m_sequence"]].append(i)
        high.append(max(high[-1],key or 0))
    for c in range(len(rows)-2,2,-1):
        z,close = rows[c]
        if (z in parent or close["_eventid"] != 103 or close["m_state"] != 0
                or close["m_sequence"] is not None):
            continue
        a = c-1
        while a >= 0 and rows[a][1]["_eventid"] == 104 and rows[a][1]["m_sequence"] is None:
            a -= 1
        if a < 1 or a == c-1:
            continue
        i,order = rows[a]
        prior = rows[a-1][1]
        if (i not in parent or order["_eventid"] != 27 or order["m_cmdFlags"] != 0x100108
                or set(order["m_data"]) != {"TargetPoint"}
                or any(order.get(f) is not None for f in ("m_abil","m_otherUnit","m_unitGroup","m_vector"))
                or order["_gameloop"]-prior["_gameloop"] < 3 or not clean_prefix(rows,a)):
            continue
        key = order["m_sequence"]
        if (not key or key <= high[a] or original[key] != [i] or projected[key] != [i]
                or any(idx in parent for idx,_ in rows[a+1:c])):
            continue
        q = key+1
        n,next_event = rows[c+1]
        if next_event["_gameloop"] < close["_gameloop"] or next_event.get("m_sequence") != q:
            continue
        if next_event["_eventid"] == 27:
            if original[q] != [n] or (projected[q] and projected[q][0] != n):
                continue
            check(n not in parent or parent[n]["m_sequence"] == q, "Projected successor differs")
            trigger = "order"
        else:
            group = [n]
            if next_event["_eventid"] in (104,105):
                if c+2 >= len(rows):
                    continue
                n,manager = rows[c+2]
                if (group[0]+1 != n or manager["_gameloop"] != next_event["_gameloop"]
                        or manager.get("m_sequence") != q):
                    continue
                group.append(n)
                next_event = manager
            if (next_event["_eventid"] != 103 or next_event["m_state"] != 2
                    or original[q] != group or projected[q]):
                continue
            trigger = "pair" if len(group) == 2 else "activation"
        check(parent[i] == dict(order,m_vector=None,m_cmdFlags=0x80108), "Issuer changed")
        updates = [idx for idx,_ in rows[a+1:c]]
        yield rows[a:c+1], [i,z,n,key,q,updates,list(updates)], trigger


def verify_actor(rows,owner,states,primary,owners,conflicts):
    selected,actors = (),{}
    for i,r in rows:
        k = r["_eventid"]
        if k in (25,29,101,102):
            selected = None
        elif k == 28 and r["m_controlGroupId"] == 10:
            selected = selection(selected,r["m_delta"])
        elif k == 27 and selected and len(selected) == 1:
            actors[i] = selected[0]

    def actor(i,start,end):
        check(i in actors, "Nonunique caster")
        tag = divmod(actors[i],1<<18)
        live = at(states.get(tag,()),start)
        if tag not in primary and live and live[1] == "VehicleDragon":
            return None
        check(tag in primary and primary[tag][0] == owner, "Unbound primary")
        name = primary[tag][1].decode("ascii")
        check(live and live[0] < start and live[1:] == (name,owner,True)
              and live == at(states[tag],end), "Primary transition")
        for t in (start,end):
            pair,status = owners.lookup(actors[i],t,18)
            check(pair and pair[0] == owner and status in ("alive","revived"), "Issuer generation")
        check(not any(a <= end and start <= b for a,b,*_ in conflicts.get(tag,())), "Revive conflict")
        return name
    return actor


def recover(source,gate,wells,intervals_file,parent):
    users = historical(source,parent)
    old,_,players,_,conflicts = windows(source,intervals_file)
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    primary,states,owners = recorded_histories(tr),timeline(tr),OwnerHistory(tr)
    verify_map(gate,wells)
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    chosen,links,distances,dz = {},[],[],[]
    actors,triggers = Counter(),Counter()
    for uid,rows in users.items():
        actor = verify_actor(rows,players.get(uid),states,primary,owners,conflicts)
        for body,link,trigger in intervals(rows,parent):
            t = body[0][1]["_gameloop"]
            stop = body[-1][1]["_gameloop"]
            name = actor(link[0],t,stop)
            if name is None:
                continue
            actors[name] += 1
            triggers[trigger] += 1
            prev = body[0][1]["m_data"]["TargetPoint"]
            check(height(grid,prev["x"],prev["y"]) is not None, "Issuer outside terrain")
            for idx,event in body[1:]:
                check(idx not in chosen and idx not in parent, "Overlap")
                if event["_eventid"] == 104:
                    point = event["m_target"]
                    d = sum((point[k]-prev[k])**2 for k in ("x","y"))
                    ground = height(grid,point["x"],point["y"])
                    check(d > 256**2 and ground is not None, "Update distance or terrain")
                    distances.append(d)
                    dz.append(point["z"]-ground)
                    prev = point
                chosen[idx] = dict(event,m_sequence=link[3])
            links.append(link)
    rows = [chosen[i] for i in sorted(chosen)]
    index = [[i,chosen[i]["_gameloop"],chosen[i]["_eventid"]] for i in sorted(chosen)]
    return rows,index,sorted(links),actors,triggers,distances,dz


def validate(rows,index,links,wire,ordinals,anchors,p):
    check(anchors == compact(links), "Changed issuer, close or successor")
    compare(rows,index,wire,ordinals,p)


def audit(source,gate,wells,intervals_file,parent,branch):
    p = target_protocol()
    base = baseline(parent,p)
    rows,index,links,actors,triggers,distances,dz = recover(source,gate,wells,intervals_file,base)
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ordinals = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    validate(rows,index,links,wire,ordinals,anchors,p)
    check(len(links) == 28 and len(distances) == 138 and len(rows) == 166, "Coverage")
    rejected = []
    for name in ("key","x","y","z","close","user","missing","ordinal","issue","boundary","points"):
        changed,ids,refs = deepcopy(rows),deepcopy(index),deepcopy(links)
        if name == "key":
            changed[0]["m_sequence"] += 1
        elif name in ("x","y","z"):
            changed[0]["m_target"][name] ^= 1
        elif name == "close":
            next(r for r in changed if r["_eventid"] == 103)["m_state"] = 1
        elif name == "user":
            changed[0]["_userid"]["m_userId"] ^= 1
        elif name == "missing":
            changed.pop()
        elif name == "ordinal":
            ids[0][0] += 1
        elif name == "points":
            refs[0][-1].pop()
        else:
            refs[0][0 if name == "issue" else 2] += 1
        try:
            validate(rows,index,links,encode_game_events(changed,p),compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted modified "+name)
    return dict(source=SOURCE,baseline=len(base),actors=actors,triggers=triggers,updates=len(distances),
                closes=len(links),lengths=sorted(len(ref[-1]) for ref in links),minimum_xy_squared=min(distances),
                aim_minus_ground=[min(dz),max(dz)],aim_equal_ground=dz.count(0),
                wire_bytes=len(wire),wire_sha256=digest(wire),index_sha256=digest(ordinals),
                anchors_sha256=digest(anchors),rejected=rejected,playback_verified=False,sync_added=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals_file","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
