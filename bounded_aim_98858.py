"""Recover complete point runs between a fresh ordinary issue and the next distinct key."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from command_descriptor_history_98858 import descriptor
from literal_inputs_98785 import check
from paired_point_starts_98858 import LEGACY, FAMILY
from spaced_points_98858 import project_runs
from match_selections import at

BASE = (271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX = (432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")


def boundary(items,c,uses,key):
    """Accept an actual issue or a state-two marker with an optional physical prefix."""
    j=c+1
    if j>=len(items):
        return None
    n,r=items[j]
    if r["_gameloop"]<items[c][1]["_gameloop"] or r.get("m_sequence")!=key+1:
        return None
    kind=r["_eventid"]
    if kind==27:
        return j if uses[key+1]==1 else None
    if kind==103:
        return j if r["m_state"]==2 and uses[key+1]==1 else None
    if kind in (104,105) and j+1<len(items) and uses[key+1]==2:
        b,mark=items[j+1]
        if (b==n+1 and mark["_eventid"]==103 and mark["m_state"]==2
                and mark["m_sequence"]==key+1 and mark["_gameloop"]==r["_gameloop"]):
            return j+1
    return None


def clear_history(items,j):
    """Stop at a prior close, allowing only explicit non-hold orders and keyed state-one pairs."""
    start=j-1
    while start>=0 and items[start][1].get("m_state")!=0:
        start-=1
    if start<0:
        return False
    have_issue=False
    pos=start+1
    while pos<j:
        n,event=items[pos]
        k=event["_eventid"]
        if k==27 and event["m_abil"] is not None and event["m_cmdFlags"] in (0x100,0x200100):
            have_issue=True
            pos+=1
            continue
        if not have_issue or k not in (104,105) or not event["m_sequence"] or pos+1>=j:
            return False
        m,mark=items[pos+1]
        if (m!=n+1 or mark.get("m_state")!=1 or mark["m_sequence"]!=event["m_sequence"]
                or mark["_gameloop"]!=event["_gameloop"]):
            return False
        pos+=2
    return True


def runs(items,parent,tracks):
    uses=Counter(e["m_sequence"] for _,e in items if e["_eventid"] in FAMILY)
    high=0
    for j,(i,r) in enumerate(items):
        if r["_eventid"] not in FAMILY:
            continue
        key=r["m_sequence"]
        fresh=(key or 0)>high
        high=max(high,key or 0)
        if (not j or not fresh or uses[key]!=1 or i not in parent or r["_eventid"]!=27
                or descriptor(r)!=LEGACY or set(r["m_data"])!={"TargetPoint"}):
            continue
        previous=items[j-1][1]
        if not clear_history(items,j) or r["_gameloop"]-previous["_gameloop"]<3:
            continue
        c=j+1
        while c<len(items) and items[c][1]["_eventid"]==104 and items[c][1]["m_sequence"] is None:
            c+=1
        if c==j+1 or c>=len(items):
            continue
        z,close=items[c]
        if z in parent or close.get("m_state")!=0 or close["m_sequence"] is not None:
            continue
        end=boundary(items,c,uses,key)
        if end is None:
            continue
        b,following=items[end]
        if following["_eventid"]==27:
            if b in parent:
                check(parent[b]["m_sequence"]==key+1,"Different next key")
            if tracks.get(key+1,[])[:1] not in ([],[b]):
                continue
        elif tracks.get(key+1):
            continue
        updates=[n for n,_ in items[j+1:c]]
        if any(n in parent for n in updates) or tracks.get(key)!=[i]:
            continue
        check(parent[i]==dict(r,m_cmdFlags=0x80108,m_vector=None),"Different point issuer")
        yield items[j-1:end+1],[i,z,b,key,key+1,updates,updates]


def hero(order,choices,states):
    check(choices and len(choices)==1,"Ambiguous selection")
    tag=divmod(next(iter(choices)),1<<18)
    life=at(states[tag],order["_gameloop"])
    check(life,"Missing actor history")
    return life[1].startswith("Hero")


def project(source,gate,wells,intervals,parent_dir,output):
    return project_runs(source,gate,wells,intervals,parent_dir,output,BASE,INDEX,runs,hero)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent_dir","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
