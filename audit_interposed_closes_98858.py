"""Recover prior close ownership backwards from projected consecutive point orders."""
from argparse import ArgumentParser
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path

from audit_single_prefix_98858 import compact, compare, historical
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol

WIRE = (265203,"c3aa2d87687fea6b9dcf6b538d1718b2ecb6b2783ef4a7ca67ddd5b5b931fb13")
INDEX = (428674,"623b7e70461283ba25080d3de8c600cac1f00493d7546863de67ae1f6b948b23")
FAMILY = {27,103,104,105}
FLAGS = {0x100:0x100,0x200100:0x100100}
# Independent checks against the ability translations already in the pinned parent.
ABILITY = {31:26,548:351,550:353,552:355}


def parent_rows(path,protocol):
    data = pinned(path/"game-inputs.private.bin", *WIRE)
    ledger = json.loads(pinned(path/"ordinals.private.json", *INDEX))
    events = {}
    for (i,t,k),r in zip(ledger, protocol.decode_replay_game_events(data), strict=True):
        check((t,k)==(r["_gameloop"],r["_eventid"]), "Different parent identity")
        r.pop("_bits")
        events[i]=r
    check(len(ledger)==len(events)==25901 and list(events)==sorted(events),"Parent differs")
    return events


def issuer(r):
    return r["_eventid"]==27 and all(r.get(f) is None for f in ("m_unitGroup","m_otherUnit","m_vector"))


def point(r):
    return (issuer(r) and r["m_abil"] is None and r["m_cmdFlags"]==0x100108 and
            set(r["m_data"])=={"TargetPoint"})


def explicit(r):
    if not issuer(r) or r["m_cmdFlags"] not in FLAGS or not r["m_abil"]:
        return False
    ability=r["m_abil"]
    return (ability["m_abilCmdIndex"]==0 and ability["m_abilCmdData"] is None and
            set(r["m_data"]) in ({"None"},{"TargetPoint"}))


def recover(users,parent):
    hits={}
    for items in users.values():
        incoming,projected=defaultdict(list),defaultdict(list)
        previous_max=[]
        high=0
        for n,r in items:
            previous_max.append(high)
            if r["_eventid"] not in FAMILY:
                continue
            key=r["m_sequence"]
            if key is not None:
                incoming[key].append(n)
                high=max(high,key)
            if n in parent:
                projected[parent[n]["m_sequence"]].append(n)
        for end in range(3,len(items)):
            q,last=items[end]
            p,middle=items[end-1]
            c,close=items[end-2]
            if not point(last) or not explicit(middle) or close["_eventid"]!=103:
                continue
            if close["m_state"] or close["m_sequence"] is not None or c in parent:
                continue
            j=end-3
            while j>=0 and items[j][1]["_eventid"]==104 and items[j][1]["m_sequence"] is None:
                j-=1
            if j<0 or not point(items[j][1]):
                continue
            a,opening=items[j]
            k=opening["m_sequence"]
            if not k or k<=previous_max[j] or (middle["m_sequence"],last["m_sequence"])!=(k+1,k+2):
                continue
            if not opening["_gameloop"]<close["_gameloop"]<middle["_gameloop"]<=last["_gameloop"]:
                continue
            updates=items[j+1:end-2]
            ids=[i for i,_ in updates]
            if any(incoming[key]!=[n] for key,n in ((k,a),(k+1,p),(k+2,q))):
                continue
            if (projected[k]!=[a,*ids] or projected[k+1][:1]!=[p] or projected[k+2][:1]!=[q]):
                continue
            for i,r in ((a,opening),(q,last)):
                check(dict(r,m_cmdFlags=0x80108,m_vector=None)==parent[i],"Wrong point order")
            for i,r in updates:
                check(dict(r,m_sequence=k)==parent[i],"Wrong point update")
            original=middle["m_abil"]
            check(original["m_abilLink"] in ABILITY,"Unconfirmed interposed link")
            ability=dict(original,m_abilLink=ABILITY[original["m_abilLink"]])
            check(dict(middle,m_abil=ability,m_vector=None,m_cmdFlags=FLAGS[middle["m_cmdFlags"]])==parent[p],
                  "Changed interposed command")
            check(c not in hits,"Repeated close")
            hits[c]=(dict(close,m_sequence=k),[c,a,p,q,k,k+1,k+2,ids])
    return hits


def verify_files(rows,ledger,anchors,wire,index,links,protocol):
    check(json.loads(links)==anchors,"Changed physical support")
    compare(rows,ledger,wire,index,protocol)


def audit(source,parent,branch):
    protocol=target_protocol()
    projected=parent_rows(parent,protocol)
    hits=recover(historical(source,projected),projected)
    check(len(hits)==5,"Unexpected eligible set")
    rows=[hits[n][0] for n in sorted(hits)]
    anchors=[hits[n][1] for n in sorted(hits)]
    ledger=[[n,hits[n][0]["_gameloop"],103] for n in sorted(hits)]
    wire=(branch/"game-inputs.private.bin").read_bytes()
    index=(branch/"ordinals.private.json").read_bytes()
    links=(branch/"issue-anchors.private.json").read_bytes()
    verify_files(rows,ledger,anchors,wire,index,links,protocol)
    changed=deepcopy(anchors)
    changed[0][2],changed[0][3]=changed[0][3],changed[0][2]
    bad_ledger=deepcopy(ledger)
    bad_ledger[0][0]+=1
    rejected=[]
    for reason,data,idx,evidence in [
            ("omitted byte",wire[:-1],index,links),
            ("changed ordinal",wire,compact(bad_ledger),links),
            ("swapped anchors",wire,index,compact(changed))]:
        try:
            verify_files(rows,ledger,anchors,data,idx,evidence,protocol)
        except ValueError:
            rejected.append(reason)
        else:
            raise ValueError("Mutation accepted")
    return dict(baseline=len(projected),closes=len(rows),prefix_lengths=sorted(len(a[-1]) for a in anchors),
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(index),
                anchors_sha256=digest(links),rejected=rejected,playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
