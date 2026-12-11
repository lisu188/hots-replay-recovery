"""Rebuild TEN's game input stream through the first sync marker with real 98785 catalog witnesses."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import islice
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_game_events as named_encode
from first_point_commands import COMMANDS, ISSUE, UPDATE, analyze as old_points, first_issue
from first_sync_game import game, opening
from first_sync_selections import opening_members, single, encode_frame
from initial_point_sessions import analyze as old_sessions
from literal_inputs_98785 import (CONTROLS, CURRENT, DRAGON, ROOT_KEY, check, digest, native_row,
                                 pinned, read_case)
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from verify_first_sync_inputs import TRACKER

MORE = {
    DRAGON:1454835,
    "7e4a58a27a7b365f369a841cd3609761483c4b9294319cfabb86dd566906f736":1596557,
    "1cd9a1f8fc4d0186d7a82329c55e7d45670868fde78c01d6ea6b4b399f47693c":934020,
    "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288":1148070,
}
BASE = "e0b0ae027d152539b26714e10cf1788055cc18bd46cec73e57b2e13d8988db17"
LEDGER = "1de8e3f72245f060af73bf6badb15fd9f25ce64834e5d5fecf24011d204e110f"
HEROES = {b"HeroGreymane", b"HeroFaerieDragon", b"HeroAnubarak", b"HeroKaelthas"}


def births(protocol,data,limit):
    alive={}
    invalid={}
    for row in protocol.decode_replay_tracker_events(data):
        if row["_gameloop"]>limit:break
        if row["_eventid"] not in (1,2,3):continue
        tag=row["m_unitTagIndex"],row["m_unitTagRecycle"]
        if row["_eventid"]==1 and row["m_unitTypeName"] in HEROES:
            check(tag not in alive,"Repeated generation at birth")
            alive[tag]=row
        elif tag in alive:
            invalid.setdefault(tag,row["_gameloop"])
    return alive,invalid


def refs(path,h,size,target,build=CURRENT):
    # Verified native header root and build; the init-data player mapping is independent of tracker births.
    raw,_,_,_=read_case(path,h,size,build,target)
    humans,other,tracker=opening_members(path,target,build)
    check(raw==other,"Game member read methods disagree")
    limit=1500
    live,invalid=births(target,tracker,limit)
    sessions={}
    started=set()
    count=Counter()
    links=[]
    prev=offset=0
    for row in target.decode_replay_game_events(raw):
        tick=row["_gameloop"]
        if tick>limit:break
        n,rest=divmod(row["_bits"],8)
        check(n and not rest,"Invalid frame size")
        kind,uid=row["_eventid"],row["_userid"]["m_userId"]
        chosen=single(row) if kind==28 else None
        if chosen:
            tag,group=chosen
            pair=tag>>22,tag&0x3fffff
            birth=live.get(pair)
            if (birth and birth["_gameloop"]<=tick<invalid.get(pair,limit+1)
                    and birth["m_controlPlayerId"]==birth["m_upkeepPlayerId"]==humans.get(uid)):
                check(encode_frame(row,prev,target)==raw[offset:offset+n],"Native selection differs")
                links.append(dict(hero=birth["m_unitTypeName"].decode(),unit_link=group["m_unitLink"],
                                  subgroup=group["m_subgroupPriority"],intra=group["m_intraSubgroupPriority"],
                                  count=group["m_count"],birth_loop=birth["_gameloop"],selection_loop=tick))
        if kind in COMMANDS:
            if uid not in started:
                started.add(uid)
                # The same field predicate is now tested against physical 98785 frames.
                if first_issue(row,98348):
                    check(row["m_sequence"]==1 and native_encode([native_row(row,prev,target)])==raw[offset:offset+n],
                          "Different opening point-command state")
                    sessions[uid]=1
                    count["issues"]+=1
            elif uid in sessions:
                sequence=sessions[uid]
                if kind==UPDATE or (kind==103 and row["m_state"]==0):
                    check(row["m_sequence"]==sequence and native_encode([native_row(row,prev,target)])==raw[offset:offset+n],
                          "Different current point-command update")
                    count["updates" if kind==UPDATE else "closes"]+=1
                if kind!=UPDATE:
                    del sessions[uid]
        offset+=n
        prev=tick
    return dict(sha256=h,bytes=size,selection_witnesses=links,opening_point_commands=dict(count))


def generate(source,tracker_prefix,baseline,controls,extra,output):
    check(not output.exists(),"Use a new private output directory")
    target=target_protocol()
    references=[refs(controls/(h+".StormReplay"),h,n,target) for h,n in sorted(CONTROLS.items())]
    references.extend(refs(extra/(h+".private.StormReplay"),h,n,target) for h,n in sorted(MORE.items()))
    return rebuild(source,tracker_prefix,baseline,output,references,CURRENT,ROOT_KEY,141044,BASE,LEDGER)


def rebuild(source,tracker_prefix,baseline,output,references,build,root,base_length,base_sha,ledger_sha):
    check(not output.exists(),"Use a new private output directory")
    old,raw=game(source,SOURCE,41810)
    target=target_protocol()
    observations=defaultdict(set)
    for record in references:
        for r in record["selection_witnesses"]:
            observations[r["hero"].encode()].add((r["unit_link"],r["subgroup"],r["intra"],r["count"]))
    check(set(observations)==HEROES,"Missing a required hero/link reference")
    check(all(len({v[0] for v in rows})==1 for rows in observations.values()),"Conflicting unit catalog links")
    check({r["hero"].encode() for c in references for r in c["selection_witnesses"]
           if r["birth_loop"]<r["selection_loop"]}==HEROES,"Missing a selection following a strictly earlier birth")
    check(sum(all(r["opening_point_commands"].get(k,0)>0 for k in ("issues","updates","closes"))
              for r in references)>=2,"Insufficient current point-session references")
    users,again,original_tr=opening_members(source,old,41810)
    check(again==raw,"Wrong source game stream")
    historical,revoked=births(old,original_tr,64)
    startup=tracker_prefix.read_bytes()
    check(len(startup)==14612 and digest(startup)==TRACKER,"Different conditional opening unit model")
    predicted,invalid=births(target,startup,64)
    movement,_=old_points(source,SOURCE,41810,64)
    points=iter(target.decode_replay_game_events(movement))
    data=pinned(baseline/"game-inputs.private.bin",base_length,base_sha)
    ledger=json.loads((baseline/"ordinals.private.json").read_bytes())
    check(digest((baseline/"ordinals.private.json").read_bytes())==ledger_sha,"Unexpected literal baseline provenance")
    stored={rec[0]:(row,rec) for rec,row in zip(ledger,target.decode_replay_game_events(data),strict=True)}
    original=list(opening(raw,old))
    check(len(original)==30,"Different original opening")
    active={}
    additions=[]
    binds=[]
    for i,(r,prev,frame) in enumerate(original):
        kind,tick,uid=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if kind in (5,7,56):
            check(i in stored and tick==0,"Missing literal opening input")
            continue
        if kind==28:
            tag,g=single(r)
            pair=tag>>18,tag&0x3ffff
            src=historical[pair]
            dst=predicted[pair]
            check(src["_gameloop"]==dst["_gameloop"]<tick<min(revoked.get(pair,65),invalid.get(pair,65)) and
                  src["m_controlPlayerId"]==src["m_upkeepPlayerId"]==dst["m_controlPlayerId"]==
                  dst["m_upkeepPlayerId"]==users[uid] and src["m_unitTypeName"]==dst["m_unitTypeName"],
                  "Selection is outside the projected TEN unit lifetime")
            hero=src["m_unitTypeName"]
            options=[v[0] for v in observations[hero] if v[1:]==(g["m_subgroupPriority"],g["m_intraSubgroupPriority"],g["m_count"])]
            link,=options
            event=deepcopy(r)
            event["m_delta"]["m_addUnitTags"]=[pair[0]<<22|pair[1]]
            event["m_delta"]["m_addSubgroups"][0]["m_unitLink"]=link
            binds.append(dict(ordinal=i,loop=tick,hero=hero.decode(),source_link=g["m_unitLink"],target_link=link))
            active[uid]=hero
        else:
            check(kind in (ISSUE,UPDATE) and uid in active,"Command precedes its verified selection")
            event=next(points)
            check((event["_eventid"],event["_gameloop"],event["_userid"]["m_userId"])==(kind,tick,uid),
                  "Point projection belongs to a different source input")
        check(named_encode([{**r,"_gameloop":tick-prev}],old)==frame,"Different original input")
        check(i not in stored,"Repeated opening projection")
        additions.append(i)
        stored[i]=(event,[i,tick,kind])
    check(next(points,None) is None and additions==list(range(22,30)),"Incomplete opening join")
    sessions=dict(old_sessions(source,SOURCE,41810)[0])
    for i in range(26,30):
        a,b=stored[i][0],sessions[i]
        check({k:v for k,v in a.items() if k!="_bits"}=={k:v for k,v in b.items() if k!="_bits"},
              "Independent first-command projections disagree")
    next_rows=list(islice(old.decode_replay_game_events(raw),30,34))
    for i,src in enumerate(next_rows[:3],30):
        event=sessions[i]
        uid=event["_userid"]["m_userId"]
        check(uid in active and (src["_gameloop"],src["_eventid"],src["_userid"])==
              (event["_gameloop"],event["_eventid"],event["_userid"]) and event["_gameloop"]==65
              and event["_eventid"] in (103,104) and event["m_sequence"]==1 and i not in stored,
              "Unsupported continuation of first point command")
        additions.append(i)
        stored[i]=(event,[i,65,event["_eventid"]])
    gap=next_rows[-1]
    check((gap["_gameloop"],gap["_eventid"])==(68,46) and 33 not in stored,"Different first missing input")
    ordered=[stored[i] for i in sorted(stored)]
    rows=[r for r,_ in ordered]
    combined=named_encode(rows,target)
    head=named_encode(rows[:30],target)
    head65=named_encode(rows[:33],target)
    check(combined.startswith(head65) and head65.startswith(head) and rows[29]["_gameloop"]==64
          and sorted(stored)[:33]==list(range(33)),"Incomplete contiguous opening")
    prev=0
    native=[]
    for row in rows:
        native.append(native_row(row,prev,target))
        prev=row["_gameloop"]
    check(native_encode(native)==combined and [r.event for r in iter_game_events(head)]==native[:30],
          "Independent writer or opening reader differs")
    check(named_encode([e for e,rec in ordered if rec[0] not in additions],target)==data,"Parent stream was disturbed")
    ledger_wire=json.dumps([rec for _,rec in ordered],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(combined)
        (stage/"ordinals.private.json").write_bytes(ledger_wire)
        (stage/"TEN.game-through-loop64.private.bin").write_bytes(head)
        (stage/"TEN.game-through-loop65.private.bin").write_bytes(head65)
        stage.rename(output)
    result=dict(target_build=build,target_root_key=root,source_sha256=SOURCE,baseline_sha256=base_sha,
                conditional_tracker_model_sha256=TRACKER,controls=references,selections=binds,
                first_sync_loop=64,continuous_rows=30,continuous_bytes=len(head),continuous_sha256=digest(head),
                projected_inputs=len(rows),omitted_inputs=104257-len(rows),target_bytes=len(combined),
                target_sha256=digest(combined),ledger_sha256=digest(ledger_wire),
                loop65_rows=33,loop65_bytes=len(head65),loop65_sha256=digest(head65),
                first_missing_source_ordinal=33,first_missing_source_loop=68,verified_target_sync_records=0,
                full_game_member=False)
    result[f"conditional_on_{build}_opening_unit_allocation"]=True
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","tracker_prefix","baseline","controls","extra","output"):
        cli.add_argument(key,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
