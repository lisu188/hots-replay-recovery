"""Audit the regular Dragon Shire timetable, group order, formation and separate catapult rule."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from dragon_catapult_waves import predict_catapults, town_regions
from dragon_lane_roles import GROUPS, PROFILES, REGULAR, TEMPLATES, layouts, physical, tag, template_reference
from literal_inputs_98785 import SOURCE, check, digest, pinned
from merc_laner_births_98858 import COHORT, MAP, STOCK, WELLS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol

CAT="CatapultMinion"


def inputs(events,horizon,profile):
    gate,=[r["_gameloop"] for r in events if r.get("m_eventName")==b"GatesOpen"]
    cores={tag(r) for r in events if r.get("m_unitTypeName")==b"KingsCore" and r["_gameloop"]==0}
    deaths=[r["_gameloop"] for r in events if r["_eventid"]==2 and tag(r) in cores]
    check(len(cores)==2 and len(deaths)<=1,"Ambiguous horizon")
    end=deaths[0] if deaths else horizon
    check(gate<end<=horizon,"Invalid match bounds")
    _,delay,stride=PROFILES[profile]
    for name,tick in ((b"GatesAreOpen",gate),(b"MinionsAreSpawning",gate+delay-1)):
        upgrades=Counter((r["_gameloop"],r["m_playerId"],r["m_count"]) for r in events
                         if r.get("m_upgradeTypeName")==name)
        check(upgrades==Counter((tick,player,1) for player in range(1,11)),"Start signal mismatch")
    return gate,end,range(gate+delay,end+1,stride)


def schedule(starts,end):
    for base in starts:
        for lane in range(3):
            for phase,(name,count) in enumerate(GROUPS):
                t=base+3*lane+phase
                if t<=end:
                    for side in (12,11):
                        for _ in range(count):
                            yield t,name,side,side


def table(events,horizon,profile,template,regions,lanes):
    # The only producer inputs are gates, preplaced structures, their deaths and map geometry.
    layout=[]
    for r in events:
        if (r.get("m_eventName")==b"GatesOpen" or r.get("m_upgradeTypeName") in
                (b"GatesAreOpen",b"MinionsAreSpawning") or r["_eventid"]==2
                or r.get("m_unitTypeName") in (b"KingsCore",b"TownTownHallL2",b"TownTownHallL3")):
            layout.append(r)
    gate,end,starts=inputs(layout,horizon,profile)
    plan=[(t+delta,*sig) for t in starts for delta,_,_,sig in template if t+delta<=end]
    check([x[:4] for x in plan]==list(schedule(starts,end)),"Template order conflicts with group rules")
    cats=predict_catapults(layout,gate,end,profile,regions,lanes,profile)
    actual=[]
    cat=[]
    for e in events:
        if e["_eventid"]!=1:
            continue
        name=e["m_unitTypeName"].decode()
        if name in REGULAR:
            actual.append(e)
        if name==CAT:
            cat.append(e)
    check(len(actual)==len(plan),"Missing or additional regular birth")
    selected=set()
    early=set()
    exceptions=set()
    misses=Counter()
    for r,expected in zip(actual,plan,strict=True):
        observed=(r["_gameloop"],*physical(r))
        check(observed[:4]==expected[:4],"Different regular birth order")
        if observed!=expected:
            misses[observed[1]]+=1
            exceptions.add(tag(r))
        elif r["_gameloop"]<starts[0]+9:
            early.add(tag(r))
        else:
            selected.add(tag(r))
    wanted=Counter(cats)
    observed=Counter((r["_gameloop"],*physical(r)[1:]) for r in cat)
    check(Counter(a[:3] for a in cats)==Counter(a[:3] for a in observed.elements()),
          "Different catapult schedule")
    for e in cat:
        key=(e["_gameloop"],*physical(e)[1:])
        if wanted[key]==observed[key]==1:
            selected.add(tag(e))
        else:
            exceptions.add(tag(e))
    check(len(selected|early|exceptions)==len(actual)+len(cat),"Repeated soldier generation")
    stats=dict(gates=gate,cutoff=end,first=starts[0],waves=len(starts),regular=len(actual),
               exact_xy=len(plan)-misses.total(),moved=misses,catapults=len(cat),
               catapult_xy=(wanted&observed).total(),first_wave_exact=len(early))
    return stats,selected,early,exceptions


def model(legacy,stock,wells,files):
    pinned(legacy,2129774,MAP)
    pinned(stock,2228175,STOCK)
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc,closing(MPQArchive(legacy)) as orig:
        script=read_member(arc,"MapScript.galaxy").decode("ascii").replace("\r\n","\n")
        check(read_member(arc,"Objects")==read_member(orig,"Objects"),"Different waypoints")
    hook=script.split("bool gt_HistoricalWaveStart_Func (")[-1].split("\n}")[0]
    check("Wait(4.9375, c_timeGame);" in hook and "libCore_gv_bALMinionWaveInterval = 30.0625;" in hook
          and 'TriggerCreate("gt_HistoricalWaveStart_Func")' in script,"Changed historical wave hook")
    result={}
    for profile,path in ((41810,legacy),(98348,stock)):
        lanes,_=layouts(path,profile)
        template,metrics=template_reference(Path(files[TEMPLATES[profile]]),profile,lanes)
        check(len(template)==42 and metrics["lead_at_floored_map_projection"]==18,"Unverified group origins")
        result[profile]=template,town_regions(path),lanes
    return result


def generate(paths,cohort,legacy,stock,wells):
    files=json.loads(paths.read_bytes())
    population=json.loads(pinned(cohort,28957,COHORT))["cases"]
    models=model(legacy,stock,wells,files)
    cases={}
    totals=defaultdict(Counter)
    for row in population:
        sha,build=row["sha256"],row["build"]
        path=Path(files[sha])
        check(digest(path.read_bytes())==sha and sha not in cases,"Wrong source")
        profile=41810 if build==41810 else 98348
        p=load_protocol(41810) if profile==41810 else target_protocol()
        with closing(MPQArchive(path)) as arc:
            head=p.decode_replay_header(arc.header["user_data_header"]["content"])
            details=p.decode_replay_details(read_member(arc,"replay.details"))
            check(head["m_version"]["m_build"]==head["m_version"]["m_baseBuild"]==head["m_dataBuildNum"]==build
                  and details["m_cacheHandles"][-1][8:].hex()==PROFILES[profile][0],"Unexpected build or map")
            if build==98858:
                check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Current root")
            raw=read_member(arc,"replay.tracker.events")
        events=list(p.decode_replay_tracker_events(raw))
        stats,*_=table(events,head["m_elapsedGameLoops"],profile,*models[profile])
        cases[sha]=dict(build=build,tracker=digest(raw),template=sha==TEMPLATES[profile],**stats)
        totals[build].update({k:stats[k] for k in ("waves","regular","exact_xy","catapults","catapult_xy")})
    check(len({r["tracker"] for r in cases.values()})==25 and SOURCE in cases,"Duplicate capture")
    return dict(cases=cases,cohort=COHORT,totals=totals,templates=TEMPLATES,legacy=MAP,wells=WELLS,
                stock=STOCK,slot_allocation_verified=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","cohort","legacy","stock","wells","output"):
        cli.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=generate(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["totals"])
