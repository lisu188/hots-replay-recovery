"""Hide update and close keys when scoring bounded ordinary point orders after another implicit issue."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from single_prefix_98858 import REPORT


def implicit_unit(raw, row, uid):
    """Read the actual preceding unit issue, never search backwards past an ineligible issue."""
    i,t,k,key,_,_,offset,size,prior = row
    position = offset*8
    def take(n):
        nonlocal position
        out = 0
        while n:
            p,shift = divmod(position,8)
            width = min(n,8-shift)
            out = out<<width | ((raw[p]>>shift)&((1<<width)-1))
            position += width
            n -= width
        return out
    check(take((6,14,22,32)[take(2)])==t-prior and take(5)==uid and take(7)==k==27, "Different prior header")
    if take(26)!=0x80108 or take(1) or take(2)!=2:
        return False
    position += 16+8+32+16
    for _ in range(2):
        if take(1):
            position += 4
    position += 72
    if take(1):
        return False
    check(take(32)+1==key,"Wrong prior sequence")
    if take(2):
        return False
    check(take((-position)%8)==0 and position==8*(offset+size),"Different unit issue length")
    return True


def masked(items):
    """Make all non-issue references unavailable to the predictor."""
    return [(t,k,s if k==27 else None,f,state) for _,t,k,s,f,state,*_ in items]


def windows(history):
    orders = [j for j,(_,k,_,_,_) in enumerate(history) if k==27]
    counts = Counter(history[j][2] for j in orders)
    for previous,j in zip(orders,orders[1:]):
        tick,_,seq,flag,_ = history[j]
        left = history[j-1]
        if not seq or counts[seq]!=1 or flag!=0x80108 or left[1]!=103 or left[4]!=0 or left[0]>=tick:
            continue
        end = j+1
        while end<len(history) and history[end][1]==104:
            end += 1
        if end+1>=len(history):
            continue
        close,right = history[end:end+2]
        if close[1]!=103 or close[4]!=0 or right[0]<=close[0]:
            continue
        yield previous,j,end,min(3,tick-left[0]),history[previous][2]==seq-1,right[1]==27 and right[2]==seq+1


def count(cells, cell, delta):
    totals = cells.setdefault(cell,[0]*len(delta))
    for j,n in enumerate(delta):
        totals[j] += n


def score(job):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],"Different control")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Different physical member")
    bins,errors = {},{}
    for uid,items in users.items():
        uid = int(uid)
        for before,j,end,gap,back,forward in windows(masked(items)):
            previous,issue = items[before],items[j]
            if previous[4]==0x80108:
                physical(raw,previous,uid,False)
                source = "P"
            elif implicit_unit(raw,previous,uid):
                source = "U"
            else:
                continue
            n = end-j-1
            extent = "0" if n==0 else "1" if n<=3 else "4"
            cell = f"{source}{gap}{int(back)}{int(forward)}{extent}"
            for record in items[j-1:end+1]:
                physical(raw,record,uid,False)
            expected = issue[3]
            wrong = [r for r in items[j+1:end] if r[3]!=expected]
            miss = items[end][3]!=expected
            count(bins,cell,[1,n,len(wrong),int(miss),int(bool(wrong) or miss)])
            for record in (wrong[:1]+([items[end]] if miss else [])):
                errors.setdefault(cell+"/"+str(record[2]),[issue[0],record[0],expected,record[3]])
    return key,dict(build=build,game=meta["game"],scores=bins,examples=errors)


def summarize(cases):
    result = {}
    for case in cases.values():
        for cell,delta in case["scores"].items():
            prior,g,b,f,n = cell
            for gap in range(1,int(g)+1):
                for back in range(1+int(b)):
                    for forward in range(1+int(f)):
                        for length in (["any","4+"] if n=="4" else ["any","0-3","0" if n=="0" else "1-3"]):
                            count(result,f"{gap}/{back}/{forward}/{length}",delta)
    return result


def measure(paths,original,additional,fresh,holdout,previous,workers,validation):
    files = json.loads(paths.read_bytes())
    report = previous.read_bytes()
    check(digest(report)==REPORT,"Different reference inventory")
    records = json.loads(report)["controls"]
    check(records.keys()|{SOURCE}==files.keys() and SOURCE not in records,"Unexpected inventory")
    jobs = []
    for key,proof in sorted(records.items()):
        group = proof["group"]
        if group=="41810" or (group=="holdout")!=validation:
            continue
        folder = {"holdout":holdout,"final6":fresh,"additional10":additional}.get(group,original)
        jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(score,jobs))
    counts = Counter(c["build"] for c in cases.values())
    check(len({c["game"] for c in cases.values()})==len(cases) and
          counts==({98858:12} if validation else {98785:14,98858:45}),"Different modern recordings")
    return dict(inventory=REPORT,validation=validation,builds=counts,summary=summarize(cases),controls=cases)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    cli.add_argument("--validation",action="store_true")
    args = vars(cli.parse_args())
    dest = args.pop("output")
    result = measure(**args)
    with dest.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
    for name,row in sorted(result["summary"].items()):
        if name.endswith("/any") or name.endswith("/0-3") or name.endswith("/4+"):
            print(name,*row)
