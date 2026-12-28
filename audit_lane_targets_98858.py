"""Independently recover lane attempts, field bytes and rejected source ordinals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_defender_targets_98858 import read_source, verify_fields, verify_orders
from command_snapshot_owners import OwnerHistory
from lane_targets_98858 import BASE, FIELD_BASE, FIELD_INDEX, LEDGER, MOBILE, ORDER_CONTROLS, PREVIOUS
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


TYPES={"MercLanerMeleeKnight":(562,318),"MercLanerRangedMage":(529,292),"MercLanerSiegeGiant":(558,314),
       "WizardMinion":(420,200),"FootmanMinion":(421,201),"RangedMinion":(594,335),"CatapultMinion":(378,159)}
ABILITY={("HeroKaelthas",572):387,("HeroBarbarian",261):261,("HeroGreymane",551):354,("HeroGreymane",31):26}


def gates(events,data,folder):
    """Use only the old tracker to cross-check the 40 ordered waves and 38 captured units."""
    capture=json.loads(pinned(folder/"laner-births-98858.json",16126,
        "1c07e4330a7025d99e47e6ff1e288eab75e36dc8c74b3af54b58fb113f3fc1a3"))["cases"][SOURCE]
    waves=json.loads(pinned(folder/"soldier-schedule-98858.json",13554,
        "11d8e75104b2984c42b5db1036dbd32492543fb839d0fe207202095d7a604096"))["cases"][SOURCE]
    check(capture["tracker"]==waves["tracker"]==digest(data) and capture["predicted"]["matched"]==38
          and waves["regular"]==1680 and waves["catapult_xy"]==4,"Different source tracker")
    starts=[r["_gameloop"] for r in events if r.get("m_eventName")==b"GatesOpen"]
    check(starts==[610],"Gate event")
    first={}
    by_wave=defaultdict(list)
    cats=[]
    soldiers=set()
    laners=set()
    skipped=set()
    moved=set()
    for e in events:
        if e["_eventid"]!=1:
            continue
        name=e["m_unitTypeName"].decode()
        if name not in TYPES:
            continue
        tag=(e["m_unitTagIndex"],e["m_unitTagRecycle"])
        t=e["_gameloop"]
        if name.startswith("MercLaner"):
            laners.add(tag)
            continue
        if name=="CatapultMinion":
            cats.append((t,e["m_controlPlayerId"],e["m_upkeepPlayerId"],e["m_x"],e["m_y"]))
            soldiers.add(tag)
            continue
        wave,phase=divmod(t-691,481)
        n=len(by_wave[wave])
        check(0<=wave<40 and n<42,"Soldier wave extent")
        expected,offset=divmod(n,14)
        sub=0 if offset<6 else 1 if offset<8 else 2
        owner=12 if offset in (0,1,2,6,8,9,10) else 11
        check((phase,name,e["m_controlPlayerId"],e["m_upkeepPlayerId"])==
              (3*expected+sub,("FootmanMinion","WizardMinion","RangedMinion")[sub],owner,owner),
              "Soldier grouping")
        point=e["m_x"],e["m_y"]
        if wave==0:
            first[n]=point
            skipped.add(tag)
        elif first[n]!=point:
            moved.add(tag)
        else:
            soldiers.add(tag)
        by_wave[wave].append(tag)
    check(cats==[(t,11,11,54,92) for t in (18016,18497,18978,19459)],"Catapult placement")
    check(len(by_wave)==40 and all(len(g)==42 for g in by_wave.values()) and len(laners)==38
          and len(soldiers)==1634 and len(moved)==8 and len(skipped)==42,"Incomplete birth evidence")
    return soldiers|laners,skipped,moved


def issue(r,actor,moved,modes):
    a=r["m_abil"]
    raw=r["m_cmdFlags"]
    check(r["m_otherUnit"] is r["m_unitGroup"] is None,"Unsupported extras")
    if a is None:
        check(raw==1048840,"Unexpected implicit shape")
        return dict(r,m_data={"TargetUnit":moved},m_vector=None,m_cmdFlags=524552)
    link=a["m_abilLink"]
    check(a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None,"Different ability")
    if (actor,link,raw)==("HeroKaelthas",31,256):
        return None
    newer=ABILITY[actor,link]
    flags={256:256,2097408:1048832}[raw]
    label=f"{actor[4:]}/{newer}/{flags}"
    check(modes.get(label,0)>0,"Missing observed command")
    return dict(r,m_data={"TargetUnit":moved},m_cmdFlags=flags,m_vector=None,m_abil=dict(a,m_abilLink=newer))


def recover(cases,old,owners,positions,live,users,baseline,grid,evidence,groups,proof):
    attempts={}
    fields={}
    skipped=Counter()
    repeated=set()
    place,early,displaced=groups
    for i,r,before,frame,selected,anchor,name in cases:
        k,u,t=r["_eventid"],r["_userid"]["m_userId"],r["_gameloop"]
        check(i not in baseline,"Overlapping source row")
        check(hero.encode_game_events([dict(r,_gameloop=t-before)],old)==frame,"Source frame")
        target=r["m_target"] if k==105 else r["m_data"]["TargetUnit"]
        word=target["m_tag"]
        unit=divmod(word,1<<18)
        if not 0<t<19521:
            skipped[f"{k}/outside_match"]+=1
            continue
        if unit in early or unit in displaced:
            skipped[f"{k}/first_wave" if unit in early else f"{k}/displaced_spawn"]+=1
            continue
        check(unit in place,"Unverified birth")
        # In TEN the first five tracker players belong to Order and the remainder to Chaos.
        enemy=12 if users[u]<=5 else 11
        if owners.lookup(word,t,18)==((23-enemy,23-enemy),"alive"):
            skipped[f"{k}/allied"]+=1
            continue
        check(owners.lookup(word,t,18)==((enemy,enemy),"alive")
              and (target["m_snapshotControlPlayerId"],target["m_snapshotUpkeepPlayerId"])==(enemy,enemy)
              and (target["m_targetUnitFlags"],target["m_timer"])==(111,0),"Nonordinary target")
        check(target["m_snapshotUnitLink"]==TYPES[name][0],"Unexpected source type")
        xyz=tuple(target["m_snapshotPoint"][key] for key in "xyz")
        seen=positions[word,t]
        if {p for _,p in seen}!={xyz}:
            skipped[f"{k}/same_tick"]+=1
            continue
        if hero.height(grid,*xyz[:2])!=xyz[2]:
            skipped[f"{k}/different_height"]+=1
            continue
        moved=dict(target,m_tag=hero.expanded(word),m_snapshotUnitLink=TYPES[name][1])
        if k==105:
            fields[i]=(name,moved,any(other!=u for other,_ in seen))
            continue
        caster=live(selected[0],t,users[u]) if selected and len(selected)==1 else None
        if not caster or anchor not in baseline:
            skipped["27/actor"]+=1
            continue
        selection=baseline[anchor]
        check(selection["_eventid"]==28 and selection["_userid"]==r["_userid"]
              and selection["m_controlGroupId"]==10
              and selection["m_delta"]["m_addUnitTags"]==[hero.expanded(selected[0])],"Actor mismatch")
        key=r["m_sequence"]
        check(type(key) is int and key>0,"Invalid source key")
        track=evidence[u,key]
        issues=[n for n,_,kind in track if kind==27]
        if len(issues)>1:
            if len(track)!=2 or r["m_abil"] is not None or not 0<track[1][1]-track[0][1]<=3:
                skipped["27/reuse"]+=1
                continue
            repeated.add(tuple(issues))
        order=issue(r,caster[0],moved,proof)
        if order is None:
            skipped["27/issuer_mode"]+=1
            continue
        attempts[i]=order
    for i,j in repeated:
        check(dict(attempts[i],_gameloop=attempts[j]["_gameloop"])==attempts[j],"Different repeated payload")
    check(len(attempts)==202 and len(fields)==1858 and len(repeated)==3 and skipped.total()==851,
          "Incomplete classification")
    return attempts,fields,skipped


def audit(source,wells,curve,intervals,observations,parent,prior,result):
    mobile=json.loads(pinned(observations/"mobile-target-controls-98858.json",32073,MOBILE))
    modes=json.loads(pinned(observations/"defender-order-controls-98858.json",8337,ORDER_CONTROLS))
    for name,(_,link) in TYPES.items():
        check(mobile["summary"][name]["link"]==link and mobile["summary"][name]["recordings"]==5,
              "Current type mismatch")
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    old,new=load_protocol(41810),target_protocol()
    with closing(MPQArchive(source)) as arc:
        game=read_member(arc,"replay.game.events")
        data=read_member(arc,"replay.tracker.events")
        tracker=list(old.decode_replay_tracker_events(data))
    check(digest(game)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    states=timeline(tracker)
    owners=OwnerHistory(tracker)
    users={r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"]==9}
    predicted=hero.independent_histories(hero.lobby_predictions(source,41810),tracker,hero.source_curve(curve),19521)
    live=hero.life_test(intervals,predicted,states,owners)
    rows=new.decode_replay_game_events(pinned(parent/"game-inputs.private.bin",*BASE))
    ledger=json.loads(pinned(parent/"ordinals.private.json",*LEDGER))
    baseline={i:r for (i,t,k),r in zip(ledger,rows,strict=True) if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(baseline)==27268,"Prior coverage")
    cases,frames,evidence,positions=read_source(old,game,states,types=TYPES,owners=(11,12))
    orders,fields,holds=recover(cases,old,owners,positions,live,users,baseline,grid,evidence,
                                gates(tracker,data,observations),modes["counts"]["matches"])
    branch,mutants=verify_orders(result/"orders",new,orders)
    changed=verify_fields(result/"fields",prior,frames,fields,old,new,baseline,
                          pins=(PREVIOUS,FIELD_BASE,FIELD_INDEX),sizes=(5640,7498))
    report=json.loads((result/"report.json").read_bytes())
    check(report["counts"]["status"]==dict(holds,**{"27/included":202,"105/included":1858}),
          "Different source exclusions")
    check(branch==report["branch"] and report["field_receipt"]==digest((result/"fields/report.json").read_bytes())
          and report["orders"]==ORDER_CONTROLS and report["allocation_verified"] is False,"Report mismatch")
    return dict(orders=branch,new_targets=len(fields),withheld=holds,order_mutations_rejected=mutants,
                field_mutations_rejected=changed,recovered_prior_targets=5640,updates_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","wells","curve","intervals","observations","parent","prior","result"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
