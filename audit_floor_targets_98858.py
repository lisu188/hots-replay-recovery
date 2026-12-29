"""Rebuild the vertex-floor subset using integer differences and independent state histories."""
from argparse import ArgumentParser
from collections import Counter
from struct import unpack_from
from contextlib import closing
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_defender_targets_98858 import read_source, verify_fields, verify_orders
from command_snapshot_owners import OwnerHistory
from audit_lane_targets_98858 import gates
from floor_targets_98858 import BASE, FIELD_BASE, FIELD_INDEX, FLOOR_EVIDENCE, LEDGER, MOBILE, ORDER_CONTROLS, PREVIOUS
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


SOLDIERS={"WizardMinion":(420,200),"FootmanMinion":(421,201),"RangedMinion":(594,335)}
HEROES={"HeroGreymane":(807,614),"HeroBarbarian":(63,542),"HeroKaelthas":(827,632),
        "HeroFaerieDragon":(64,470),"HeroAnubarak":(739,468),"HeroTyrande":(84,850)}
TYPES={**SOLDIERS,**HEROES}
MODES={
    ("HeroGreymane",31,256):(26,256),
    ("HeroGreymane",551,256):(354,256),
    ("HeroGreymane",551,2097408):(354,1048832),
    ("HeroGreymane",555,2097408):(357,1048832),
    ("HeroBarbarian",261,2097408):(261,1048832),
    ("HeroKaelthas",572,2097408):(387,1048832),
    ("HeroKaelthas",572,256):(387,256),
    ("HeroFaerieDragon",126,256):(270,256),
    ("HeroFaerieDragon",410,256):(186,256),
    ("HeroTyrande",115,256):(668,256),
    ("HeroTyrande",351,256):(674,256),
}


def clipped(grid,x,y):
    width,height=unpack_from("<II",grid,8)
    cx,cy=x>>12,y>>12
    if not (0<=cx<width-1 and 0<=cy<height-1):
        return None
    h=[]
    for row in (cy,cy+1):
        a,b=unpack_from("<II",grid,64+4*(row*width+cx))
        if not (65536<=a<98304 and 65536<=b<98304):
            return None
        a,b=max(a-65536,1984),max(b-65536,1984)
        h.append((a<<4)+(((b-a)*(x&4095))>>8))
    return h[0]+(((h[1]-h[0])*(y&4095))>>12)


def translate(row,caster,target):
    ability=row["m_abil"]
    raw=row["m_cmdFlags"]
    check(row["m_otherUnit"] is row["m_unitGroup"] is None,"Unsupported extras")
    if ability is None:
        check(raw==1048840,"Unexpected implicit shape")
        return dict(row,m_data={"TargetUnit":target},m_vector=None,m_cmdFlags=524552)
    check(ability["m_abilCmdIndex"]==0 and ability["m_abilCmdData"] is None,"Different ability")
    key=caster,ability["m_abilLink"],raw
    if key not in MODES:
        return None
    link,flags=MODES[key]
    return dict(row,m_data={"TargetUnit":target},m_abil=dict(ability,m_abilLink=link),m_cmdFlags=flags,m_vector=None)


def exact_pair(track,issues,rows):
    if (len(track)!=2 or len(issues)!=2 or not 1<=track[1][1]-track[0][1]<=3
            or any(i not in rows for i in issues)):
        return False
    first,second=(rows[i] for i in issues)
    return (first["m_abil"] is second["m_abil"] is None
            and {k:v for k,v in first.items() if k!="_gameloop"}==
                {k:v for k,v in second.items() if k!="_gameloop"})


def recover(cases,old,owners,positions,live,users,baseline,grid,evidence,groups):
    rows={i:r for i,r,*_ in cases if r["_eventid"]==27}
    attempts={}
    fields={}
    skipped=Counter()
    repeated=set()
    place,early,displaced=groups
    for i,r,before,frame,selected,anchor,name in cases:
        k,u,t=r["_eventid"],r["_userid"]["m_userId"],r["_gameloop"]
        target=r["m_target"] if k==105 else r["m_data"]["TargetUnit"]
        xyz=tuple(target["m_snapshotPoint"][key] for key in "xyz")
        x,y,z=xyz
        expected=clipped(grid,x,y)
        if expected is None or expected==hero.height(grid,x,y):
            continue
        check(i not in baseline and 0<t<19521,"Overlapping or late row")
        check(hero.encode_game_events([dict(r,_gameloop=t-before)],old)==frame,"Source frame")
        family="soldier" if name in SOLDIERS else "hero"
        prefix=f"{k}/{family}/"
        if expected+(4096 if name=="HeroFaerieDragon" else 0)!=z:
            skipped[prefix+"height"]+=1
            continue
        word=target["m_tag"]
        unit=divmod(word,1<<18)
        if name in SOLDIERS:
            if unit in early or unit in displaced:
                skipped[prefix+("first_wave" if unit in early else "displaced_spawn")]+=1
                continue
            check(unit in place,"Unverified birth")
            enemy=12 if users[u]<=5 else 11
            if owners.lookup(word,t,18)==((23-enemy,23-enemy),"alive"):
                skipped[prefix+"allied"]+=1
                continue
            pair=enemy,enemy
            check(owners.lookup(word,t,18)==(pair,"alive"),"Unexpected soldier lifetime")
        else:
            who=live(word,t,target["m_snapshotControlPlayerId"])
            if not who:
                skipped[prefix+"target_life"]+=1
                continue
            check(who[0]==name,"Different hero")
            pair=who[1]
        check((target["m_snapshotControlPlayerId"],target["m_snapshotUpkeepPlayerId"])==pair and
              (target["m_targetUnitFlags"],target["m_timer"])==(111,0),"Nonordinary target")
        check(target["m_snapshotUnitLink"]==TYPES[name][0],"Unexpected source type")
        seen=positions[word,t]
        if {p for _,p in seen}!={xyz}:
            skipped[prefix+"same_tick"]+=1
            continue
        moved=dict(target,m_tag=hero.expanded(word),m_snapshotUnitLink=TYPES[name][1])
        if k==105:
            fields[i]=(name,moved,any(other!=u for other,_ in seen))
            continue
        caster=live(selected[0],t,users[u]) if selected and len(selected)==1 else None
        if not caster or anchor not in baseline:
            skipped[prefix+"actor"]+=1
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
            if not exact_pair(track,issues,rows):
                skipped[prefix+"reuse"]+=1
                continue
            repeated.add(tuple(issues))
        order=translate(r,caster[0],moved)
        if order is None:
            skipped[prefix+"issuer_mode"]+=1
            continue
        attempts[i]=order
    for i,j in repeated:
        check(i in attempts and j in attempts and dict(attempts[i],_gameloop=attempts[j]["_gameloop"])==attempts[j],
              "Missing or different repeated payload")
    check(len(attempts)==125 and len(fields)==811 and len(repeated)==1,"Incomplete classification")
    return attempts,fields,skipped


def audit(source,wells,curve,intervals,observations,parent,prior,result):
    floors=json.loads(pinned(observations/"terrain-floor-98858.json",*FLOOR_EVIDENCE))
    check(floors["threshold"]==31744 and SOURCE not in floors["control_estimates"],"Terrain bound")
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

    check(len(baseline)==27470,"Prior coverage")
    cases,frames,evidence,positions=read_source(old,game,states,types=TYPES,owners=tuple(range(1,13)))
    orders,fields,holds=recover(cases,old,owners,positions,live,users,baseline,grid,evidence,
                                gates(tracker,data,observations))
    branch,mutants=verify_orders(result/"orders",new,orders)
    changed=verify_fields(result/"fields",prior,frames,fields,old,new,baseline,
                          pins=(PREVIOUS,FIELD_BASE,FIELD_INDEX),sizes=(7498,8309))
    report=json.loads((result/"report.json").read_bytes())
    for i,r in orders.items():
        name=r["m_data"]["TargetUnit"]["m_snapshotUnitLink"]
        holds["27/"+("soldier" if name in {v for _,v in SOLDIERS.values()} else "hero")+"/included"]+=1
    for name,_,_ in fields.values():
        holds["105/"+("soldier" if name in SOLDIERS else "hero")+"/included"]+=1
    check(report["counts"]["status"]==holds,"Different exclusions")
    check(branch==report["branch"] and report["field_receipt"]==digest((result/"fields/report.json").read_bytes())
          and report["orders"]==ORDER_CONTROLS and report["mobile"]==MOBILE and report["floor_evidence"]==FLOOR_EVIDENCE[1]
          and report["allocation_verified"] is False,"Report mismatch")
    old_held=json.loads((prior/"report.json").read_bytes())["withheld"]
    old_held["lane_different_height"]-=491
    old_held["type_owner_or_height"]-=320
    check(json.loads((result/"fields/report.json").read_bytes())["withheld"]==old_held,"Changed field accounting")
    return dict(orders=branch,new_targets=len(fields),classification=holds,order_mutations_rejected=mutants,
                field_mutations_rejected=changed,recovered_prior_targets=7498,updates_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","wells","curve","intervals","observations","parent","prior","result"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
