"""Recover held ability closes independently by walking backward from right boundaries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json

from audit_bounded_aim_98858 import validate, verify_actor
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

BASE = (280863,"5aa73848ec667d557767f07bee58c7d2b07a6d15bd27dcfbfe15a7133469f28d")
INDEX = (442408,"56807faa10491aec9aa320192076a2aac13ebb50237c9cad016a7a33775009ff")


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
    for j in range(len(rows)-1,2,-1):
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
        if last < 2 or close.get("m_state") != 0 or z in parent or close["m_sequence"] is not None:
            continue
        a = last-1
        i,order = rows[a]
        k = order.get("m_sequence")
        if (order["_eventid"] != 27 or i not in parent or not k or seen[k] != [i] or tracks[k] != [i]
                or high[a] >= k or order["m_cmdFlags"] != 0x100100 or order["m_abil"] is None
                or order["m_unitGroup"] is not None or order["m_otherUnit"] is not None
                or order["m_data"] != {"None":None} or q-k not in (1,2)):
            continue
        if q-k == 2 and (seen[k+1] or tracks[k+1]):
            continue
        src = order["m_abil"]
        new = {493:215,491:213,183:260,182:259,171:201,170:200}.get(src["m_abilLink"])
        if not new or src["m_abilCmdIndex"] or src["m_abilCmdData"] is not None:
            continue
        check(parent[i] == dict(order,m_abil=dict(src,m_abilLink=new),m_vector=None,m_cmdFlags=0x80100),
              "Held ability controls")
        left = a-1
        while left >= 0:
            previous = rows[left][1]
            if (previous["_eventid"] != 27 or previous["m_cmdFlags"] not in (256,2097408)
                    or previous["m_abil"] is None):
                break
            left -= 1
        if left < 0 or rows[left][1].get("m_state") != 0:
            continue
        if any((n not in parent or parent[n]["m_cmdFlags"] not in (256,1048832)
                or not parent[n]["m_abil"] or parent[n]["m_sequence"] != r["m_sequence"])
               for n,r in rows[left+1:a]):
            continue
        duration = close["_gameloop"]-order["_gameloop"]
        if (order["_gameloop"]-rows[a-1][1]["_gameloop"] < 3 or duration not in (1,2,3)
                or next_event["_gameloop"] <= close["_gameloop"]):
            continue
        # Reconstruct the exact modes with support from multiple distinct recordings.
        if left == a-1:
            if new != 215:
                continue
        elif new != 213 and not (new == 215 and q == k+1):
            continue
        yield rows[a:last+1],[i,z,b,k,q]


def audit(source,gate,wells,intervals,parent,branch,former):
    p = target_protocol()
    stream = p.decode_replay_game_events(pinned(parent/"game-inputs.private.bin",*BASE))
    baseline = {}
    for (n,t,k),r in zip(json.loads(pinned(parent/"ordinals.private.json",*INDEX)),stream,strict=True):
        check(n not in baseline and (t,k) == (r["_gameloop"],r["_eventid"]),"Parent index")
        r.pop("_bits")
        baseline[n] = r
    check(len(baseline) == 26715 and list(baseline) == sorted(baseline),"Parent coverage")
    old_keys = json.loads(pinned(former,1509,"4269180f419d365dfe1ec823d7bece2020b3048f62a13982d14b34acb94385a4"))
    previous = {i for i,t,k in old_keys if k == 103 and i in baseline and baseline[i]["_gameloop"] == t}
    check(len(previous) == 88,"Earlier close coverage")
    users = historical(source,baseline)
    old,_,players,_,conflicts = windows(source,intervals)
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    primary,states,owners = recorded_histories(tr),timeline(tr),OwnerHistory(tr)
    verify_map(gate,wells)
    selected,links,counts = {},[],Counter()
    for uid,items in users.items():
        actor = verify_actor(items,players[uid],states,primary,owners,conflicts)
        for body,link in reverse(items,baseline):
            name = actor(link[0],body[0][1]["_gameloop"],body[-1][1]["_gameloop"])
            if name is None:
                continue
            z,event = body[-1]
            check(z not in baseline and z not in selected,"Overlapping close")
            selected[z] = dict(event,m_sequence=link[3])
            counts["adjacent" if link[4] == link[3]+1 else "single_skip"] += 1
            links.append(link)
    check(len(selected) == 35 and len(links) == 35,"Recovered coverage")
    check(previous.isdisjoint(selected),"Earlier closure was repeated")
    links.sort()
    rows = [selected[n] for n in sorted(selected)]
    index = [[n,selected[n]["_gameloop"],selected[n]["_eventid"]] for n in sorted(selected)]
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ordinals = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    validate(rows,index,links,wire,ordinals,anchors,p)
    rejected = []
    for label in ("key","close","tick","user","issuer","ordinal","boundary","next","missing","foreign_close"):
        changed,ids,refs = deepcopy(rows),deepcopy(index),deepcopy(links)
        if label == "key":
            changed[0]["m_sequence"] += 1
        elif label == "close":
            next(r for r in changed if r["_eventid"] == 103)["m_state"] = 1
        elif label == "tick":
            changed[-1]["_gameloop"] += 1
        elif label == "user":
            changed[0]["_userid"]["m_userId"] ^= 1
        elif label == "issuer":
            refs[0][0] -= 1
        elif label == "ordinal":
            ids[0][0] += 1
        elif label == "missing":
            changed.pop()
        elif label == "foreign_close":
            refs[0][1] = refs[1][1]
        elif label == "boundary":
            refs[0][2] += 1
        else:
            refs[0][4] += 1
        try:
            validate(rows,index,links,encode_game_events(changed,p),compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    return dict(baseline=len(baseline),previous_in_parent=len(previous),prior_overlap=0,events=counts,intervals=len(links),wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_sha256=digest(ordinals),anchors_sha256=digest(anchors),rejected=rejected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent","branch","former"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
