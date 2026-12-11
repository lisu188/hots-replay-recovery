"""Verify the detached selection member from physical target rows, original frames and opening tracker births."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check,digest,native_row,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as physical_encode,iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

SAMPLES={
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e",
    "d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c",
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892",
    "dfd8454ed84aca3bd176097e0b84a003babf4676d59428762aee87cb2c920d1f",
    "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a"}


def members(path,p,build):
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=header["m_version"]
        check((v["m_build"],v["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3,"Build mismatch")
        if build==98858:check(header["m_ngdpRootKey"]["m_data"].hex()=="38e51a5494abb1b49d61d36343cf9ec3","Root mismatch")
        track=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    return track,raw


def read_controls(job):
    path,key,size=job
    pinned(path,size,key)
    p=target_protocol()
    tr,raw=members(path,p,98858)
    owners={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    life={}
    links=Counter()
    cursor=previous=j=0
    for row in p.decode_replay_game_events(raw):
        t=row["_gameloop"]
        while j<len(tr) and tr[j]["_gameloop"]<t:
            ev=tr[j]; k=ev["_eventid"]; j+=1
            if k not in (1,2,3,4,6,12):continue
            tag=ev["m_unitTagIndex"]*4194304+ev["m_unitTagRecycle"]
            if k in (1,6):life[tag]=[ev["m_unitTypeName"].decode(),ev["m_controlPlayerId"],True]
            elif tag in life:
                if k==2:life[tag][2]=False
                if k==3:life[tag][1]=ev["m_controlPlayerId"]
                if k==4:life[tag][0]=ev["m_unitTypeName"].decode()
                if k==12:life[tag][2]=True
        n,rest=divmod(row["_bits"],8)
        check(n>0 and not rest,"Invalid framing")
        if row["_eventid"]==28 and row["m_controlGroupId"]==10:
            d=row["m_delta"]
            if len(d["m_addSubgroups"])==len(d["m_addUnitTags"])==1:
                g=d["m_addSubgroups"][0]
                actor=life.get(d["m_addUnitTags"][0])
                if actor and actor[2] and actor[1]==owners.get(row["_userid"]["m_userId"]):
                    physical=raw[cursor:cursor+n]
                    check(physical_encode([native_row(row,previous,p)])==physical,"Captured payload mismatch")
                    links[(actor[0],g["m_subgroupPriority"],g["m_intraSubgroupPriority"],g["m_count"],g["m_unitLink"])]+=1
        previous=t;cursor+=n
    check(cursor==len(raw),"Incomplete control game member")
    return links


def verify(source,tracker,baseline,stream,cohort,paths):
    p=target_protocol();old=load_protocol(41810)
    specs=json.loads(cohort.read_bytes());by_hash={digest(path.read_bytes()):path for path in paths}
    check(by_hash.keys()==SAMPLES,"Wrong witness files")
    with ProcessPoolExecutor(3) as pool:
        groups=list(pool.map(read_controls,[(by_hash[k],k,specs[k]) for k in sorted(SAMPLES)]))
    links=defaultdict(set)
    for group in groups:
        for (*spec,link),n in group.items():links[tuple(spec)].add(link)
    pinned(source,635140,SOURCE)
    tr,raw=members(source,old,41810)
    original_birth={(r["m_unitTagIndex"]<<18)+r["m_unitTagRecycle"]:r for r in tr if r["_eventid"]==1}
    now=p.decode_replay_tracker_events(pinned(tracker,19219,"5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6"))
    def identity(r):
        return tuple(r[k] for k in ("_gameloop","m_unitTypeName","m_controlPlayerId","m_upkeepPlayerId","m_x","m_y"))
    births=defaultdict(list)
    for r in now:
        if r["_eventid"]==1:births[identity(r)].append((r["m_unitTagIndex"]<<22)+r["m_unitTagRecycle"])
    ledger=json.loads((stream/"ordinals.private.json").read_bytes());want={i:(t,k) for i,t,k in ledger}
    old_ids={r[0] for r in json.loads(pinned(baseline,363655,"f5b943e7ca6723319aaf7c21845f1378a8c76ce2346ccecc2865cb7cfc479d55"))}
    check(len(ledger)==len(want)==9 and set(want).isdisjoint(old_ids),"Wrong source ordinals")
    reconstructed=[];offset=previous=count=0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        n,fragment=divmod(r["_bits"],8)
        check(not fragment and n,"Invalid original frame")
        if i in want:
            t,k=want[i]
            check((r["_gameloop"],r["_eventid"])==(t,k) and k==28 and
                  encode_game_events([dict(r,_gameloop=t-previous)],old)==raw[offset:offset+n],"Different physical original")
            row={k:deepcopy(v) for k,v in r.items() if k!="_bits"}
            d=row["m_delta"]
            g,=d["m_addSubgroups"];old_tag,=d["m_addUnitTags"];b=original_birth[old_tag]
            link,=links[b["m_unitTypeName"].decode(),g["m_subgroupPriority"],g["m_intraSubgroupPriority"],g["m_count"]]
            tag,=births[identity(b)]
            g["m_unitLink"]=link; d["m_addUnitTags"]=[tag]
            reconstructed.append(row)
        previous=r["_gameloop"];offset+=n;count+=1
    check(offset==len(raw) and count==104257,"Source accounting incomplete")
    raw_new=(stream/"game-inputs.private.bin").read_bytes()
    check(encode_game_events(reconstructed,p)==raw_new,"Independently projected bytes differ")
    frames=list(iter_game_events(raw_new))
    for pos,(row,frame) in enumerate(zip(reconstructed,frames,strict=True)):
        check(native_row(row,0 if not pos else reconstructed[pos-1]["_gameloop"],p)==frame.event,"Physical decoding differs")
    return dict(control_replays=len(groups),source_rows=count,sparse_source_rows=len(reconstructed),
                different_old_ordinals=len(set(want)-old_ids),
                wire_bytes=len(raw_new),wire_sha256=digest(raw_new),sync_records_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","tracker","baseline","stream","cohort","output"):cli.add_argument(name,type=Path)
    cli.add_argument("paths",type=Path,nargs=5)
    a=vars(cli.parse_args());out=a.pop("output")
    result=verify(**a)
    with out.open("xb") as file:file.write((json.dumps(result,indent=2)+"\n").encode())
    print(result)
