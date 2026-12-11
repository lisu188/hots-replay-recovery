"""Independently recover each selected close from its issuing record, earlier target rows and original physical frame."""
import argparse
from collections import Counter,defaultdict
from contextlib import closing
import json
from pathlib import Path
from encoders import encode_game_events
from literal_inputs_98785 import check,digest,native_row,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source,baseline,stream,receipt):
    pinned(source,635140,SOURCE)
    p=target_protocol();old=load_protocol(41810)
    rcp=json.loads(receipt.read_bytes())
    original_indices=json.loads(pinned(baseline/"ordinals.private.json",363784,"dc55f8c180d9f71541e34771bb5030a541c6458f2249fe5b52f03c0398a0e4ad"))
    original_wire=pinned(baseline/"game-inputs.private.bin",208470,"6111d39987a70e84004b4721cc84636260b9551286fc678783a2c5d09d2c5d6c")
    parent={i:r for (i,t,k),r in zip(original_indices,p.decode_replay_game_events(original_wire),strict=True)
            if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(parent)==22092,"Corrupt parent ledger")
    index=json.loads((stream/"ordinals.private.json").read_bytes());claims=defaultdict(list)
    for proof in json.loads((stream/"source-anchors.private.json").read_bytes()):
        claims[proof["ordinal"]].append(proof)
    ids=[i for i,t,k in index]
    check(ids==sorted(set(ids)) and set(ids)==claims.keys() and set(ids).isdisjoint(parent),"Invalid detached ledger")
    with closing(MPQArchive(source)) as arc:raw=read_member(arc,"replay.game.events")
    by_user=defaultdict(list);locator={};offset=prev=0;rows=0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        t,u,k=r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"];n,rest=divmod(r["_bits"],8)
        check(n and not rest,"Invalid frame size")
        if k in (25,27,28,29,101,102,103,104,105):
            current=by_user[u]
            locator[i]=u,len(current)
            current.append((i,r,prev,offset,n))
        prev=t;offset+=n;rows+=1
    check(offset==len(raw) and rows==104257,"Source accounting incomplete")
    out=[];distinct=set();proof_count=0
    for i,t,k in index:
        u,j=locator[i];user=by_user[u]
        _,close,prior,pos,n=user[j]
        check((k,close["_eventid"],close["m_state"],close["_gameloop"],close["m_sequence"])==(103,103,0,t,None),
              "Different source close")
        backward=j-1
        while backward>=0 and user[backward][1]["_eventid"] in (104,105):backward-=1
        check(backward>=0,"No preceding order")
        ix,cmd,_,_,_=user[backward]
        check(cmd["_eventid"]==27 and ix in parent,"Missing independently verified issuer")
        seq=parent[ix]["m_sequence"]
        check(cmd["m_sequence"]==seq and cmd["_userid"]==parent[ix]["_userid"]==close["_userid"],"Source issuer differs")
        enclosed=raw[pos:pos+n]
        check(encode_game_events([dict(close,_gameloop=t-prior)],old)==enclosed,"Enclosing physical close differs")
        for proof in claims[i]:
            anchors=proof["anchors"];label=proof["rule"]
            case=rcp["rules"][label]
            check(case["accepted"] and not case["historical"]["differences"] and all(g["matches"]>0 and g["witnesses"]>=2 and
                  not g["differences"] and not g["absent"] for g in case["native"]),"Reference counterexample or missing held-out support")
            if label.startswith("all/"):actual=[item[0] for item in user[backward+1:j]]
            elif label.startswith("two/"):actual=[item[0] for item in user[j-2:j]]
            else:actual=[user[j-1][0]]
            check(actual==anchors and digest(enclosed)==proof["source_sha256"] and ix==proof["issuer"],"Different anchor positions")
            for anchor in anchors:
                au,aj=locator[anchor];_,a,ap,ao,an=by_user[au][aj];b=parent[anchor]
                check(au==u and ix<anchor<i and b["m_sequence"]==seq and b["_userid"]==close["_userid"] and
                      a["_eventid"]==b["_eventid"] and b["_eventid"] in (104,105) and a["m_sequence"] in (None,seq),"Different resolved anchor")
                check(encode_game_events([dict(a,_gameloop=a["_gameloop"]-ap)],old)==raw[ao:ao+an],"Original anchor frame differs")
                distinct.add(anchor)
            proof_count+=1
        row=dict(close,m_sequence=seq);row.pop("_bits");out.append(row)
    data=(stream/"game-inputs.private.bin").read_bytes();native=[]
    for j,r in enumerate(out):native.append(native_row(r,0 if not j else out[j-1]["_gameloop"],p))
    check(native_encode(native)==encode_game_events(out,p)==data and [f.event for f in iter_game_events(data)]==native and
          len(data)==rcp["wire_bytes"] and digest(data)==rcp["wire_sha256"],"Detached bytes differ")
    return dict(source_rows=rows,verified_closes=len(out),anchor_records=len(distinct),accepted_rule_checks=proof_count,
                wire_bytes=len(data),wire_sha256=digest(data),sync_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","baseline","stream","receipt","output"):cli.add_argument(n,type=Path)
    a=vars(cli.parse_args());file=a.pop("output");result=audit(**a)
    with file.open("xb") as f:f.write((json.dumps(result,indent=2)+"\n").encode())
    print(result)
