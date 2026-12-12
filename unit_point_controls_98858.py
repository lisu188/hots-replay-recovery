"""Score ordinary unit issues followed by point-only updates, with every child key masked."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from closed_point_controls_98858 import physical
from order_exposure_98858 import target
from spaced_point_controls_98858 import measure


def windows(masked):
    uses = Counter(q for t,k,q,shape in masked if k == 27)
    high = 0
    for i,(tick,kind,key,shape) in enumerate(masked):
        if kind != 27:
            continue
        fresh = key > high
        high = max(high,key)
        if not i or not fresh or shape != "U" or uses[key] != 1:
            continue
        c = i+1
        while c < len(masked) and masked[c][1] == 104:
            c += 1
        if c == i+1 or c+1 >= len(masked) or masked[c][1] != 103:
            continue
        nxt,k,q,end = masked[c+1]
        if k == 27 and end in ("P","U") and q == key+1 and uses[q] == 1 and nxt > masked[c][0]:
            yield i,c,key,tick-masked[i-1][0],end


def score(masked,truth,stats,examples,wire=None):
    for i,c,key,gap,end in windows(masked):
        if wire is not None:
            raw,rows,uid = wire
            physical(raw,rows[c],uid,False)
            for j in range(i+1,c):
                target(raw,rows[j],uid)
        label = "spaced" if gap >= 3 else f"gap{gap}"
        n = c-i-1
        counts = stats[label]
        counts["windows"] += 1
        counts["points"] += n
        counts["max_points"] = max(n,counts["max_points"])
        counts[f"to_{end}"] += 1
        counts[f"prior_{masked[i-1][1]}"] += 1
        counts[f"length_{min(n,4)}"+("_plus" if n >= 4 else "")] += 1
        for j in range(i+1,c+1):
            ordinal,seen = truth[j]
            role = "close" if j == c else "point"
            if seen is None:
                counts["absent_"+role] += 1
            elif seen != key:
                counts["wrong_"+role] += 1
                examples.setdefault(label+"_"+role,[truth[i-1][0],truth[i][0],ordinal,
                                                    truth[c][0],truth[c+1][0],key,seen])
            else:
                counts["correct_"+role] += 1


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","public","hanamura","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    results = measure(**args,evaluator=score)
    with out.open("xb") as f:
        f.write((json.dumps(results,sort_keys=True,indent=2)+"\n").encode())
    for build,summary in sorted(results["summary"].items()):
        print(build,dict(summary["spaced"]))
