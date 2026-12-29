"""Restore historical requests and detached targets where terrain clipping is observable."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from command_snapshot_owners import OWNER_FIELDS
from defender_targets_98858 import exact_repeat, mode, reused, save, witnessed
from hero_fields_98858 import FRAMED, candidate, evidence
from hero_snapshot_orders_98858 import BRIGHTWING, living, mapped, references, selected_orders, unchanged_position, wing_link
from input_revive_windows_98858 import windows
from lane_targets_98858 import (MOBILE, ORDER_CONTROLS, birth_evidence, decision, merge_fields,
                              project_order, read_fields, references as mobile_references)
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from paired_point_starts_98858 import history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from terrain_floor_98858 import (CURRENT_GRID, HISTORICAL_GRID, PRIMARIES, REGULAR, SCHEDULE, blend, vertices)
from unit_issues_98785 import identity, pack
from unit_target_fields_98858 import TargetField
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS


BASE=(297357,"cc43479feed90550089b2ed47a3e505435b6cdf741d4a3b899f23ff97017419c")
LEDGER=(455081,"6ac66e84dfa1c0171b9816a19028542e6d6da9e8f8e6cff635ed06127d3c3579")
PREVIOUS=(2686,"8f89580463f7dc779581d90f9e1b3ebeb2042caca585ada3094d459f6a9ac6b7")
FIELD_BASE=(149960,"50c19984a079e275c7a6e78842f402ced20f1dbeb090249067d0b7a9962d2251")
FIELD_INDEX=(1719995,"6e8120f8eecbb8cce16c2c70932bebe85427898de9cdaebaffddbad95d1bd87e")
FLOOR_EVIDENCE=(15656,"08d6538ee790affd62a7b8867274fd3d4fbfbfa91f4271e031bb3a9bf2d8aef9")


def threshold(report):
    check(report["schedule"]==SCHEDULE[1] and report["source"]==SOURCE
          and report["original"]==HISTORICAL_GRID and report["stock"]==CURRENT_GRID,"Wrong terrain evidence")
    fits=report["control_estimates"]
    check(len(fits)==3 and SOURCE not in fits and len(report["cases"])==25,"Missing independent controls")
    value=report["threshold"]
    for key,item in fits.items():
        check(report["cases"][key]["build"]==41810 and item["value"]==value
              and item["distinct_xy"]>1,"Unconfirmed vertex floor")
    past=report["scores_by_build"]["41810"]
    now=report["scores_by_build"]["98858"]
    check(value==31744 and past["before"]==past["cases"]>2000 and now["before"]==now["cases"]>0,
          "Unverified-bound discrepancy")
    for option in ("after","base","reverse","late","plus_one","minus_one"):
        check(past[option]<past["before"],"Indistinguishable historical model")
    return value


def difference(plane,snapshot,name,bound):
    x,y,z=(snapshot["m_snapshotPoint"][c] for c in "xyz")
    points=vertices(plane,x,y)
    if not points or min(points)>=bound:
        return None
    clipped=blend(points,x,y,bound)
    if clipped==blend(points,x,y):
        return None
    return clipped+4096*(name==BRIGHTWING)==z


def hero_modes(items,parent,anchors,states,geo):
    result=set()
    for i,r in items:
        if i not in parent or r["_eventid"]!=27 or not r["m_abil"] or "TargetUnit" not in r["m_data"]:
            continue
        actor,_=anchors[i]
        if actor not in geo[7] or r.get("m_otherUnit") is not None or r.get("m_unitGroup") is not None:
            continue
        if r["m_abil"]["m_abilCmdIndex"] or r["m_abil"]["m_abilCmdData"] is not None:
            continue
        obj=identity(r["_gameloop"],r["m_data"]["TargetUnit"]["m_tag"],states,geo[0],18)
        if obj and obj[0] in geo[7]:
            friend=(obj[2][0]<=5)==(geo[7][actor][1][0]<=5)
            result.add((actor,obj[1],friend,obj[0]==actor,mode(r),mode(parent[i])))
    return result


def hero_attempt(row,user,target,prior):
    key,raw=mode(row)
    choices=prior.get((user,(key,raw)))
    if not choices:
        return None
    (current,expected),=choices
    flags,={delete_zero_bit(raw,b) for b in range(9,15)}
    check(flags==expected,"Unexplained command flag")
    if key is None:
        check(current is None and flags==524552,"Unexpected implicit shape")
        spell=None
    else:
        check(type(current) is int and flags in (256,1048832),"Hero spell link or mode")
        spell=dict(row["m_abil"],m_abilLink=current)
    return dict(row,m_vector=None,m_data={"TargetUnit":target},m_cmdFlags=flags,m_abil=spell)


def restore(row,obj,states,geo,groups,teams,links,good,bad,conflicts,labels):
    key,name,pair=obj
    t,u=row["_gameloop"],row["_userid"]["m_userId"]
    src=row["m_target"] if row["_eventid"]==105 else row["m_data"]["TargetUnit"]
    if name in REGULAR:
        reason,old=decision(src,obj,t,states,geo,groups,labels,12-teams[u])
        if reason!="different_height":
            check(old is None,"An ordinary height was already valid")
            return reason,None
    else:
        if not living(key,pair[0],t,states,geo[7],conflicts):
            return "target_life",None
        if not unchanged_position(geo[1][key,t],src):
            return "same_tick",None
        owner,_,legacy,reverse,selected,_,_,heroes,cut,_=geo
        link=src["m_snapshotUnitLink"]
        check(0<t<cut and heroes[key][:2]==(name,pair) and owner.lookup(src["m_tag"],t,18)[0]==pair
              and legacy[name]==selected[name]=={link} and reverse[link]=={name} and good[name] and not bad[name],
              "Hero role, selection or lifetime mismatch")
        expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*key,18),m_snapshotUnitLink=link,
                      **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=src["m_snapshotPoint"])
        check(src==expected,"Hero target shape")
        if row["_eventid"]==105:
            check(candidate(row,geo,states,conflicts,links,good,bad)==("type_owner_or_height",None),
                  "Different prior hero exclusion")
    return "matched",dict(src,m_tag=pack(*key,22),m_snapshotUnitLink=labels[name])


def collect(old,histories,frames,parent,states,users,geo,conflicts,teams,groups,links,good,bad,
            labels,proof,bound,codec):
    prior=witnessed(histories,parent)
    attempts={}
    updates={}
    status=Counter()
    admitted=Counter()
    seq=Counter()
    modes=Counter()
    repeats=set()
    for u,items in histories.items():
        anchors={i:(actor,anchor) for i,_,actor,anchor in selected_orders(items)}
        examples=hero_modes(items,parent,anchors,states,geo)
        duplicates=reused(items)
        for i,row in items:
            k,t=row["_eventid"],row["_gameloop"]
            if k not in (27,105):
                continue
            src=row["m_data"].get("TargetUnit") if k==27 else row["m_target"]
            if not src:
                continue
            obj=identity(t,src["m_tag"],states,geo[0],18)
            if not obj or obj[1] not in PRIMARIES|set(REGULAR):
                continue
            tag,name,_=obj
            qualifies=difference(geo[-1],src,name,bound)
            if qualifies is None:
                continue
            family="soldier" if name in REGULAR else "hero"
            prefix=f"{k}/{family}/"
            check(i not in parent,"Existing input")
            if not qualifies:
                status[prefix+"height"]+=1
                continue
            reason,snap=restore(row,obj,states,geo,groups,teams,links,good,bad,conflicts,labels)
            if snap is None:
                status[prefix+reason]+=1
                continue
            prev,frame=frames[i]
            check(encode_physical(old,row,prev)==frame,"Source frame")
            key=row["m_sequence"]
            if k==27:
                actor,anchor=anchors[i]
                if (actor is None or anchor not in parent or not mapped(actor,parent[anchor],u)
                        or not living(actor,users[u],t,states,geo[7],conflicts)):
                    status[prefix+"actor"]+=1
                    continue
                check(type(key) is int and key>0,"Order key")
                if key in duplicates:
                    group=duplicates[key]
                    if not exact_repeat(group):
                        status[prefix+"reuse"]+=1
                        continue
                    repeats.add(tuple(j for j,_ in group))
                hero=geo[7][actor][0]
                if name in REGULAR:
                    order=project_order(row,u,hero,snap,prior,proof)
                    if order and order["m_abil"]:
                        link,flags=mode(order)
                        check(proof["labelled"].get(f"{hero[4:]}/{link}/{flags}/{name}",0)>0,
                              "No direct modern example")
                else:
                    order=hero_attempt(row,u,snap,prior)
                    if order and order["m_abil"]:
                        friend=(obj[2][0]<=5)==(users[u]<=5)
                        check((actor,name,friend,tag==actor,mode(row),mode(order)) in examples,
                              "No prior actor, target and team-role evidence")
                if order is None:
                    status[prefix+"issuer_mode"]+=1
                    continue
                if order["m_abil"]:
                    link,flags=mode(order)
                    modes[f"{hero[4:]}/{link}/{flags}"]+=1
                else:
                    modes["implicit"]+=1
                attempts[i]=order
            else:
                wire,bits,_=codec.encode(snap)
                check((len(wire),bits)==(20,154),"Unexpected field length")
                other=any(v!=u for v in geo[1][tag,t])
                entry=dict(ordinal=i,loop=t,user=u,source_frame_sha256=digest(frame),unit=name,
                           bits=bits,parent_has_complete_input=False,peer_confirmed=other)
                check(i not in updates,"Duplicate update")
                updates[i]=(entry,wire)
                seq["absent" if key is None else "present"]+=1
            admitted[f"{k}/{name}"]+=1
            status[prefix+"included"]+=1
    check(len(attempts)==125 and len(updates)==811 and len(repeats)==1 and
          all(set(g)<=attempts.keys() for g in repeats),"Unexpected terrain coverage")
    return sorted(attempts.items()),updates,dict(status=status,admitted=admitted,modes=modes,
             exact_repeated_key_pairs=len(repeats),update_sequences=seq)


def totals(previous,stats):
    held=Counter(previous["withheld"])
    for kind,key in (("hero","type_owner_or_height"),("soldier","lane_different_height")):
        held[key]-=stats["status"][f"105/{kind}/included"]
        check(held[key]>=0,"Too many targets removed from earlier exclusions")
    return held


def project(a):
    check(not a.output.exists(),"Fresh output required")
    pinned(a.source,635140,SOURCE)
    bound=threshold(json.loads(pinned(a.observations/"terrain-floor-98858.json",*FLOOR_EVIDENCE)))
    labels,proof=mobile_references(a.observations)
    codec=TargetField()
    parent=read_parent(a.parent,BASE,LEDGER,codec.p)
    previous,entries=read_fields(a.prior,pins=(PREVIOUS,FIELD_BASE,FIELD_INDEX),count=7498)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    check(binding["map_sha256"]==WELLS and digest(geo[-1].raw)==HISTORICAL_GRID,"Different historical grid")
    links,good,bad=references(a.observations,binding)
    links.update(wing_link(a.observations,a.observations/"brightwing-altitude-98858.json",parent))
    control=evidence(json.loads(pinned(a.framed,*FRAMED)),links)
    check(PRIMARIES==set(control),"Missing current primary witness")
    labels.update(links)
    check(len(labels)==len(set(labels.values())),"Mixed unit type alias")
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Input digest")
    with closing(MPQArchive(a.source)) as arc:
        events=list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        head=old.decode_replay_header(arc.header["user_data_header"]["content"])
        slots=old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    teams={s["m_userId"]:s["m_teamId"] for s in slots if s["m_userId"] in users}
    check(len(teams)==10 and all(teams[u]==(users[u]-1)//5 for u in users),"Team mapping")
    groups=birth_evidence(a,events,head["m_elapsedGameLoops"])
    histories,frames=history(old,raw)
    orders,updates,stats=collect(old,histories,frames,parent,timeline(events),users,geo,conflicts,teams,
                                groups,links,good,bad,labels,proof,bound,codec)
    wire,index,fields=merge_fields(previous,entries,updates,parent,codec,stats,totals(previous,stats),
                                    8309,BASE,PREVIOUS)
    fields.update(floor_evidence=FLOOR_EVIDENCE[1],hero_controls=FRAMED[1])
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"stage"
        stage.mkdir()
        branch=emit(orders,stage/"orders")
        folder=stage/"fields"
        folder.mkdir()
        (folder/"unit-targets.private.bin").write_bytes(wire)
        (folder/"unit-targets.private.jsonl").write_bytes(index)
        save(folder/"report.json",fields)
        report=dict(build=98858,root=ROOT,source=SOURCE,map=WELLS,floor_evidence=FLOOR_EVIDENCE[1],
                    mobile=MOBILE,orders=ORDER_CONTROLS,hero_controls=FRAMED[1],parent=BASE[1],
                    prior_fields=PREVIOUS[1],branch=branch,counts=stats,field_receipt=digest((folder/"report.json").read_bytes()),
                    allocation_verified=False,positions_simulated=False,detached_updates_promoted=0)
        save(stage/"report.json",report)
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","legacy","stock","gate","wells","mechanics","curve","catalogs","observations",
                 "intervals","paths","framed","parent","prior","output"):
        cli.add_argument(name,type=Path)
    result=project(cli.parse_args())
    print(result["branch"],result["field_receipt"])
