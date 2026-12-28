"""Reduce the 94 recording controls to the TEN modes and all observed clear-bit exceptions."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from ability_retention_validation_98858 import KNOWN
from literal_inputs_98785 import check, digest

HELD_OUT = "e5108c128806638c519396e1ff1d1fcd89064089475cb10ecc6d2402ca4feb7f"
# Exact link, flags and target shapes of the proposed contiguous state-one runs.
SHAPES = {
    (256,"TargetPoint"):(26,98,154,212,351,352,386,672),
    (1048832,"TargetPoint"):(258,351,385,386,388),
    (256,"TargetUnit"):(26,71,199,354,387,668),
    (1048832,"TargetUnit"):(261,354,387),
}
MODES={f"{k}/{flags}/{target}" for (flags,target),links in SHAPES.items() for k in links}


def reduce_group(group):
    totals=Counter()
    exceptions={}
    for mode,c in group["modes"].items():
        flags=int(mode.split("/")[1])
        field="held" if flags&0x80000 else "clear"
        count=c["orders"]
        used=c.get("used",0)
        check(0<=used<=count and 1<=c["games"]<=min(count,group["games"]),"Bad coverage")
        totals[field]+=count
        totals[field+"_used"]+=used
        if field=="clear" and used:
            exceptions[mode]=c
    check(totals==Counter(group["totals"]),"Counts differ")
    return dict(games=group["games"],totals=totals,exceptions=exceptions,
                relevant={k:v for k,v in group["modes"].items() if k in MODES})


def reduce(first,last):
    a=first.read_bytes()
    b=last.read_bytes()
    check(digest(a)==KNOWN and digest(b)==HELD_OUT,"Different reference run")
    base=json.loads(a)
    extra=json.loads(b)
    check(base["recording_digests"].keys().isdisjoint(extra["games"])
          and len(base["recording_digests"])==71 and len(extra["games"])==23
          and extra["control"]==KNOWN,"Invalid cohort")
    older,initial,validation=map(reduce_group,(base["summary"]["98785"],base["summary"]["98858"],extra["totals"]))
    check(len(MODES)==22 and initial["relevant"].keys()==MODES,"Unsupported trial mode")
    return dict(initial=initial,validation=validation,older=older,first=KNOWN,last=HELD_OUT,
                commands_simulated=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("first","last","output"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    receipt=reduce(args.first,args.last)
    with args.output.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    for name in ("initial","validation","older"):
        g=receipt[name]
        print(name,len(g["relevant"]),sum(c["orders"] for c in g["relevant"].values()),
              sum(c.get("used",0) for c in g["relevant"].values()))
