"""Hide all aim and close keys through the next order, including interrupted series."""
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
    seen = Counter(q for t,k,q,shape in masked if k == 27)
    high = 0
    for i,(t,k,q,shape) in enumerate(masked):
        if k != 27:
            continue
        fresh = q > high
        high = max(q,high)
        if not (i and fresh and seen[q] == 1 and shape in ("P","U")):
            continue
        end = i+1
        while end < len(masked) and masked[end][1] == 104:
            end += 1
        if end == i+1 or end == len(masked):
            continue
        close = masked[end][1] == 103
        nxt = end+int(close)
        if nxt >= len(masked) or masked[nxt][1:3] != (27,q+1) or seen[q+1] != 1:
            continue
        prev = i-1
        while prev >= 0 and masked[prev][1] == 27 and explicit(prev):
            prev -= 1
        clear = prev >= 0 and masked[prev][1] == 103
        prefix = ("after_close" if prev == i-1 else "after_explicit") if clear else "other"
        gap = min(3,t-masked[i-1][0])
        category = f"{prefix}_{shape}_{gap}_" + ("closed" if close else "interrupted")
        yield i,end,nxt,prev,category


def score(masked,truth,stats,examples,wire=None):
    if wire:
        raw,rows,user = wire
        codec = target_protocol()
    def explicit(j):
        return tap(check_boundary(raw,rows[j],user,codec)) if wire else masked[j][3] == "tap"

    for i,end,nxt,prev,label in intervals(masked,explicit):
        if wire:
            if label.startswith("after_"):
                check_boundary(raw,rows[prev],user,codec)
            for j in (i,nxt):
                check_boundary(raw,rows[j],user,codec)
            for j in range(i+1,nxt):
                physical(raw,rows[j],user,False)
        counts = stats[label]
        key = masked[i][2]
        n = end-i-1
        counts["windows"] += 1
        counts["points"] += n
        counts["max_points"] = max(n,counts["max_points"])
        if n >= 53:
            counts["at_least_53"] += 1
        if explicit(nxt):
            counts["explicit_next"] += 1
        for j in range(i+1,nxt):
            ordinal,reported = truth[j]
            which = "point" if j < end else "close"
            if reported is None:
                counts["absent_"+which] += 1
            elif reported != key:
                counts["wrong_"+which] += 1
                examples.setdefault(label+"_"+which,[truth[i-1][0],truth[i][0],ordinal,truth[nxt][0]])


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
    print(len(result["recordings"]))
