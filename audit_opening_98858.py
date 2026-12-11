"""Independently audit the source tracker identities and search physical native sync members."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from opening_unit_radii import check
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def digest(p, expected, normalized=False):
    raw=p.read_bytes()
    if normalized:
        raw=raw.replace(b"\r\n",b"\n")
    check(sha256(raw).hexdigest()==expected,"input identity differs: "+p.name)
    return raw


def opening(proto, raw):
    out=[]
    for row in proto.decode_replay_tracker_events(raw):
        t=row["_gameloop"]
        if t>64:
            break
        if row["_eventid"]==1:
            out.append((t,row["m_unitTagIndex"],row["m_unitTagRecycle"],row["m_unitTypeName"].decode(),
                        row["m_controlPlayerId"],row["m_x"],row["m_y"]))
    return out


def audit(a):
    p=target_protocol()
    digest(a.ten,SOURCE)
    with closing(MPQArchive(a.ten)) as arc:
        original=opening(load_protocol(41810),read_member(arc,"replay.tracker.events"))
    projected=opening(p,digest(a.projected,"5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6"))
    check(projected==original and len(original)==176,"opening tracker mismatch")
    ledger=json.loads(digest(a.ledger,"2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d"))
    heroes=json.loads(digest(a.heroes,"c5c9ef1b95465c2607d448280abe368d301412ea0e4089c52520987842c0cfc2",True))["ordinary_hero_creations"]
    def fields(i,name,value):
        t,slot,gen,u,owner,x,y=original[i]
        low,cx,cy,radius=unpack("<IHHI",bytes.fromhex(value))
        check((slot,gen,u)==(i,1,name) and (low&0x3fff)==i and (low>>14)&15==owner and
              (cx,cy)==(x//2,y//2) and (low>>20)&1==x%2 and (low>>23)&1==y%2,
              "mismatch with physical tracker at slot "+str(i))
    for row in ledger:
        fields(row["slot"],row["unit"],row["value"])
    for row in heroes:
        fields(row["unit_index"],row["unit"],row["ordinary_descriptor"])
    additional={r["sha256"]:r["bytes"] for r in json.loads(digest(a.additional,"4535a689ed04229935e93345d53f9f8129d9c52da1a09dd204ca44558b0de74d",True))}
    old=json.loads(digest(a.cohort,"798fee93da2b6f7b46ff9fee19c5d232075cffe337412432a1e0213f78344c78"))
    check(all(old[k]==additional[k] for k in set(old)&set(additional)),"overlap length")
    heldout={k:v for k,v in additional.items() if k not in old}
    paths={p.name.split(".")[0]:p for d in a.directory for p in d.glob("*.StormReplay")}
    reports={}
    repeated=defaultdict(list)
    for key,n in sorted((old|heldout).items()):
        file=paths[key]
        check(len(digest(file,key))==n,"length")
        with closing(MPQArchive(file)) as arc:
            h=p.decode_replay_header(arc.header["user_data_header"]["content"])
            v=h["m_version"]
            check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(98858,)*3 and h["m_ngdpRootKey"]["m_data"].hex()==ROOT,"target mismatch")
            raw=read_member(arc,"replay.sync.events")
            births=opening(p,read_member(arc,"replay.tracker.events"))
        rows=decode_sync(raw)
        check(encode_sync(rows)==raw and rows[0].gameloop==64,"physical sync mismatch")
        counts=Counter(r.event_id for r in rows)
        zero=[b for b in births if b[0]==0]
        pre=[b for b in births if b[0]>0]
        # Group only by these matter-of-record rows: same list leaves game events, actors and seed free.
        signature=sha256(json.dumps(zero,separators=(",",":")).encode()).hexdigest()
        repeated[signature].append((rows[0].value_u16,key))
        reports[key]=dict(bytes=n,heldout=key in heldout,sync_bytes=len(raw),sync_sha256=sha256(raw).hexdigest(),
                          game_loops=[rows[0].gameloop,rows[-1].gameloop],kinds=dict(counts),
                          total_vector_words=sum(len(r.words or ()) for r in rows),
                          zero_births=len(zero),early_later_births=len(pre),loop0_births_sha256=signature)
    return dict(original_and_projected_births_checked=len(original),source_cells_owners_slots_and_integer_xy_match=176,
                controls=len(reports),heldout_replays=len(heldout),markers=sum(r["kinds"].get(2,0) for r in reports.values()),
                explicit_vectors=sum(r["kinds"].get(1,0) for r in reports.values()),
                equal_loop_zero_births=[dict(recordings=len(values),distinct_first_markers=len(set(v for v,k in values)),
                                            opening_roster_plus_state_held_fixed=False)
                                        for s,values in sorted(repeated.items()) if len(values)>1],
                physical_controls=reports)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("ten","projected","ledger","heroes","cohort","additional"):
        parser.add_argument(name,type=Path)
    parser.add_argument("directory",type=Path,nargs="+")
    print(json.dumps(audit(parser.parse_args()),indent=2))
