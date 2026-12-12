"""Identify the split primary family without relying on candidate link numbers."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from stop_orders_98858 import OLD,CURRENT,BASE,INDEX


def empty(r):
    return (r["m_abil"] and r["m_abil"]["m_abilCmdData"] is None and r["m_data"]=={"None":None}
            and r["m_sequence"] and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def observe(pair):
    key,path=pair
    old=key in OLD
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,(OLD|CURRENT)[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[41810 if old else 98858]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    states,banks=timeline(tr),defaultdict(list)
    modes,heroes=Counter(),Counter()
    for r,prev,frame in iter_frames(p,raw):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            banks[u]=hero.selection(banks[u],r["m_delta"])
        if k!=27 or not r["m_abil"]:
            continue
        n,index=r["m_abil"]["m_abilLink"],r["m_abil"]["m_abilCmdIndex"]
        modes[n,index,"None" in r["m_data"]]+=1
        if not empty(r) or not banks[u] or len(banks[u])!=1:
            continue
        actor=at(states.get(divmod(banks[u][0],1<<(18 if old else 22)),()),t)
        if not actor or actor[0]>=t or actor[1:]!=("HeroGreymane",users[u],True):
            continue
        check(encode_game_events([dict(strip(r),_gameloop=t-prev)],p)==frame,"Source frame")
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Current frame")
        heroes[n,index,r["m_cmdFlags"]]+=1
    return old,modes,heroes


def identify(entries,old):
    modes=sum((m for historical,m,h in entries if historical==old),Counter())
    heroes=sum((h for historical,m,h in entries if historical==old),Counter())
    candidate=set()
    expected={0,3,4} if old else {0,1}
    for n in {key[0] for key in modes}:
        if {i for link,i,empty in modes if link==n}!=expected or any(k==n and not e for k,i,e in modes):
            continue
        if heroes[n,0,256] and heroes[(n,4,260) if old else (n,1,33554688)]:
            candidate.add(n)
    check(len(candidate)==1,"Primary role absent or ambiguous")
    n,=candidate
    return n,heroes[n,0,256]


def rebuild(a,src,dst):
    p=load_protocol(41810)
    pinned(a.source,635140,SOURCE)
    with closing(MPQArchive(a.source)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
    check(digest(game)==SOURCE_GAME_SHA256,"Historical events")
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    states=timeline(tr)
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    occupied={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(base),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(occupied)==26715,"Parent ledger")
    used={(r["_userid"]["m_userId"],r["m_sequence"]) for r in occupied.values() if r["_eventid"] in (27,103,104,105)}
    banks,anchors=defaultdict(list),{}
    instances,maxkey=Counter(),Counter()
    expected=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            banks[u],anchors[u]=hero.selection(banks[u],r["m_delta"]),i
        if k not in (27,103,104,105):
            continue
        seq=r.get("m_sequence") or 0
        high=maxkey[u]
        maxkey[u]=max(high,seq)
        instances[u,seq]+=1
        if k!=27 or (r["m_abil"] or {}).get("m_abilLink")!=src:
            continue
        check(empty(r) and r["m_cmdFlags"]==256 and r["m_abil"]["m_abilCmdIndex"]==0,"Historical mode")
        check(i not in occupied and seq>high and (u,seq) not in used,"Order already in use")
        check(banks[u] and len(banks[u])==1 and anchors[u] in occupied,"Selection history")
        b,actor=occupied[anchors[u]],banks[u][0]
        check(b["_eventid"]==28 and b["_userid"]==r["_userid"] and b["m_controlGroupId"]==10
              and b["m_delta"]["m_addUnitTags"]==[hero.expanded(actor)],"Ancestor selection")
        caster=live(actor,t,users[u])
        check(caster and caster[0]=="HeroGreymane","Actor identity")
        row=strip(r)
        event=dict(row,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=dst))
        expected.append((i,row,prev,frame,event))
    check(len(expected)==13 and all(instances[r["_userid"]["m_userId"],r["m_sequence"]]==1
                                    for _,r,_,_,_ in expected),"Source scope or sequence reuse")
    return p,expected


def compare(p,expected,wire,ledger):
    check(json.loads(ledger)==[[i,r["_gameloop"],27] for i,r,_,_,_ in expected],"Ordinal ledger")
    target=target_protocol()
    rows=list(target.decode_replay_game_events(wire))
    check(len(rows)==len(expected),"Row count")
    prior,native=0,[]
    for (_,src,prev,frame,converted),row in zip(expected,rows,strict=True):
        check(strip(row)==converted,"Altered order")
        native.append(native_row(row,prior,target))
        prior=row["_gameloop"]
        restored=dict(strip(row),_gameloop=prior-prev,m_abil=dict(row["m_abil"],m_abilLink=src["m_abil"]["m_abilLink"]))
        del restored["m_vector"]
        check(encode_game_events([restored],p)==frame,"Source frame inverse")
    check(native_encode(native)==wire and [item.event for item in iter_game_events(wire)]==native,"Wire mismatch")


def audit(a):
    files={digest(f.read_bytes()):f for f in a.references}
    check(set(files)==set(OLD)|set(CURRENT) and len(a.references)==6,"Wrong references")
    with ProcessPoolExecutor(a.workers) as pool:
        entries=list(pool.map(observe,files.items()))
    src,older=identify(entries,True)
    dst,current=identify(entries,False)
    p,expected=rebuild(a,src,dst)
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    ledger=(a.branch/"ordinals.private.json").read_bytes()
    compare(p,expected,wire,ledger)
    rejected=[]

    def reject(name,body,index):
        try:
            compare(p,expected,body,index)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted damaged input")

    reject("omitted ledger row",wire,json.dumps(json.loads(ledger)[:-1]))
    for field in ("m_abilLink","m_abilCmdIndex","m_sequence","m_cmdFlags","m_userId","m_abilCmdData"):
        rows=deepcopy([r for _,_,_,_,r in expected])
        row=rows[0]
        obj=row if field in row else row["_userid"] if field=="m_userId" else row["m_abil"]
        obj[field]=22 if field=="m_abilLink" else (obj[field] or 0)+1
        reject(field,encode_game_events(rows,target_protocol()),ledger)
    return dict(rows=len(expected),source_frames_restored=len(expected),source_link=src,target_link=dst,
                historical_selected_primary=older,current_selected_primary=current,rejected=rejected,
                wire_sha256=digest(wire),ledger_sha256=digest(ledger),playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","curve","intervals","parent","branch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=6,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    a=cli.parse_args()
    result=audit(a)
    with a.output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result)
