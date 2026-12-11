"""Compare original dialog hover reports with the tracked lifetimes of primary heroes."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from dialog_fields_98858 import partial
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE, MAP
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames

COHORT_SHA256="3352e64c6125de8003acf0d7d98943b7bc4f717184ce8694878bb1937bc840d6"
SOURCE_ROWS="10fbfae70c90304d4938a18fe49d5f35344e8cdeb40bd6fbc2e134dc4c512c3d"


def must(ok, why):
    if not ok:
        raise ValueError(why)


def inspect(case):
    digest,replay=case
    p=load_protocol(41810)
    must(sha256(replay.read_bytes()).hexdigest()==digest,"Unexpected replay")
    with closing(MPQArchive(replay)) as archive:
        head=p.decode_replay_header(archive.header["user_data_header"]["content"])
        details=p.decode_replay_details(read_member(archive,"replay.details"))
        slots=p.decode_replay_initdata(read_member(archive,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        wire=read_member(archive,"replay.tracker.events")
        game_wire=read_member(archive,"replay.game.events")
    v=head["m_version"]
    must((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(41810,41810,41810),"Wrong build")
    map_handle=details["m_cacheHandles"][-1]
    must(len(map_handle)==40 and map_handle[:4]==b"s2ma","Unexpected map handle")
    hovers,source_rows=[],[]
    target=target_protocol() if digest==SOURCE else None
    for ordinal,(event,previous,frame) in enumerate(iter_frames(p,game_wire)):
        if event["_eventid"]!=55:
            continue
        must(encode_physical(p,event,previous)==frame,"Different original dialog frame")
        t,user,control,kind=event["_gameloop"],event["_userid"]["m_userId"],event["m_controlId"],event["m_eventType"]
        data=event["m_eventData"]
        if kind in (6,7):
            must(list(data)==["None"],"Unhandled physical hover data")
            hovers.append((ordinal,t,user,control,kind))
        if target is not None:
            must(kind in (6,7) or (kind==0 and set(data)=={"MouseButton"}),"Different original TEN dialog shape")
            mask,fixed=partial(event,previous,target,data.get("MouseButton"))
            source_rows.append([ordinal,t,previous,user,kind,control,mask.hex(),fixed.hex()])
    if target is not None:
        rows=(json.dumps(source_rows,separators=(",",":"))+"\n").encode()
        must(sha256(rows).hexdigest()==SOURCE_ROWS,"Original TEN dialog rows differ")
    end=head["m_elapsedGameLoops"]+1
    teams={i+1:s["m_teamId"] for i,s in enumerate(slots) if s.get("m_hero")}
    heroes={i+1:s["m_hero"].decode() for i,s in enumerate(slots) if s.get("m_hero")}
    keys,init,open_deaths,ends={},{},{},{}
    deaths=[]
    for e in p.decode_replay_tracker_events(wire):
        t,k=e["_gameloop"],e["_eventid"]
        key=e.get("m_unitTagIndex"),e.get("m_unitTagRecycle")
        pl=e.get("m_controlPlayerId")
        if k==1 and t<150 and pl in teams and e["m_unitTypeName"].startswith(b"Hero"):
            must(pl not in keys.values() and key not in keys,"Ambiguous primary hero")
            keys[key]=pl
        if k==10 and e["m_eventName"]==b"PlayerInit":
            ints={v["m_key"]:v["m_value"] for v in e["m_intData"]}
            init[ints[b"PlayerID"]]=ints[b"Team"]-1
        if k==2 and key in keys:
            player=keys[key]
            must(player not in open_deaths,"Death without an intervening revive")
            open_deaths[player]=t
            deaths.append((t,player))
        if k==12 and key in keys:
            player=keys[key]
            must(player in open_deaths,"Revive without a tracked death")
            ends[open_deaths.pop(player),player]=t
    must(init==teams and len(keys)==len(teams)==10,"Team or primary hero coverage differs")
    intervals=[(d,ends.get((d,pl),end),pl,teams[pl]) for d,pl in deaths]
    base=min(e[3] for e in hovers)
    parsed=[]
    for ord_,t,user,control,event in hovers:
        offset=control-base
        group,index=divmod(offset,125)
        must(group in (0,1) and index in (0,5,10,15,20),"Unhandled dialog control")
        parsed.append((ord_,t,user,group,index//5,event))
    opened={}
    episodes=[]
    for ordinal,t,user,g,j,k in parsed:
        key=(user,g,j)
        if k==6:
            must(key not in opened,"Repeated hover entry")
            opened[key]=(ordinal,t)
        else:
            must(key in opened,"Hover exit missing entry")
            start,t0=opened.pop(key)
            episodes.append((start,ordinal,t0,t,g,j))
    must(not opened and len(episodes)*2==len(parsed),"Unpaired hover reports")
    return digest,dict(map=map_handle[8:].hex(),end=end,base=base,intervals=intervals,heroes=heroes,hovers=parsed,episodes=episodes)


def assign(c,tail):
    """Keep the original slot, releasing it at revive loop plus the tested tail."""
    seats=[[],[]]
    for d,r,p,g in c["intervals"]:
        busy={j for _,s,_,j in seats[g] if s>d}
        free=[j for j in range(5) if j not in busy]
        must(free,"Simulated panel exceeded five portraits")
        seats[g].append((d,min(c["end"],r+tail),p,free[0]))
    return seats


def check_case(c,tail):
    slots=assign(c,tail)
    hits=Counter()
    predictions={}
    occupied=Counter()
    for g,history in enumerate(slots):
        for d,r,_,j in history:
            occupied[g,j]+=r-d
    for ord_,t,user,g,j,k in c["hovers"]:
        players=[p for d,r,p,index in slots[g] if d<=t<r and j==index]
        must(len(players)<=1,"Two occupants at one seat")
        predictions[ord_]=players[0] if players else None
        if k==6:
            hits["entries"]+=1
            hits["entries_hit"]+=bool(players)
            hits["uniform_time_expected_hits"]+=occupied[g,j]/c["end"]
        hits["reports"]+=1
        hits["reports_hit"]+=bool(players)
        alive=[p for d,r,p,tm in c["intervals"] if tm==g and d<=t<r]
        hits["direct_team_has_dead"]+=bool(alive)
        hits["direct_team_single_dead"]+=len(alive)==1
        hits["compacted_zero_tail"]+=j<len(alive)
    return hits,predictions


def verify(files,private_output=None,workers=3):
    keys=sorted(h for h,_ in files)
    cohort=("\n".join(keys)+"\n").encode("ascii")
    must(len(keys)==len(set(keys))==24 and sha256(cohort).hexdigest()==COHORT_SHA256,"Wrong 41810 replay cohort")
    ordered=sorted(files,key=lambda case:(case[0]!=SOURCE,case[0]))
    must(1<=workers<=8,"Expected one to eight parser workers")
    if workers==1:
        cases=dict(map(inspect,ordered))
    else:
        with ProcessPoolExecutor(workers) as pool:
            cases=dict(pool.map(inspect,ordered))
    by_map=defaultdict(set)
    for c in cases.values():
        by_map[c["map"]].add(c["base"])
        must({(0,0),(1,0)}<={(g,j) for _,_,_,g,j,_ in c["hovers"]},"No observed first seat for one team")
    must(len(by_map)==9 and all(len(b)==1 for b in by_map.values()),"Control origins disagree on the same map")
    cohorts={"other_maps":[h for h,c in cases.items() if c["map"]!=MAP],
             "independent_dragon":[h for h,c in cases.items() if c["map"]==MAP and h!=SOURCE],
             "TEN":[SOURCE]}
    must([len(v) for v in cohorts.values()]==[20,3,1],"Wrong partitions")
    scores={}
    for tail in range(33):
        scores[tail]={label:sum((check_case(cases[h],tail)[0] for h in hs),Counter()) for label,hs in cohorts.items()}
    best=max(s["other_maps"]["entries_hit"] for s in scores.values())
    tied=[i for i,s in scores.items() if s["other_maps"]["entries_hit"]==best]
    tail=min(tied)
    c=cases[SOURCE]
    _,pred=check_case(c,tail)
    by_hero=Counter(pred.values())
    same=len([1 for a,z,*_ in c["episodes"] if pred[a] is not None and pred[a]==pred[z]])
    direct=[]
    assignments=[]
    sole_examples=defaultdict(dict)
    sole_counts=defaultdict(Counter)
    for ord_,t,_,g,j,k in c["hovers"]:
        occupants=[p for d,r,p,tm in c["intervals"] if tm==g and d<=t<r]
        control=c["base"]+125*g+5*j
        assignments.append([ord_,t,k,control,g,j,len(occupants),pred[ord_]])
        if len(occupants)==1:
            direct.append(occupants[0]==pred[ord_])
            sole_counts[control][occupants[0]]+=1
            if k==6:
                sole_examples[control].setdefault(occupants[0],dict(ordinal=ord_,loop=t))
    best_fixed=sum(max(counts.values()) for counts in sole_counts.values())
    must(len(direct)==110 and best_fixed==62,"Fixed-portrait comparison differs")
    ledger=(json.dumps(assignments,separators=(",",":"))+"\n").encode()
    if private_output is not None:
        with private_output.open("xb") as out:
            out.write(ledger)
    tail_predictions={n:check_case(c,n)[1] for n in range(33) if scores[n]["TEN"]["reports_hit"]==len(pred)}
    invariant=sum(len({v[i] for v in tail_predictions.values()})==1 for i in pred)
    bad=[]
    for h in cohorts["independent_dragon"]:
        cc=cases[h]
        _,model=check_case(cc,tail)
        for ord_,t,_,g,j,k in cc["hovers"]:
            if k!=6 or model[ord_] is not None:
                continue
            prev=max((r for _,r,_,tm in cc["intervals"] if tm==g and r<=t),default=None)
            nxt=min((d for d,_,_,tm in cc["intervals"] if tm==g and d>t),default=None)
            bad.append(dict(replay=h,ordinal=ord_,loop=t,team=g,seat=j,previous_revive=prev,next_death=nxt,
                            currently_dead_on_either_team=sum(d<=t<r for d,r,_,_ in cc["intervals"])))
    output=dict(build=41810,source=SOURCE,source_rows_sha256=SOURCE_ROWS,tested_tails=[0,32],calibration_tied=tied,
                selected_tail=tail,cohorts={label:dict(matches=len(hs),maps=len({cases[h]["map"] for h in hs}),
                    zero_tail=scores[0][label],selected_tail=scores[tail][label]) for label,hs in cohorts.items()},
                independent_dragon_failed_entries=bad,
                ten=dict(reports=len(pred),unchanged_identities_over_every_all_hit_tested_tail=invariant,
                         fitting_tails=sorted(tail_predictions),episodes_with_same_predicted_hero=same,
                         direct_team_single_dead=len(direct),direct_single_agrees_with_slot=sum(direct),
                         conditional_ledger_sha256=sha256(ledger).hexdigest(),
                         conditional_ledger_columns=["source_ordinal","loop","hover_kind","source_control","team_hypothesis",
                                                     "zero_based_seat","physically_dead_on_team","conditional_player_slot"],
                         same_control_single_dead_examples=dict(sole_examples),
                         conditional_report_counts=[dict(slot=i,hero=c["heroes"][i],reports=by_hero[i]) for i in sorted(c["heroes"])],
                         first_hover=dict(loop=c["hovers"][0][1],ordinal=c["hovers"][0][0],candidate_slot=pred[c["hovers"][0][0]],
                                          last_primary_revive=max(r for _,r,p,_ in c["intervals"] if p==pred[c["hovers"][0][0]] and r<=c["hovers"][0][1]))),
                target_control_identity_verified=False,source_hover_heroes_carried_on_wire=False)
    return output


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--case",nargs=2,action="append",required=True)
    cli.add_argument("--private-output",type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args=cli.parse_args()
    print(json.dumps(verify([(h,Path(p)) for h,p in args.case],args.private_output,args.workers),indent=2))
