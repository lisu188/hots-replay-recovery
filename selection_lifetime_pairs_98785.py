"""Reconstruct paired Symbiote selections from the issuing player's tracker lifetimes."""
import argparse
from collections import Counter
from pathlib import Path
import json

from encoders import encode_game_events, encode_tracker_events
from first_sync_selections import opening_members
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, check, native_row, pinned
from match_selections import stream
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from symbiote_stab_98785 import CONTROLS
from verify_signed_tracker import frames


def build_pair(hero, attachment, link, user, add_time, remove_time, p, build):
    """The two times are physical frame deltas within the full enclosing game stream."""
    check(hero != attachment, "Distinct selected generations required")
    position = int(attachment > hero)
    group = dict(m_unitLink=link,m_subgroupPriority=9,m_intraSubgroupPriority=1,m_count=1)
    def frame(dt, new, mask):
        row = dict(_event=p.game_event_types[28][1],_eventid=28,_gameloop=dt,_userid={"m_userId":user},
                   m_controlGroupId=10,m_delta=dict(m_subgroupIndex=0,m_removeMask=mask,
                   m_addSubgroups=[group] if new else [],m_addUnitTags=[attachment] if new else []))
        raw=encode_game_events([row],p)
        if build==CURRENT:
            check(native_encode([native_row(row,0,p)])==raw,"Current encoders disagree")
        return raw
    return frame(add_time,True,{"None":None}),frame(remove_time,False,{"Mask":(position+1,1<<position)})


def measure(path,digest,size,build):
    pinned(path,size,digest)
    p=load_protocol(41810) if build==41810 else target_protocol()
    players,game,tracker=opening_members(path,p,build)
    events=frames(tracker,p)
    setup,heroes,_=history(r for r,*_ in events)
    player,= [player for player,h in heroes.items() if h[1]=="HeroAbathur"]
    user,=[u for u,v in players.items() if v==player]
    check(setup[user][1]==player,"Tracker and selection controller disagree")
    bits=18 if build==41810 else 22
    def tag(r):
        return (r["m_unitTagIndex"]<<bits)|r["m_unitTagRecycle"]
    primary,born,died=[],{},{}
    for r,previous,offset,width in events:
        kind=r["_eventid"];tick=r["_gameloop"]
        if kind==1 and r["m_controlPlayerId"]==player and r["m_unitTypeName"] in (b"AbathurSymbiote",b"HeroAbathur"):
            if r["m_unitTypeName"]==b"HeroAbathur":
                primary.append(tag(r))
            else:
                check(tag(r) not in born,"Duplicate Symbiote generation")
                born[tag(r)]=tick
        elif kind==2 and tag(r) in born:
            check(tag(r) not in died,"Duplicate Symbiote death")
            died[tag(r)]=tick
        else:
            continue
        check(encode_tracker_events([{**r,"_gameloop":tick-previous}],p)==tracker[offset:offset+width],
              "Tracker generation frame differs")
    hero,=primary
    selections,other_writes=stream(p,game)
    check(not other_writes,"Unexpected control bank edits")
    owned=[(i,r,pr,wire) for i,r,pr,wire in selections if r["_userid"]["m_userId"]==user and r["m_controlGroupId"]==10]
    link=302 if build==41810 else 438
    predicted=[]
    removed_slots=Counter()
    for last,add,remove in zip(owned,owned[1:],owned[2:]):
        ordinal,a,ap,aw=add
        remove_ordinal,b,bp,bw=remove
        # Select a shape by the number of additions. The oracle below sees the
        # preceding selection clock and tracker events, never the recorded tag, link or removal bits.
        if len(a["m_delta"]["m_addUnitTags"])!=1 or b["m_delta"]["m_addUnitTags"]:
            continue
        start,stop=a["_gameloop"],b["_gameloop"]
        candidates=[k for k,t in born.items() if last[1]["_gameloop"]<t<=start and
                    k in died and start<=died[k]<=stop]
        if len(candidates)!=1:
            continue
        k,=candidates
        a_wire,b_wire=build_pair(hero,k,link,user,start-ap,stop-bp,p,build)
        check((a_wire,b_wire)==(aw,bw),"Tracker-only prediction disagrees with a physical selection")
        predicted.append((ordinal,remove_ordinal,born[k],died[k],start-born[k],stop-died[k]))
        removed_slots[int(k>hero)]+=1
    measured_ordinals = {i for a,b,*_ in predicted for i in (a,b)}
    check(len(measured_ordinals)==2*len(predicted),"Overlapping predicted rows")
    return dict(sha256=digest,build=build,source_or_control_generations=len(born),independent_physical_pairs=len(predicted),
                both_tags_and_mask_withheld=True,covered_frame_bytes=sum(len(w) for i,r,pr,w in owned
                        if i in measured_ordinals),
                removal_positions=dict(sorted(removed_slots.items())),
                selection_same_loop_as_birth=sum(s==0 for a,b,c,d,s,t in predicted),
                removal_same_loop_as_death=sum(t==0 for a,b,c,d,s,t in predicted)),predicted


def run(source,controls):
    from hashlib import sha256
    source_result,pairs=measure(source,SOURCE,635140,41810)
    by_id={sha256(p.read_bytes()).hexdigest():p for p in controls}
    check(len(controls)==len(by_id) and by_id.keys()==CONTROLS.keys(),"Wrong physical control set")
    native=[measure(by_id[h],h,n,CURRENT)[0] for h,n in sorted(CONTROLS.items())]
    return dict(source=source_result,current_controls=native,
                current_confirmed_pairs=sum(c["independent_physical_pairs"] for c in native),
                target_ten_dynamic_tags_supplied=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("controls",nargs=2,type=Path)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
