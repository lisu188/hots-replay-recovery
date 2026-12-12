"""Independently measure the length, input shapes and timing of uninterrupted delayed point series."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from encoders import encode_game_events
from implicit_point_issues import eligible
from literal_inputs_98785 import ROOT_KEY,SOURCE,check,digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from unit_update_refs_98858 import HISTORICAL,cohorts

FINAL={"33331fd87de2bf36ef45568f5e1a584679fdb6fc34ce4d839aa016f8f34e3ed6",
       "49512a2218341ad2c3586e261c6a00622293d42f8cf44829e732bef55e921852",
       "c1c4b10e93a708db1cb2b337c08750a3406f0e979f9d48b1ee01bb4a75324335"}


def intervals(stream,old):
    dividers=[j for j,(_,r,_,_) in enumerate(stream) if r["_eventid"] in (25,27,28,29,101,102)]
    keys=Counter(r["m_sequence"] for _,r,_,_ in stream if r["_eventid"]==27)
    for a,b,c in zip(dividers,dividers[1:],dividers[2:]):
        previous,issuer,upcoming=(stream[v][1] for v in (a,b,c))
        if not eligible(issuer) or issuer["m_cmdFlags"]!=(0x100108 if old else 0x80108):continue
        seq=issuer["m_sequence"]
        if seq is None or keys[seq]!=1 or previous["_eventid"]!=27 or upcoming["_eventid"]!=27:continue
        if previous["m_sequence"]!=seq-1 or upcoming["m_sequence"]!=seq+1 or c<=b+1 or b<=a+1:continue
        closed=stream[b-1][1]
        if closed["_eventid"]!=103 or closed["m_state"]!=0 or closed["_gameloop"]>=issuer["_gameloop"]:continue
        if any(r["_eventid"]!=104 for _,r,_,_ in stream[a+1:b-1]):continue
        batch=stream[b+1:c]
        if batch[0][1]["_gameloop"]<=issuer["_gameloop"] or any(r["_eventid"]!=104 for _,r,_,_ in batch):continue
        signature=(previous["m_abil"] is not None and set(previous["m_data"])=={"None"} and
                   upcoming["m_abil"] is not None and set(upcoming["m_data"])=={"TargetPoint"})
        yield stream[a],stream[b-1],stream[b],stream[c],batch,signature


def read(path,build):
    old=build==41810;p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.game.events")
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build]),"wrong build/root")
    users=defaultdict(list);offset=prior=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        size,remain=divmod(r["_bits"],8)
        check(not remain and size>0,"invalid source frame")
        if r["_eventid"] in (25,27,28,29,101,102,103,104,105):
            users[r["_userid"]["m_userId"]].append((i,r,prior,raw[offset:offset+size]))
        offset+=size;prior=r["_gameloop"]
    check(offset==len(raw),"wrong raw length")
    return p,users


def describe(job):
    path,key,build=job;check(digest(path.read_bytes())==key,"wrong capture hash")
    p,users=read(path,build);old=build==41810
    counts=Counter();maximum=Counter();spans=0;bad=Counter();states=Counter()
    for items in users.values():
        states.update(r["m_state"] for _,r,_,_ in items if r["_eventid"]==103)
        for prev,close,cur,nxt,run,sig in intervals(items,old):
            spans+=1;seq=cur[1]["m_sequence"];n=len(run)
            for name in (["any","matching_order_shapes"] if sig else ["any"]):
                counts[name]+=n;maximum[name]=max(maximum[name],n)
                if n>=124:counts[name+"_series_at_least_124"]+=1
            for _,r,_,frame in run:
                status="absent" if r["m_sequence"] is None else "match" if r["m_sequence"]==seq else "wrong"
                bad[status]+=1
                if sig:bad["matching_order_shapes_"+status]+=1
            if sig or key in FINAL:
                for _,r,prior,frame in [prev,close,cur,nxt]:
                    check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prior}],p)==frame,"wrong boundary bytes")
    return dict(sha256=key,build=build,series=spans,counts=counts,max_rows=maximum,observations=bad,all_manager_states=states)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("prior",type=Path);cli.add_argument("report",type=Path);cli.add_argument("controls",nargs="+",type=Path);a=cli.parse_args()
    older,_,_=cohorts(a.prior)
    paths={digest(path.read_bytes()):path for path in a.controls}
    hist=set(HISTORICAL);current=set(paths)-FINAL-older-hist
    check(len(paths)==len(a.controls)==45 and digest(" ".join(sorted(current)).encode())=="013b445822fafd3d946469e2d6cfef9bad0d72e375a48cc0d15aaf692632eab0" and FINAL|hist|older<=paths.keys(),"different native/historical cohort")
    jobs=[(v,k,41810 if k in hist else 98785 if k in older else 98858) for k,v in sorted(paths.items())]
    with ProcessPoolExecutor(max_workers=4) as pool:out=list(pool.map(describe,jobs))
    summary=[]
    for name,group in (("current24",current),("blind3",FINAL),("98785",older),("original4",hist)):
        rows=[r for r in out if r["sha256"] in group]
        counts=sum((r["counts"] for r in rows),Counter());score=sum((r["observations"] for r in rows),Counter())
        summary.append(dict(group=name,series=sum(r["series"] for r in rows),counts=counts,observations=score,
                            max_rows={k:max(r["max_rows"][k] for r in rows) for k in ("any","matching_order_shapes")}))
    a.report.write_bytes((json.dumps(dict(groups=summary,controls=out),indent=2)+"\n").encode())
