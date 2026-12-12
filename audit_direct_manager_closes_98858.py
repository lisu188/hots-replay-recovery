"""Independently recover the 62 native manager frames using full source game frames and the protected parent."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events, iter_game_events
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical


PARENT = ((214133,"a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a"),
          (369466,"92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8"),
          (2990215,"5d4659dfaf7ed881103d849a9b2e3456ba019935bfba46c50d01d0e7d6a14299"))


def compact(value):
    return json.dumps(value,separators=(",",":")).encode()


def absolute(raw,index):
    parsed={}
    loop=0
    for (i,t,k),f in zip(json.loads(index),iter_game_events(raw),strict=True):
        ev=f.event
        loop+=ev.delta
        check((loop,ev.event_id)==(t,k) and i not in parsed,"Wrong native frame position")
        parsed[i]=(loop,ev)
    check(list(parsed)==sorted(parsed),"Ordinal ledger unordered")
    return parsed


def encode_rows(rows):
    prev=0
    events=[]
    idx=[]
    for i,(t,r) in sorted(rows.items()):
        events.append(replace(r,delta=t-prev))
        idx.append([i,t,r.event_id])
        prev=t
    return encode_game_events(events),compact(idx)


def audit(source,baseline,branch,receipt,composed=None):
    pinned(source,635140,SOURCE)
    base,base_idx,base_account=[pinned(baseline/name,*pin) for name,pin in
                                zip(("game-inputs.private.bin","ordinals.private.json","source-accounting.private.jsonl"),PARENT)]
    parent=absolute(base,base_idx)
    p=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    by_user=defaultdict(list)
    times=Counter()
    offset=prev=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        n,tail=divmod(r["_bits"],8)
        check(not tail and n>0 and offset+n<=len(raw),"Bad original frame")
        if k in (25,27,28,29,101,102,103,104,105):
            by_user[u].append((i,t,k,r,prev,offset,n))
        if k==27:
            times[u,r["m_sequence"]]+=1
        prev=t
        offset+=n
    check(offset==len(raw),"Incomplete original game stream")
    selected={}
    excluded={29819:29820,35594:35595,44908:44909,56840:56841}
    for user,rows in by_user.items():
        for earlier,later in zip(rows,rows[1:]):
            j,time,kind,old,oldprev,off,n=earlier
            i,t,k,r,rprev,offset,length=later
            if (kind,k)!=(27,103) or t!=time or old["m_cmdFlags"]!=0x110108 or old["m_abil"] is not None:
                continue
            if (set(old["m_data"])!={"TargetPoint"} or old["m_otherUnit"] is not None or
                old["m_unitGroup"] is not None or r["m_state"]!=0):
                continue
            seq=old["m_sequence"]
            if times[user,seq]!=1:
                continue
            check(encode_physical(p,old,oldprev)==raw[off:off+n] and encode_physical(p,r,rprev)==raw[offset:offset+length],
                  "Source framing changed")
            anchor=parent[j][1]
            check(parent[j][0]==t and anchor.event_id==27 and anchor.user_id==user and
                  anchor.payload[0:2]==(0x88108,None) and anchor.payload[3:]==(None,seq,None,None) and
                  i not in parent and r["m_sequence"] is None,"Wrong source or parent slot")
            if j in excluded:
                check(excluded[j]==i,"Wrong excluded close")
                continue
            selected[i]=(t,GameEvent(0,user,103,(0,seq)))
    wire,idx=encode_rows(selected)
    check(len(selected)==62 and wire==(branch/"game-inputs.private.bin").read_bytes() and
          idx==(branch/"ordinals.private.json").read_bytes(),"Independent pre-grammar bytes differ")
    both,both_idx=encode_rows({**parent,**selected})
    cold=absolute(both,both_idx)
    recovered=encode_rows({j:cold[j] for j in parent})
    check(recovered==(base,base_idx),"Removing additions did not recover the protected parent")
    result=dict(source=SOURCE,branch_rows=len(selected),excluded=sorted(excluded.items()),native_wire_sha256=digest(wire),
                native_ledger_sha256=digest(idx),combined_rows=len(cold),combined_wire_bytes=len(both),
                combined_wire_sha256=digest(both),combined_ledger_sha256=digest(both_idx),
                protected_parent_wire_bytes=len(base),protected_parent_wire_sha256=digest(recovered[0]),
                protected_parent_ledger_sha256=digest(recovered[1]))
    if composed:
        all_rows=absolute((composed/"game-inputs.private.bin").read_bytes(),(composed/"ordinals.private.json").read_bytes())
        check(encode_rows({i:all_rows[i] for i in selected})==(wire,idx) and
              encode_rows({i:all_rows[i] for i in parent})==(base,base_idx),"Committed family or parent differs")
        account=(composed/"source-accounting.private.jsonl").read_bytes().splitlines()
        check(len(account)==104257,"Unexpected composed accounting size")
        stripped=[]
        for i,line in enumerate(account):
            entry=json.loads(line)
            if i in all_rows and i not in parent:
                if i in selected:
                    check("direct_manager_closes" in entry[4],"Missing composed branch attribution")
                entry=entry[:4]+[None]
            stripped.append(compact(entry)+b"\n")
        check(b"".join(stripped)==base_account,"Removing additions does not recover the full parent accounting")
        result.update(actual_composed_rows=len(all_rows),protected_account_sha256=digest(base_account))
    with receipt.open("xb") as out:
        out.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","baseline","branch","receipt"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--composed",type=Path)
    print(audit(**vars(cli.parse_args())))
