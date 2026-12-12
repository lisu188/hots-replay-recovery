"""Hide point and close keys when scoring an exact two-loop gap after explicit commands."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from bounded_aim_controls_98858 import check_boundary
from clear_aim_controls_98858 import tap
from closed_point_controls_98858 import physical
from opening_birth_wire import target_protocol
from spaced_point_controls_98858 import measure


def intervals(masked,explicit):
    uses = Counter(q for t,k,q,shape in masked if k == 27)
    high = 0
    for i,(t,k,q,shape) in enumerate(masked):
        if k != 27:
            continue
        fresh = q > high
        high = max(q,high)
        if (not fresh or uses[q] != 1 or shape not in ("P","U") or i < 1
                or masked[i-1][1] != 27 or t-masked[i-1][0] != 2):
            continue
        j = i+1
        while j < len(masked) and masked[j][1] == 104:
            j += 1
        if j == i+1 or j+1 >= len(masked) or masked[j][1] != 103:
            continue
        end,n,w,_ = masked[j+1]
        if n != 27 or w != q+1 or uses[w] != 1 or end < masked[j][0]:
            continue
        start = i-1
        while start >= 0 and masked[start][1] == 27 and explicit(start):
            start -= 1
        clear = start >= 0 and masked[start][1] == 103
        label = ("clear" if clear else "other")+"_"+shape+("_same" if end == masked[j][0] else "_later")
        yield i,j,q,start,label


def score(masked,truth,stats,examples,wire=None):
    if wire:
        raw,rows,user = wire
        codec = target_protocol()

    verified = {}
    def explicit(j):
        if not wire:
            return masked[j][3] == "tap"
        verified[j] = check_boundary(raw,rows[j],user,codec)
        return tap(verified[j])

    for i,c,key,start,label in intervals(masked,explicit):
        if wire:
            if label.startswith("clear"):
                check_boundary(raw,rows[start],user,codec)
            for j in (i,c+1):
                check_boundary(raw,rows[j],user,codec)
            for j in range(i+1,c+1):
                physical(raw,rows[j],user,False)
        counts = stats[label]
        counts["windows"] += 1
        counts["points"] += c-i-1
        counts["max_points"] = max(counts["max_points"],c-i-1)
        if wire and label.startswith("clear"):
            last = verified[i-1]
            link = last["m_abil"]["m_abilLink"]
            if last["m_cmdFlags"] == 256 and link in (26,387):
                counts[f"prior_{link}"] += 1
                if (i-2 > start and verified[i-2]["m_abil"] == last["m_abil"]
                        and verified[i-2]["m_cmdFlags"] == 256):
                    counts[f"repeated_{link}"] += 1
        for j in range(i+1,c+1):
            ordinal,observed = truth[j]
            which = "point" if j < c else "close"
            if observed is None:
                counts["absent_"+which] += 1
            elif observed != key:
                counts["wrong_"+which] += 1
                examples.setdefault(label+"_"+which,[truth[i-1][0],truth[i][0],ordinal,truth[c][0],truth[c+1][0]])


score.classify_explicit = tap


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","public","hanamura","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    args = vars(cli.parse_args())
    output = args.pop("output")
    result = measure(**args,evaluator=score)
    with output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
    for shape in ("P","U"):
        for cls in ("clear","other"):
            totals = Counter()
            for cohort in result["summary"].values():
                for label,row in cohort.items():
                    if label.startswith(cls+"_"+shape):
                        totals.update({k:v for k,v in row.items() if k != "max_points"})
            print(shape,cls,dict(totals))
