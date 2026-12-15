"""Rebuild omitted closes backwards from physical state-two boundaries on TEN."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

from audit_single_prefix_98858 import compact, compare, historical
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol
from ordinary_intervals_98858 import BASE, INDEX


UNIT_BASE = (281920, "3fa8de3e72dc5408378cf010650f95aa67efa209fd9ebf4837b60c01db0048f4")
UNIT_INDEX = (443566, "8a84f4ac9bf8908ffb334226a51e78f2dfbc69dcf0ec8bca4b6295927e818882")


def parent_rows(path,p,unit=False):
    base,index_pin = (UNIT_BASE,UNIT_INDEX) if unit else (BASE,INDEX)
    wire = pinned(path/"game-inputs.private.bin",*base)
    index = json.loads(pinned(path/"ordinals.private.json",*index_pin))
    result = {}
    for (i,t,k),r in zip(index,p.decode_replay_game_events(wire),strict=True):
        check((r["_gameloop"],r["_eventid"])==(t,k) and i not in result,"Different parent identity")
        r.pop("_bits")
        result[i] = r
    check(len(result)==(26784 if unit else 25293) and list(result)==sorted(result),"Different parent order")
    return result


def recover(users,parent,*,unit=False):
    new = {}
    ends = Counter()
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
        for j in range(len(rows)-1,1,-1):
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
            while pos>=0 and rows[pos][1]["_eventid"] in (104,105) and rows[pos][1]["m_sequence"] is None:
                pos -= 1
            if pos<0:
                continue
            a,order = rows[pos]
            if (order["_eventid"]!=27 or a not in parent or order["m_sequence"]!=key or highs[pos]>=key
                    or order["m_cmdFlags"]!=0x100108 or set(order["m_data"]) not in ({"TargetPoint"},{"TargetUnit"})
                    or any(order.get(f) is not None for f in ("m_abil","m_unitGroup","m_otherUnit","m_vector"))):
                continue
            updates = [idx for idx,_ in rows[pos+1:z]]
            if unit:
                if (not paired or not updates or pos==0 or "TargetUnit" not in order["m_data"]
                        or order["_gameloop"]-rows[pos-1][1]["_gameloop"]<3):
                    continue
                src = order["m_data"]["TargetUnit"]
                if (src["m_tag"] in (0,0xffffffff) or src["m_targetUnitFlags"]!=111
                        or src["m_timer"]!=0):
                    continue
                meta = {k:v for k,v in src.items() if k!="m_snapshotPoint"}
                if any(e["_eventid"]!=105 or {k:v for k,v in e["m_target"].items()
                        if k!="m_snapshotPoint"}!=meta for _,e in rows[pos+1:z]):
                    continue
                target = parent[a]["m_data"]["TargetUnit"]
                if any(target[k]!=src[k] for k in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId")):
                    continue
                slot,generation = divmod(src["m_tag"],1<<18)
                check(target==dict(src,m_tag=(slot<<22)+generation,m_snapshotUnitLink=target["m_snapshotUnitLink"]),
                      "Different parent unit")
            anchors = [n for n in updates if n in parent] if unit else updates
            if (original[key]!=[a] or original[q]!=([i,b] if paired else [b]) or
                    projected[key]!=[a,*anchors] or projected[q]):
                continue
            issue = parent[a]
            check(issue["m_cmdFlags"]==0x80108 and issue["m_sequence"]==key and
                  all(issue[f] is None for f in ("m_abil","m_unitGroup","m_otherUnit","m_vector")) and
                  issue["m_data"].keys()==order["m_data"].keys(),"Different parent descriptor")
            for idx,event in rows[pos+1:z]:
                if unit:
                    if idx in parent:
                        expected = dict(event["m_target"],m_tag=target["m_tag"],
                                        m_snapshotUnitLink=target["m_snapshotUnitLink"])
                        check(parent[idx]==dict(event,m_sequence=key,m_target=expected),
                              "Existing unit anchor differs")
                else:
                    check(event["_eventid"]==104 and parent[idx]==dict(event,m_sequence=key),
                          "Different supporting point")
            check(c not in new,"Duplicate close")
            new[c] = dict(close,m_sequence=key),[c,a,b,key,q,updates]
            ends[str(r["_eventid"]) if paired else "bare"] += 1
    ordered = [new[c][0] for c in sorted(new)]
    ledger = [[c,new[c][0]["_gameloop"],103] for c in sorted(new)]
    anchors = [new[c][1] for c in sorted(new)]
    return ordered,ledger,anchors,ends


def verify(expected,ledger,anchors,wire,index,links,p):
    check(compact(anchors)==links,"Different command or boundary anchors")
    compare(expected,ledger,wire,index,p)


def audit(source,parent,branch,*,unit=False):
    p = target_protocol()
    base = parent_rows(parent,p,unit)
    rows,ledger,anchors,ends = recover(historical(source,base),base,unit=unit)
    wire = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    links = (branch/"issue-anchors.private.json").read_bytes()
    verify(rows,ledger,anchors,wire,index,links,p)
    count = sum(len(a[-1]) for a in anchors)
    if unit:
        check(len(rows)==77 and count==128 and ends=={"104":12,"105":65}
              and sum(n in base for a in anchors for n in a[-1])==11,"Unexpected unit closures")
    else:
        check(len(rows)==526 and count==1005 and ends=={"bare":52,"104":442,"105":32},
              "Unexpected closure coverage")
    rejected = []
    for label in ("key","state","user","missing","ordinal","issuer","boundary","update"):
        changed,ids,refs = deepcopy(rows),deepcopy(ledger),deepcopy(anchors)
        if label=="key":
            changed[0]["m_sequence"] += 1
        elif label=="state":
            changed[0]["m_state"] = 1
        elif label=="user":
            changed[0]["_userid"]["m_userId"] ^= 1
        elif label=="missing":
            changed.pop()
        elif label=="ordinal":
            ids[0][0] += 1
        elif label=="update":
            next(a[-1] for a in refs if a[-1]).pop()
        else:
            refs[0][1 if label=="issuer" else 2] += 1
        modified = encode_game_events(changed,p)
        try:
            verify(rows,ledger,anchors,modified,compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    evidence = dict(intervening_units=count,existing_unit_keys=11) if unit else dict(supporting_points=count)
    return dict(baseline=len(base),closes=len(rows),boundaries=ends,**evidence,
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(index),
                anchors_sha256=digest(links),rejected=rejected)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","parent","branch"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--unit",action="store_true",help="Reconstruct closes after unit observations")
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
