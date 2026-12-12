"""Mask manager labels before testing no-target held abilities with closed histories."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from bounded_aim_controls_98858 import check_boundary
from clear_aim_controls_98858 import tap
from opening_birth_wire import target_protocol
from spaced_point_controls_98858 import measure


def empty_order(row):
    a = row["m_abil"]
    return (a is not None and a["m_abilCmdIndex"] == 0 and a["m_abilCmdData"] is None
            and row["m_data"] == {"None":None} and row["m_unitGroup"] is None
            and row["m_otherUnit"] is None and row.get("m_vector") is None)


def held(row):
    return row["m_cmdFlags"] == 0x80100 and empty_order(row)


def trials(masked,mode,non_hold):
    count = Counter(q for t,k,q,shape in masked if k == 27)
    high = 0
    for i,(t,k,q,shape) in enumerate(masked):
        if k != 27:
            continue
        fresh = q > high
        high = max(q,high)
        if not (i and fresh and count[q] == 1 and i+2 < len(masked)):
            continue
        spec = mode(i)
        if not spec:
            continue
        form,link = spec
        if masked[i+1][1] != 103:
            yield i,i,link,form+"_no_close",False
            continue
        p = i-1
        while p >= 0 and masked[p][1] == 27 and non_hold(p):
            p -= 1
        if p >= 0 and masked[p][1] == 103:
            prefix = "direct" if p == i-1 else "after_tap"
        else:
            p,prefix = i,"other"
        v,next_kind,nq,_ = masked[i+2]
        if next_kind == 27 and count[nq] == 1 and nq in (q+1,q+2) and (nq == q+1 or not count[q+1]):
            delta = str(nq-q)
        else:
            delta = "other"
        yield p,i,link,form+"_"+prefix+"_"+delta,True


def score(masked,truth,stats,examples,wire=None):
    if wire:
        raw,rows,user = wire
        codec = target_protocol()
    def mode(i):
        if not wire:
            # The intermediate decoder marks only rows satisfying held().
            return ("held",0) if masked[i][3] == "tap" else None
        # Index flags are absent for explicit abilities. Decode their actual frame.
        if rows[i][4] not in (None,0x80100,0x100):
            return None
        row = check_boundary(raw,rows[i],user,codec)
        if not empty_order(row):
            return None
        link = row["m_abil"]["m_abilLink"]
        if held(row):
            return "held",link
        if link in (111,115) and row["m_cmdFlags"] == 0x100:
            return "tap",link

    def non_hold(i):
        return bool(wire and tap(check_boundary(raw,rows[i],user,codec)))

    for p,i,link,group,close in trials(masked,mode,non_hold):
        stats["order_"+str(link)]["cases"] += 1
        if not close:
            stats["order_"+str(link)]["no_close"] += 1
            continue
        left = min(3,masked[i][0]-masked[i-1][0])
        duration = min(4,masked[i+1][0]-masked[i][0])
        right = min(1,masked[i+2][0]-masked[i+1][0])
        if wire:
            for j in range(p,i+2):
                check_boundary(raw,rows[j],user,codec)
            if masked[i+2][1] == 27:
                check_boundary(raw,rows[i+2],user,codec)
        actual = truth[i+1][1]
        k = masked[i][2]
        wrong = actual is not None and actual != k
        skipped = masked[i+2][2] == k+2 and any(q == k+1 for _,q in truth)
        labels = [group,group+"_mode_"+str(link),group+f"_timing_{left}_{duration}_{right}"]
        if left == 3 and duration in (1,2,3) and right == 1:
            labels += [group+"_bounded",group+"_bounded_mode_"+str(link)]
        for label in labels:
            counts = stats[label]
            counts["cases"] += 1
            if actual is None:
                counts["absent"] += 1
            elif wrong:
                counts["wrong"] += 1
                examples.setdefault(label,[truth[p][0],truth[i][0],truth[i+1][0],truth[i+2][0]])
            if skipped:
                counts["skipped_in_use"] += 1


score.classify_explicit = held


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
