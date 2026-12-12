"""Hide update and close keys on successive ordinary orders with intervening abilities."""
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
        if not (i >= 2 and fresh and seen[q] == 1 and shape == "P"):
            continue
        close = i+1
        while close < len(masked) and masked[close][1] == 104:
            close += 1
        nxt = close+1
        if close == i+1 or nxt >= len(masked) or masked[close][1] != 103:
            continue
        after = masked[nxt]
        if after[1] != 27 or after[2] <= q or seen[after[2]] != 1:
            continue
        prior = i-1
        if masked[prior][1] == 103:
            h = i-2
            if masked[h][1:3] != (27,q-1) or seen[q-1] != 1 or masked[h][3] in ("P","U"):
                continue
            start = h-1
            while start >= 0 and masked[start][1] == 27 and explicit(start):
                start -= 1
            clear = start >= 0 and masked[start][1] == 103
            label = "fresh_close" if clear else "other_close"
            if not clear:
                start = h
        elif masked[prior][1] == 27 and explicit(prior):
            start = prior-1
            while start >= 0 and masked[start][1] == 104:
                start -= 1
            if start != prior-1:
                if (start < 0 or masked[prior][2] != q-1 or seen[q-1] != 1 or masked[start][1:3] != (27,q-2)
                        or seen[q-2] != 1 or masked[start][3] not in ("P","U")):
                    continue
                label = "successive_"+masked[start][3]
            else:
                if after[2] == q+1:
                    continue
                while start >= 0 and masked[start][1] == 27 and explicit(start):
                    start -= 1
                if start < 0 or masked[start][1] != 103:
                    continue
                label = "after_tap"
        else:
            continue
        gap = min(3,t-masked[prior][0])
        if any(q < sequence < after[2] for sequence in seen):
            continue
        yield start,i,close,nxt,f"{label}_{gap}_{after[2]-q}"


def score(masked,truth,stats,examples,wire=None):
    observed = {q for ordinal,q in truth if q}
    if wire:
        raw,rows,user = wire
        codec = target_protocol()
    def explicit(j):
        return tap(check_boundary(raw,rows[j],user,codec)) if wire else masked[j][3] == "tap"

    for start,i,c,nxt,label in intervals(masked,explicit):
        if wire:
            for j in range(start,nxt+1):
                if masked[j][1] == 104:
                    physical(raw,rows[j],user,False)
                else:
                    check_boundary(raw,rows[j],user,codec)
        if wire and label.startswith("fresh_close"):
            hold = check_boundary(raw,rows[i-2],user,codec)
            if (hold["m_abil"] is not None and hold["m_cmdFlags"] == 0x80100
                    and hold["m_data"] == {"None":None} and hold["m_unitGroup"] is None
                    and hold["m_otherUnit"] is None and hold["m_vector"] is None):
                label = label.replace("fresh_close","held_close")
        counts = stats[label]
        if any(masked[i][2] < q < masked[nxt][2] for q in observed):
            counts["reported_in_gap"] += 1
        counts["windows"] += 1
        counts["points"] += c-i-1
        counts["max_points"] = max(counts["max_points"],c-i-1)
        for j in range(start+1,nxt):
            if j < i:
                if label.startswith("successive") and j < i-1:
                    which,key = "prior_point",masked[start][2]
                elif j == i-1 and masked[j][1] == 103:
                    which,key = "prior_close",masked[i][2]-1
                else:
                    continue
            elif j == i:
                continue
            else:
                which,key = ("close" if j == c else "point"),masked[i][2]
            ordinal,reported = truth[j]
            counts["checked_"+which] += 1
            if reported is None:
                counts["absent_"+which] += 1
            elif reported != key:
                counts["wrong_"+which] += 1
                examples.setdefault(label+"_"+which,[truth[start][0],truth[i][0],ordinal,truth[nxt][0]])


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
