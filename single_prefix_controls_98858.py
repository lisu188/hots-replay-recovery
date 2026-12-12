"""Masked point and close keys in a player's unambiguous initial command history."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from bound_unit_controls_98858 import candidates, first_switch
from closed_point_controls_98858 import physical, table
from isolated_order_controls_98858 import proposals
from isolated_orders_98858 import REPORT
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_window_frames_98858 import collect

HOLDOUT = "036c7e885f9a40490a0bce9cd48867bf81ee7b95a65427c593e4e2befea63d0d"
FLAGS = {41810:(0x100108,0x110108), 98785:(0x80108,0x88108), 98858:(0x80108,0x88108)}


def flag_at(raw, row, old):
    """Read every issue's flag word, including commands outside the implicit-point class."""
    pos = 8*row[6]
    def take(width):
        nonlocal pos
        bits = 0
        while width:
            byte, offset = divmod(pos,8)
            n = min(width,8-offset)
            bits = bits<<n | ((raw[byte]>>offset)&((1<<n)-1))
            pos += n
            width -= n
        return bits
    check(take((6,14,22,32)[take(2)]) == row[1]-row[8], "Different command tick")
    take(5)
    check(take(7)==27, "Not a command")
    flags = take(25 if old else 26)
    check(row[4] in (None,flags), "Different command flags")
    return flags


def runs(items, raw, build):
    """Stop at the first reset, ambiguous opening, orphan update or unmatched close."""
    old = build==41810
    bit = 20 if old else 19
    counts = Counter(r[3] for r in items if r[2]==27)
    seen = set()
    greatest = 0
    active = False
    start = None
    for j,row in enumerate(items):
        ordinal,tick,kind,key,eligible,state = row[:6]
        if kind in (25,101,102):
            return
        if kind in (28,29):
            start = None
        elif kind==27:
            if key in seen:
                return
            seen.add(key)
            flags = flag_at(raw,row,old)
            start = None
            if flags & (1<<bit) or flags & ~(1<<(bit-4)) == 0x10a:
                if active:
                    return
                active = True
                if eligible in FLAGS[build] and counts[key]==1 and key>greatest:
                    start = j
            greatest = max(greatest,key)
        elif kind==103:
            if state in (1,2) and old:
                if state==2:
                    if active:
                        return
                    active = True
                greatest = max(greatest,key or 0)
            elif state==0 and active:
                if start is not None and (not old or key is None):
                    yield items[start],items[start+1:j+1]
                active = False
            else:
                return
            start = None
        elif kind in (104,105):
            if old and key is not None:
                start = None
                if j+1==len(items):
                    return
                nxt = items[j+1]
                if nxt[1:4]!=[tick,103,key] or nxt[5] not in (1,2):
                    return
            elif not active:
                return
            elif kind==105:
                start = None
        else:
            raise ValueError("Unexpected history item")


def score(job):
    key, path, frame, proof, group = job
    meta, users, identity = table(frame)
    build = meta["build"]
    old = build==41810
    check(digest(path.read_bytes())==key==meta["replay"] and meta["size"]==path.stat().st_size,
          "Different recording")
    check(build==(41810 if group=="41810" else 98785 if group=="98785" else 98858)
          and proof["game"]==meta["game"],"Different build or member")
    if group=="holdout":
        check(meta["size"]==proof["bytes"], "Different holdout")
    else:
        check(identity==proof["index"], "Different history")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"], "Wrong raw events")
    scores = {}
    misses = {}
    def test(label,row,seq,n):
        entry = scores.setdefault(label,[0,0,0])
        entry[0] += 1
        entry[2] = max(entry[2],n)
        if row[3] != (None if old else seq):
            entry[1] += 1
            misses.setdefault(label,[row[0],seq,row[3],digest(raw[row[6]:row[6]+row[7]])])
    for uid,items in users.items():
        for issue,events in runs(items,raw,build):
            physical(raw,issue,int(uid),old)
            for row in events:
                physical(raw,row,int(uid),old)
                name = ("ordinary" if issue[4]==FLAGS[build][0] else "modified")+"/"+str(row[2])
                test(name,row,issue[3],len(events)-1)
        if group=="holdout":
            for label,issue,events,anchors,gap in proposals(items,False):
                for row in [issue,*events,*anchors]:
                    physical(raw,row,int(uid),False)
                for row in events:
                    test(label,row,issue[3],len(anchors) or len(events))
    if group=="holdout":
        for labels,issue,cmd,burst,end,close in candidates(raw,target_protocol(),users,False):
            if first_switch(cmd,burst):
                test("first_switch",burst[0][0],issue[3],len(burst))
    return key,dict(group=group,game=meta["game"],index=identity,scores=scores,examples=misses)


def measure(paths, original, additional, fresh, holdout, earlier, latest, workers):
    files = json.loads(paths.read_bytes())
    check(digest(earlier.read_bytes())==REPORT and digest(latest.read_bytes())==HOLDOUT,
          "Different reference cohorts")
    records = json.loads(earlier.read_bytes())["controls"]
    new = json.loads(latest.read_bytes())
    check(len(records)==63 and len(new)==12 and not new.keys() & records.keys()
          and files.keys()==records.keys()|new.keys()|{SOURCE},"Invalid references")
    if not holdout.exists():
        holdout.mkdir()
        tasks = [(k,Path(files[k]),holdout,v["bytes"]) for k,v in sorted(new.items())]
        with ProcessPoolExecutor(workers) as pool:
            list(pool.map(collect,tasks))
    jobs = []
    for key,proof in sorted({**records,**new}.items()):
        group = proof.get("group","holdout")
        folder = {"holdout":holdout,"final6":fresh,"additional10":additional}.get(group,original)
        jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof,group))
    with ProcessPoolExecutor(workers) as pool:
        cases = dict(pool.map(score,jobs))
    check(len({row["game"] for row in cases.values()}|{SOURCE_GAME_SHA256})==76,"Repeated game")
    summary = {}
    for name in sorted({n for v in cases.values() for n in v["scores"]}):
        for group in ("41810","98785","98858","holdout"):
            rows = [v["scores"][name] for v in cases.values() if name in v["scores"] and
                    (v["group"] if v["group"] in ("41810","98785","holdout") else "98858")==group]
            if rows:
                summary.setdefault(name,{})[group] = dict(files=len(rows),rows=sum(r[0] for r in rows),
                    misses=sum(r[1] for r in rows),max_points=max(r[2] for r in rows))
    return dict(earlier=REPORT,holdout=HOLDOUT,summary=summary,controls=cases)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","earlier","latest","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    for name,groups in result["summary"].items():
        print(name,[tuple(v.values()) for v in groups.values()])
