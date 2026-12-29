"""Measure a lower bound at Dragon Shire SMAP vertices using independent replay observations."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
from struct import unpack_from

from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import timeline
from merc_laner_births_98858 import MAP, STOCK, WELLS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from paired_unit_links_98858 import eligible
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical
from soldier_schedule_98858 import CAT, REGULAR
from terrain_snapshot_height import Q, SyncTerrain
from unit_issues_98785 import identity


SCHEDULE=(13554,"11d8e75104b2984c42b5db1036dbd32492543fb839d0fe207202095d7a604096")
HISTORICAL_GRID="1e40648f6489f131dfac23717ae530fa32ca6858975e401c9f480df28b166c5f"
CURRENT_GRID="15d75450a5740834f1b43910c7b968af7766fcb1c54e60e987b6dbdba5b381db"
ORDINARY=set(REGULAR)|{CAT}
PRIMARIES={"Hero"+s for s in ("Greymane","Tyrande","Kaelthas","Barbarian","Anubarak","FaerieDragon")}


def grid(path,size,sha,expected):
    pinned(path,size,sha)
    with closing(MPQArchive(path)) as arc:
        data=read_member(arc,"t3SyncHeightMap")
    check(digest(data)==expected,"Unexpected terrain")
    return SyncTerrain(data)


def vertices(plane,x,y):
    check(type(x) is int and type(y) is int,"Expected fixed point coordinates")
    a,b=x//Q,y//Q
    if not (0<=a<plane.width-1 and 0<=b<plane.height-1):
        return None
    samples=[]
    for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
        low,high=unpack_from("<HH",plane.raw,64+4*((b+dy)*plane.width+a+dx))
        if high!=1 or low>=32768:
            return None
        samples.append(low*16)
    return tuple(samples)


def blend(corners,x,y,bound=0,reverse=False,late=False):
    a,b,c,d=(max(bound,z) for z in corners)
    u,v=x%Q,y%Q
    if reverse:
        b,c,u,v=c,b,v,u
    lo=a*(Q-u)+b*u
    hi=c*(Q-u)+d*u
    if late:
        return (lo*(Q-v)+hi*v)//(Q*Q)
    return ((lo//Q)*(Q-v)+(hi//Q)*v)//Q


@dataclass(frozen=True)
class Sample:
    name:str
    event:int
    x:int
    y:int
    z:int
    corners:tuple


def observations(path,key,case,plane):
    check(digest(path.read_bytes())==key,"Unexpected replay")
    build=case["build"]
    old=build==41810
    codec=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header=codec.decode_replay_header(arc.header["user_data_header"]["content"])
        details=codec.decode_replay_details(read_member(arc,"replay.details"))
        check(header["m_version"]["m_build"]==header["m_version"]["m_baseBuild"]==header["m_dataBuildNum"]==build
              and details["m_cacheHandles"][-1][8:].hex()==(MAP if old else STOCK),"Map or build mismatch")
        if build==98858:
            check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Current data mismatch")
        tracker=read_member(arc,"replay.tracker.events")
        game=read_member(arc,"replay.game.events")
    check(digest(tracker)==case["tracker"],"Tracker mismatch")
    events=list(codec.decode_replay_tracker_events(tracker))
    state=timeline(events)
    owners=OwnerHistory(events)
    counts=Counter()
    rows=[]
    pos=prior=0
    for r in codec.decode_replay_game_events(game):
        t=r["_gameloop"]
        k=r["_eventid"]
        check(r["_bits"]%8==0,"Physical boundary")
        offset,before=pos,prior
        pos+=r["_bits"]//8
        prior=t
        if k not in (27,105):
            continue
        target=r["m_target"] if k==105 else r["m_data"].get("TargetUnit")
        if not target:
            continue
        counts["targets"]+=1
        who=identity(t,target["m_tag"],state,owners,18 if old else 22)
        if not who or not eligible(target) or who[2]!=tuple(target[f] for f in OWNER_FIELDS):
            continue
        name=who[1]
        x,y,z=(target["m_snapshotPoint"][c] for c in "xyz")
        corners=vertices(plane,x,y)
        if not corners:
            continue
        counts["supported"]+=1
        if name in ORDINARY and who[2] not in ((11,11),(12,12)):
            continue
        check(encode_physical(codec,r,before)==game[offset:pos],"Changed input")
        rows.append(Sample(name,k,x,y,z,corners))
    check(pos==len(game),"Truncated input")
    return rows,dict(build=build,game=digest(game),tracker=case["tracker"],**counts)


def learn(rows):
    # A bilinear value cannot exceed every corner. Use only labelled regular
    # minions in an independent replay and count distinct coordinates as well.
    flat=[s for s in rows if s.name in REGULAR and s.z>max(s.corners)]
    heights={s.z for s in flat}
    check(len(heights)==1 and len({(s.x,s.y) for s in flat})>=2,"Ambiguous terrain bound")
    bound,=heights
    return bound,len(flat),len({(s.x,s.y) for s in flat})


def score(rows,threshold):
    tests=Counter()
    roles=defaultdict(Counter)
    exceptions=Counter()
    coordinates=set()
    for s in rows:
        corners,x,y=s.corners,s.x,s.y
        raw=blend(corners,x,y)
        low=blend(corners,x,y,threshold)
        if low==raw:
            continue
        role=("regular" if s.name in REGULAR else "catapult" if s.name==CAT
              else "primary" if s.name in PRIMARIES else "other")
        z=s.z-(Q if s.name=="HeroFaerieDragon" else 0)
        roles[role]["measured"]+=1
        if low==z:
            roles[role]["matched"]+=1
        else:
            exceptions[f"{s.name}/{z-low:+d}"]+=1
        if role=="other":
            continue
        coordinates.add((x,y))
        tests["cases"]+=1
        for key,value in (("base",raw),("after",max(raw,threshold)),("before",low),
                          ("minus_one",blend(corners,x,y,threshold-1)),
                          ("plus_one",blend(corners,x,y,threshold+1)),
                          ("late",blend(corners,x,y,threshold,late=True)),
                          ("reverse",blend(corners,x,y,threshold,reverse=True))):
            tests[key]+=int(z==value)
    return dict(by_role=roles,scores=tests,distinct_xy=len(coordinates),residuals=exceptions)


def run(paths,schedule,legacy,stock,wells):
    manifest=json.loads(pinned(schedule,*SCHEDULE))["cases"]
    files=json.loads(paths.read_bytes())
    original=grid(legacy,2129774,MAP,HISTORICAL_GRID)
    modern=grid(stock,2228175,STOCK,CURRENT_GRID)
    adapted=grid(wells,2240899,WELLS,HISTORICAL_GRID)
    check(original.raw==adapted.raw,"Different projected terrain")
    training=sorted(k for k,c in manifest.items() if c["build"]==41810 and k!=SOURCE)
    check(len(training)==3 and len(manifest)==25,"Unexpected training or evaluation set")
    reports={}
    game_ids=set()
    fits={}
    bound=None
    totals=defaultdict(Counter)
    for k in training+sorted(set(manifest)-set(training)-{SOURCE})+[SOURCE]:
        case=manifest[k]
        label="TEN" if k==SOURCE else str(case["build"])
        plane=original if case["build"]==41810 else modern
        rows,meta=observations(Path(files[k]),k,case,plane)
        check(meta["game"] not in game_ids,"Repeated game")
        game_ids.add(meta["game"])
        if k in training:
            value,n,xy=learn(rows)
            fits[k]=dict(value=value,samples=n,distinct_xy=xy)
            if bound is None:
                bound=value
            check(bound==value,"Independent historical controls disagree")
        stats=score(rows,bound)
        totals[label].update(stats["scores"])
        reports[k]=dict(**meta,**stats)
        print(k[:8],label,stats["scores"].get("cases",0),flush=True)
    return dict(schedule=SCHEDULE[1],original=HISTORICAL_GRID,stock=CURRENT_GRID,
                source=SOURCE,control_estimates=fits,threshold=bound,cases=reports,
                scores_by_build=totals,inputs_promoted=0,simulation_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","schedule","legacy","stock","wells","output"):
        cli.add_argument(name,type=Path)
    a=vars(cli.parse_args())
    out=a.pop("output")
    receipt=run(**a)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["threshold"],dict(receipt["scores_by_build"]))
