"""Recover complete point runs after ordinary unit orders from physical state-two boundaries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

from audit_single_prefix_98858 import compact, compare, historical
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol

BASE = (271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX = (432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")


def baseline(path,p):
    wire = pinned(path/"game-inputs.private.bin",*BASE)
    ledger = json.loads(pinned(path/"ordinals.private.json",*INDEX))
    result = {}
    for (i,t,k),r in zip(ledger,p.decode_replay_game_events(wire),strict=True):
        check((r["_gameloop"],r["_eventid"])==(t,k) and i not in result,"Different parent identity")
        r.pop("_bits")
        result[i] = r
    check(len(result)==26125 and list(result)==sorted(result),"Different parent order")
    return result


def recover(users,parent):
    selected,links,distances = {},[],[]
    for rows in users.values():
        original,projected = defaultdict(list),defaultdict(list)
        highs = []
        high = 0
        for i,r in rows:
            highs.append(high)
            if r["_eventid"] in (27,103,104,105):
                q = r["m_sequence"]
                if q is not None:
                    original[q].append(i)
                    high = max(q,high)
                if i in parent:
                    projected[parent[i]["m_sequence"]].append(i)
        for j in range(len(rows)-1,3,-1):
            b,boundary = rows[j]
            if boundary["_eventid"]!=103 or boundary["m_state"]!=2 or not boundary["m_sequence"]:
                continue
            q = boundary["m_sequence"]
            key = q-1
            z = j-1
            i,r = rows[z]
            paired = r["_eventid"] in (104,105)
            if paired:
                if i+1!=b or r["m_sequence"]!=q or r["_gameloop"]!=boundary["_gameloop"]:
                    continue
                z -= 1
            c,close = rows[z]
            if (close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None
                    or c in parent or close["_gameloop"]>=boundary["_gameloop"]):
                continue
            pos = z-1
            while pos>=0 and rows[pos][1]["_eventid"]==104 and rows[pos][1]["m_sequence"] is None:
                pos -= 1
            if pos<1 or pos==z-1:
                continue
            a,order = rows[pos]
            _,left = rows[pos-1]
            if (order["_gameloop"]-left["_gameloop"]<3
                    or order["_eventid"]!=27 or a not in parent or order["m_sequence"]!=key or highs[pos]>=key
                    or order["m_cmdFlags"]!=0x100108 or set(order["m_data"])!={"TargetUnit"}
                    or any(order.get(f) is not None for f in ("m_abil","m_unitGroup","m_otherUnit","m_vector"))):
                continue
            points = rows[pos+1:z]
            if (original[key]!=[a] or original[q]!=([i,b] if paired else [b]) or
                    projected[key]!=[a] or projected[q] or any(n in parent for n,_ in points)):
                continue
            src = order["m_data"]["TargetUnit"]
            now = parent[a]["m_data"]["TargetUnit"]
            check(divmod(now["m_tag"],1<<22)==divmod(src["m_tag"],1<<18),"Unit tag")
            old = dict(now,m_snapshotUnitLink=src["m_snapshotUnitLink"],m_tag=src["m_tag"])
            restored = dict(parent[a],m_data={"TargetUnit":old},m_cmdFlags=0x100108)
            check(restored.pop("m_vector") is None and parent[a]["m_cmdFlags"]==0x80108
                  and restored==order,"Changed unit issuer")
            previous = src["m_snapshotPoint"]
            updates,new = [],[]
            for idx,event in points:
                point = event["m_target"]
                d = sum((point[k]-previous[k])**2 for k in ("x","y"))
                check(d>256**2,"Too short a point update")
                distances.append(d)
                previous = point
                updates.append(idx)
                translated = dict(event,m_sequence=key)
                check(idx not in selected,"Duplicate point")
                selected[idx] = translated
                new.append(idx)
            check(c not in selected,"Duplicate close")
            selected[c] = dict(close,m_sequence=key)
            links.append([a,c,b,key,q,updates,new])
    rows = [selected[i] for i in sorted(selected)]
    ledger = [[i,selected[i]["_gameloop"],selected[i]["_eventid"]] for i in sorted(selected)]
    return rows,ledger,sorted(links),distances


def validate(rows,ledger,links,data,index,anchors,p):
    check(anchors==compact(links),"Different issuer or point links")
    compare(rows,ledger,data,index,p)


def audit(source,parent,branch):
    p = target_protocol()
    base = baseline(parent,p)
    rows,ledger,links,distances = recover(historical(source,base),base)
    wire = (branch/"game-inputs.private.bin").read_bytes()
    idx = (branch/"ordinals.private.json").read_bytes()
    refs = (branch/"issue-anchors.private.json").read_bytes()
    validate(rows,ledger,links,wire,idx,refs,p)
    count = Counter(r["_eventid"] for r in rows)
    check(count=={103:14,104:24} and len(links)==14 and len(distances)==24,"Different coverage")
    rejected = []
    for label in ("key","point_x","point_z","state","user","missing","ordinal","prior","next","updates"):
        changed,ids,anchors = deepcopy(rows),deepcopy(ledger),deepcopy(links)
        if label=="key":
            changed[0]["m_sequence"] += 1
        elif label.startswith("point"):
            changed[0]["m_target"][label[-1]] ^= 1
        elif label=="state":
            next(r for r in changed if r["_eventid"]==103)["m_state"] = 1
        elif label=="user":
            changed[0]["_userid"]["m_userId"] ^= 1
        elif label=="missing":
            changed.pop()
        elif label=="ordinal":
            ids[0][0] += 1
        elif label=="updates":
            anchors[0][-1].pop()
        else:
            anchors[0][0 if label=="prior" else 2] += 1
        try:
            validate(rows,ledger,links,encode_game_events(changed,p),compact(ids),compact(anchors),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    return dict(baseline=len(base),closes=count[103],points=count[104],minimum_squared_delta=min(distances),
                lengths=sorted(len(ref[-1]) for ref in links),wire_bytes=len(wire),
                wire_sha256=digest(wire),index_sha256=digest(idx),anchors_sha256=digest(refs),rejected=rejected)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
