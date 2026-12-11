"""Compare physical point-order attempts and active selection with dead primary heroes."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest
from match_end_score_98858 import GROUPS
from match_objectives_98858 import inspect_recording, number
from match_selections import at, groups, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import encode_physical, iter_frames


IDS = (29819,35594,44908,49942,56840)
FLAGS = {524552,557320}
POINT_FIELDS = {"x","y","z"}
AFFECTED = "78b827c271ae3505bdc325315bca1dbf420e669593894bdda42c1fc5ee0a882c"
PROJECTION_WIRE = "1908c617b89ab50aebccabeb35f8f5253831796581749d01c2dff97e8ad1d4ad"
PROJECTION_LEDGER = "e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"


def shape(r):
    return (r["_eventid"]==27 and r["m_cmdFlags"] in FLAGS and r["m_abil"] is None
            and r["m_vector"] is None and r["m_otherUnit"] is None and r["m_unitGroup"] is None
            and list(r["m_data"])==["TargetPoint"] and set(r["m_data"]["TargetPoint"])==POINT_FIELDS
            and isinstance(r["m_sequence"],int))


def source(projection, affected):
    proto=target_protocol()
    receipt=json.loads((projection/"receipt.json").read_bytes())
    ledger=(projection/"ordinals.private.json").read_bytes()
    data=(projection/"game-inputs.private.bin").read_bytes()
    check(receipt["source_sha256"]==SOURCE and receipt["projected"]==22368 and
          digest(ledger)==receipt["ledger_sha256"]==PROJECTION_LEDGER and
          digest(data)==receipt["wire_sha256"]==PROJECTION_WIRE,"Different TEN projection")
    affected_wire=affected.read_bytes()
    check(digest(affected_wire)==AFFECTED,"Different death-window join")
    hits={q["ordinal"]:q for line in affected_wire.splitlines() if (q:=json.loads(line))["represented"]}
    seen={}
    for (n,t,k),r in zip(json.loads(ledger),proto.decode_replay_game_events(data),strict=True):
        if n in IDS:
            check(shape(r) and (r["_gameloop"],r["_eventid"])==(t,k),"Different target row")
            hit,=hits[n]["hits"]
            check(hits[n]["loop"]==t and hit["selected_primary"] and not hit["ability"] and
                  hit["lower"]<t<hit["upper"] and hit["window"]=="recorded_alive_before_current_timer",
                  "Unexpected point order exposure")
            seen[n]=dict(flags=r["m_cmdFlags"],loop=t,player=hit["player"],
                         age=t-hit["from_death"],before_nominal=hit["upper"]-t)
    check(list(seen)==list(IDS),"Missing TEN command")
    return seen


def scan(job):
    h,path=job
    proto,_,raw=inspect_recording(path,98858,h)
    tr=list(proto.decode_replay_tracker_events(raw))
    with closing(MPQArchive(path)) as arc:
        slots=proto.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        wire=read_member(arc,"replay.game.events")
    heroes={i+1:s["m_hero"].decode() for i,s in enumerate(slots) if s.get("m_hero") and not s["m_observe"]}
    users={s["m_userId"]:i+1 for i,s in enumerate(slots) if i+1 in heroes and s["m_control"]==2}
    check(all(users.get(r["m_userId"])==r["m_playerId"] for r in tr if r["_eventid"]==9 and r["m_userId"] in users),"Player setup disagrees")
    histories=timeline(tr)
    tags={}
    for pair,seq in histories.items():
        tick,unit,owner,alive=seq[0]
        if tick<150 and alive and owner in heroes and unit=="Hero"+heroes[owner]:
            check(owner not in tags,"Ambiguous hero birth")
            tags[owner]=pair
    notices={(r["_gameloop"]-1,number(r,"m_intData",b"PlayerID")) for r in tr if r.get("m_eventName")==b"PlayerDeath"}
    digest_loop=min(r["_gameloop"] for r in tr if r.get("m_eventName")==b"EndOfGameTimeSpentDead")
    core_deaths=[v[0] for seq in histories.values() if seq[0][1]=="KingsCore" for v in seq if not v[3]]
    horizon=min([digest_loop,*core_deaths])
    deaths=defaultdict(list)
    for p,pair in tags.items():
        seq=histories[pair]
        for start,end in zip(seq,seq[1:]):
            if (not start[3] and end[3] and start[1:3]==end[1:3]==("Hero"+heroes[p],p)
                    and (start[0],p) in notices and start[0]+1<end[0]):
                deaths[p].append((start[0],end[0],"observed_revive"))
        start=seq[-1]
        if (not start[3] and start[1:3]==("Hero"+heroes[p],p) and
                (start[0],p) in notices and start[0]+1<horizon):
            deaths[p].append((start[0],horizon,"open_at_core_or_digest"))
    select=defaultdict(set)
    last_add={}
    counts=Counter()
    by_hero=Counter()
    age=Counter()
    shape_exposure=Counter()
    hero_exposure=Counter()
    examples={}
    for n,(r,prev,frame) in enumerate(iter_frames(proto,wire)):
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        p=users.get(u)
        if p not in tags:
            continue
        tag=(tags[p][0]<<22)|tags[p][1]
        if k==29:
            select[u]=None
            last_add.pop(u,None)
        if k==28 and r["m_controlGroupId"]==10:
            delta=r["m_delta"]
            mask=delta["m_removeMask"]
            add=[v for _,v in groups(delta)]
            current=select[u]
            if current is None and mask!={"ZeroIndices":[]}:
                continue
            try:
                remaining=remove_items(sorted(current or ()),mask)
            except ValueError:
                select[u]=None
                last_add.pop(u,None)
                continue
            select[u]=set(remaining)|set(add)
            if tag in add and select[u]=={tag}:
                check(encode_physical(proto,r,prev)==frame,"Different selection frame")
                last_add[u]=(n,t)
            if select[u]!={tag}:
                last_add.pop(u,None)
        if not shape(r):
            continue
        flag=r["m_cmdFlags"]
        shape_exposure[flag]+=1
        hero_exposure[heroes[p],flag]+=1
        for start,end,bound in deaths[p]:
            if not start<t<end:
                continue
            state=at(histories[tags[p]],t)
            check(state==(start,"Hero"+heroes[p],p,False),"Changed tag during dead window")
            level="unresolved" if select[u] is None else "other_selection"
            prior=last_add.get(u)
            if select[u]=={tag}:
                level="carried_singleton"
                if prior and start<prior[1]<=t:
                    level="explicit_singleton_after_death"
            check(encode_physical(proto,r,prev)==frame,"Different native command frame")
            counts[flag,level]+=1
            by_hero[heroes[p],flag,level]+=1
            age[flag,t-start,bound]+=1
            key=heroes[p],flag,level
            if level in ("carried_singleton","explicit_singleton_after_death") and (key not in examples or
                    t-start>examples[key]["loop"]-examples[key]["start"]):
                examples[key]=dict(hero=heroes[p],player=p,user=u,flags=flag,kind=level,tag=list(tags[p]),
                                   start=start,end=end,end_kind=bound,ordinal=n,loop=t,selection=prior,frame_sha256=digest(frame))
            break
    return dict(replay=h,
                intervals=dict(Counter(k for items in deaths.values() for _,_,k in items)),
                intervals_by_hero=[[hero,k,n] for (hero,k),n in sorted(Counter((heroes[p],k)
                        for p,items in deaths.items() for _,_,k in items).items())],
                shape_exposure=shape_exposure,hero_shape_exposure=[[*key,v] for key,v in sorted(hero_exposure.items())],
                ages=[[*key,v] for key,v in sorted(age.items())],
                counts=[[*key,v] for key,v in sorted(counts.items())],
                by_hero=[[*key,v] for key,v in sorted(by_hero.items())],examples=list(examples.values()))


def summary(seen, cases):
    heroes={"Nova","Greymane","Kaelthas","Barbarian"}
    exposure,age,states,intervals=Counter(),Counter(),Counter(),Counter()
    hero_exposure,hero_intervals,hero_hits=Counter(),Counter(),Counter()
    witnesses=[]
    receipts=[]
    for c in cases:
        exposure.update({int(k):v for k,v in c["shape_exposure"].items()})
        intervals.update(c["intervals"])
        for flag,delta,bound,n in c["ages"]:
            age[flag,delta,bound]+=n
        for flag,state,n in c["counts"]:
            states[flag,state]+=n
        for field,total in (("hero_shape_exposure",hero_exposure),("intervals_by_hero",hero_intervals),("by_hero",hero_hits)):
            for hero,*key,n in c[field]:
                if hero in heroes:
                    total[(hero,*key)]+=n
        for e in c["examples"]:
            if e["hero"] in heroes:
                witnesses.append({"replay":c["replay"],**e})
        receipts.append(dict(replay=c["replay"],intervals=c["intervals"],attempts=sum(e[-1] for e in c["counts"])))
    def rows(values):
        return [[*key,value] for key,value in sorted(values.items())]
    return dict(native_cohort_sha256=GROUPS,affected_rows_sha256=AFFECTED,projected_ten=seen,
                native_intervals=intervals,matching_shapes_all_loops=exposure,dead_attempts=rows(states),
                dead_attempts_by_age_and_bound=rows(age),requested_hero_shapes_all_loops=rows(hero_exposure),
                requested_hero_intervals=rows(hero_intervals),requested_hero_dead_attempts=rows(hero_hits),
                requested_hero_witnesses=witnesses,recordings=receipts,target_execution_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("cohort","paths","projection","affected","output"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    seen=source(args.projection,args.affected)
    check(digest(args.cohort.read_bytes())==GROUPS,"Unexpected cohort")
    expected=set().union(*json.loads(args.cohort.read_bytes())["rule_groups"][1:])
    paths={h:Path(v) for h,v in json.loads(args.paths.read_bytes()).items() if h!=SOURCE}
    check(len(paths)==24 and paths.keys()==expected,"Different recordings")
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases=list(pool.map(scan,sorted(paths.items())))
    with args.output.open("xb") as out:
        out.write((json.dumps(summary(seen,cases),indent=2,sort_keys=True)+"\n").encode())
