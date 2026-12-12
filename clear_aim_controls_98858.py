"""Score masked point and close keys after excluding earlier unfinished hold candidates."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from closed_point_controls_98858 import physical
from bounded_aim_controls_98858 import intervals, check_boundary
from opening_birth_wire import target_protocol
from spaced_point_controls_98858 import measure


def tap(row):
    return row["m_abil"] is not None and row["m_cmdFlags"] in (0x100,0x100100)


def separated(masked,i,explicit):
    """The last zero-state manager is followed only by non-hold physical issues."""
    pos=i-1
    while pos>=0:
        k=masked[pos][1]
        if k==103:
            return True
        if k!=27 or not explicit(pos):
            return False
        pos-=1
    return False


def score(masked,truth,stats,examples,wire=None):
    if wire:
        raw,rows,user=wire
        codec=target_protocol()
    for i,c,key,label in intervals(masked):
        if masked[i][0]-masked[i-1][0]<3:
            continue
        if wire:
            for j in (i-1,c+1):
                check_boundary(raw,rows[j],user,codec)
            for j in range(i,c+1):
                physical(raw,rows[j],user,False)
        def explicit(j):
            if wire:
                return tap(check_boundary(raw,rows[j],user,codec))
            return masked[j][3]=="tap"
        accepted=separated(masked,i,explicit)
        label=("clear_" if accepted else "held_")+label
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


score.classify_explicit=tap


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
            if label.startswith("clear_"):
                for k,v in counts.items():
                    if k!="max_points":
                        summary[k]+=v
    print(summary)
