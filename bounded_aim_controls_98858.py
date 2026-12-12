"""Mask all point and close keys before testing adjacent orders of any next shape."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from closed_point_controls_98858 import physical
from literal_inputs_98785 import check
from opening_birth_wire import target_protocol
from spaced_point_controls_98858 import measure


def intervals(masked):
    counts=Counter(key for t,k,key,form in masked if k==27)
    high=0
    for i,(t,k,key,form) in enumerate(masked):
        if k!=27:
            continue
        fresh=key>high
        high=max(high,key)
        if not i or not fresh or counts[key]!=1 or form!="P":
            continue
        prior,before,_,_=masked[i-1]
        if before not in (27,103):
            continue
        c=i+1
        while c<len(masked) and masked[c][1]==104:
            c+=1
        if c==i+1 or c+1>=len(masked) or masked[c][1]!=103:
            continue
        stop,after,q,nxt=masked[c+1]
        if after!=27 or q!=key+1 or counts[q]!=1:
            continue
        gap=min(3,t-prior)
        right=min(1,stop-masked[c][0])
        yield i,c,key,f"{before}_{gap}_{right}_{'ordinary' if nxt in ('P','U') else 'other'}"


def check_boundary(raw,row,user,p):
    ordinal,tick,kind,key,_,state,offset,size,prior=row
    if kind==103:
        physical(raw,row,user,False)
        return
    check(kind==27,"Unknown boundary")
    frame=raw[offset:offset+size]
    decoded,=p.decode_replay_game_events(frame)
    check((decoded["_eventid"],decoded["_userid"]["m_userId"],decoded["_gameloop"],decoded["m_sequence"],
           decoded["_bits"])==(kind,user,tick-prior,key,8*size),"Wrong physical order")
    return decoded


def score(masked,truth,stats,examples,wire=None):
    if wire:
        raw,rows,user=wire
        codec=target_protocol()
    for i,c,key,label in intervals(masked):
        if wire:
            for j in (i-1,c+1):
                check_boundary(raw,rows[j],user,codec)
            for j in range(i,c+1):
                physical(raw,rows[j],user,False)
        summary=stats[label]
        summary["windows"]+=1
        summary["points"]+=c-i-1
        summary["max_points"]=max(summary["max_points"],c-i-1)
        for j in range(i+1,c+1):
            ordinal,observed=truth[j]
            what="point" if j<c else "close"
            if observed is None:
                summary["missing_"+what]+=1
            elif observed!=key:
                summary["wrong_"+what]+=1
                examples.setdefault(label+"_"+what,[truth[i-1][0],truth[i][0],ordinal,
                                                       truth[c][0],truth[c+1][0],key,observed])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","public","hanamura","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    args=vars(cli.parse_args())
    out=args.pop("output")
    result=measure(**args,evaluator=score)
    with out.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
    summary=Counter()
    for cases in result["summary"].values():
        for label,counts in cases.items():
            if "_3_1_" in label:
                for k,v in counts.items():
                    if k!="max_points":
                        summary[k]+=v
    print(summary)
