"""Translate historical soldier and captured mercenary targets after checking birth and ownership evidence."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from command_snapshot_owners import OWNER_FIELDS
from defender_order_controls_98858 import inventory
from defender_targets_98858 import MOBILE, ORDER_CONTROLS, exact_repeat, mode, reused, save, witnessed
from hero_snapshot_orders_98858 import living, mapped, selected_orders, unchanged_position
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, timeline
from merc_laner_births_98858 import measure, source_rules, tag
from mobile_target_controls_98858 import LANERS, grounded
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from paired_point_starts_98858 import history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from soldier_schedule_98858 import CAT, REGULAR, model, table
from unit_issues_98785 import identity, pack
from unit_target_fields_98858 import TargetField, compact
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS


BASE=(290967,"903c14665ba2e0e5c7295aa1b0739eefa2ee28575e79aebb215ef45f1c1dc053")
LEDGER=(451757,"09834d39a7dc44728d1aa0ed87a1105fe38b06902d78731e446f34a7f6aaeeba")
PREVIOUS=(2192,"1a275d6f92b8a961f26c3bbfb38f89d4c8f1bf2c092f8cd9bd8c537fe73a9454")
FIELD_BASE=(112800,"3eb21b71824027f06b322ecb52776eb7645e613d5263619c1a28a9fcf8df25c2")
FIELD_INDEX=(1281941,"055e592c9c39d082deb7a895e4adde7c80d7a5aff45b9f6bb7d82598808ba4a5")
CAPTURE="1c07e4330a7025d99e47e6ff1e288eab75e36dc8c74b3af54b58fb113f3fc1a3"
SCHEDULE="11d8e75104b2984c42b5db1036dbd32492543fb839d0fe207202095d7a604096"
TYPES=set(LANERS)|REGULAR|{CAT}


def birth_evidence(a,events,horizon):
    settings=source_rules(a.legacy,a.stock,a.wells,a.mechanics)
    anchors=inventory(a.observations/"laner-births-98858.json",CAPTURE)
    captures=measure(events,*settings)
    proof=anchors["cases"][SOURCE]
    check(all(proof[k]==v for k,v in captures.items()) and captures["predicted"]==
          dict(matched=38,missing=0,extra=0) and captures["exact_helpers"],"Capture discrepancy")
    files=json.loads(a.paths.read_bytes())
    layout=model(a.legacy,a.stock,a.wells,files)[41810]
    sample,regular,first,moved=table(events,horizon,41810,*layout)
    wave=inventory(a.observations/"soldier-schedule-98858.json",SCHEDULE)["cases"][SOURCE]
    check(all(wave[k]==v for k,v in sample.items()) and len(first)==42 and len(moved)==8,"Formation discrepancy")
    captured={tag(e) for e in events if e["_eventid"]==1 and e["m_unitTypeName"].decode() in LANERS}
    check(len(captured)==38 and not captured.intersection(first|regular|moved),"Captured generation overlap")
    return regular|captured,first,moved


def references(directory):
    proof=inventory(directory/"mobile-target-controls-98858.json",MOBILE)
    current=inventory(directory/"defender-order-controls-98858.json",ORDER_CONTROLS)
    labels={}
    for name in sorted(TYPES):
        totals=sum((Counter(m["grounded"].get(name,{})) for m in proof["controls"].values()),Counter())
        case=proof["summary"][name]
        check(case["recordings"]==5 and case["grounded"]==totals.total()
              and min(totals["update"],totals["implicit/524552"],totals["ability/26/256"])>0,
              "Incomplete current type evidence")
        labels[name]=case["link"]
    check(len(set(labels.values()))==len(TYPES),"Current type alias")
    return labels,current["counts"]


def decision(source,who,t,states,geo,groups,labels,enemy):
    slot,name,pair=who
    owner,peers,old,reverse,_,_,_,heroes,cut,plane=geo
    qualified,early,moved=groups
    if not 0<t<cut:
        return "outside_match",None
    if slot in early:
        return "first_wave",None
    if slot in moved:
        return "displaced_spawn",None
    check(slot in qualified and slot not in heroes,"Missing placement")
    if pair==(23-enemy,23-enemy):
        return "allied",None
    begin=at(states[slot],t)
    check(begin and begin[0]<t and begin[1:]==(name,enemy,True)
          and pair==(enemy,enemy) and owner.lookup(source["m_tag"],t,18)==(pair,"alive"),
          "Target is not an earlier live enemy")
    link=source["m_snapshotUnitLink"]
    check(old[name]=={link} and reverse[link]=={name} and name in labels,"Type collision")
    expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*slot,18),m_snapshotUnitLink=link,
                  **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=source["m_snapshotPoint"])
    check(source==expected,"Snapshot shape")
    if not unchanged_position(peers[slot,t],source):
        return "same_tick",None
    status=grounded(plane,source)
    if status not in ("exact","fractional"):
        return status,None
    return status,dict(source,m_tag=pack(*slot,22),m_snapshotUnitLink=labels[name])


def project_order(row,u,hero,target,prior,counts):
    link,raw=mode(row)
    choices=prior.get((u,(link,raw)),set())
    if not choices:
        check((hero,link,raw)==("HeroKaelthas",31,256),"New missing issuer mode")
        return None
    (modern,expected),=choices
    flags,={delete_zero_bit(raw,b) for b in range(9,15)}
    check(flags==expected,"Different flag translation")
    ability=None
    if link is None:
        check(modern is None and flags==524552,"Unexpected implicit shape")
    else:
        key=f"{hero[4:]}/{modern}/{flags}"
        check(counts["matches"].get(key,0)>0 and flags in (256,1048832),"Unsupported current request")
        ability=dict(row["m_abil"],m_abilLink=modern)
    return dict(row,m_vector=None,m_abil=ability,m_cmdFlags=flags,m_data={"TargetUnit":target})


def collect(old,histories,frames,parent,states,users,geo,conflicts,teams,groups,labels,counts,codec):
    modes=witnessed(histories,parent)
    attempts={}
    updates={}
    statuses=Counter()
    height=Counter()
    sequences=Counter()
    repeated=set()
    direct=Counter()
    names=Counter()
    for u,items in histories.items():
        anchors={i:(actor,anchor) for i,_,actor,anchor in selected_orders(items)}
        duplicates=reused(items)
        for i,row in items:
            k,t=row["_eventid"],row["_gameloop"]
            if k not in (27,105):
                continue
            src=row["m_data"].get("TargetUnit") if k==27 else row["m_target"]
            if not src:
                continue
            who=identity(t,src["m_tag"],states,geo[0],18)
            if not who or who[1] not in TYPES:
                continue
            slot,name,_=who
            check(i not in parent,"Existing complete input")
            status,snap=decision(src,who,t,states,geo,groups,labels,12-teams[u])
            if not snap:
                statuses[f"{k}/{status}"]+=1
                continue
            key=row["m_sequence"]
            prev,frame=frames[i]
            check(encode_physical(old,row,prev)==frame,"Source frame")
            if k==27:
                actor,anchor=anchors[i]
                if (actor is None or anchor not in parent or not mapped(actor,parent[anchor],u)
                        or not living(actor,users[u],t,states,geo[7],conflicts)):
                    statuses["27/actor"]+=1
                    continue
                check(type(key) is int and key>0,"Order key")
                if key in duplicates:
                    group=duplicates[key]
                    if not exact_repeat(group):
                        statuses["27/reuse"]+=1
                        continue
                    repeated.add(tuple(j for j,_ in group))
                hero=geo[7][actor][0]
                order=project_order(row,u,hero,snap,modes,counts)
                if order is None:
                    statuses["27/issuer_mode"]+=1
                    continue
                attempts[i]=order
                link,flags=mode(order)
                if link is not None:
                    label=f"{hero[4:]}/{link}/{flags}/{name}"
                    direct["typed" if counts["labelled"].get(label,0)>0 else "separate"]+=1
                else:
                    direct["implicit"]+=1
            else:
                data,bits,_=codec.encode(snap)
                check((len(data),bits)==(20,154),"Unexpected field length")
                other=any(v!=u for v in geo[1][slot,t])
                entry=dict(ordinal=i,loop=t,user=u,source_frame_sha256=digest(frame),unit=name,
                           bits=bits,parent_has_complete_input=False,peer_confirmed=other)
                check(i not in updates,"Duplicate update")
                updates[i]=(entry,data)
                sequences["absent" if key is None else "present"]+=1
            names[f"{k}/{name}"]+=1
            statuses[f"{k}/included"]+=1
            height[f"{k}/{status}"]+=1
    check(len(attempts)==202 and len(updates)==1858 and len(repeated)==3
          and all(set(pair)<=attempts.keys() for pair in repeated),"Coverage mismatch")
    stats=dict(status=statuses,admitted=names,heights=height,order_evidence=direct,
               exact_repeated_key_pairs=len(repeated),update_sequences=sequences)
    return sorted(attempts.items()),updates,stats

def read_fields(folder,*,pins=(PREVIOUS,FIELD_BASE,FIELD_INDEX),count=5640):
    previous,base,ledger=pins
    receipt=json.loads(pinned(folder/"report.json",*previous))
    raw=pinned(folder/"unit-targets.private.bin",*base)
    index=pinned(folder/"unit-targets.private.jsonl",*ledger)
    check((receipt["wire_sha256"],receipt["index_sha256"])==(digest(raw),digest(index)),"Previous field report")
    entries={}
    for line in index.splitlines():
        item=json.loads(line)
        start=item["offset"]
        order=item["ordinal"]
        check(start==len(entries)*20 and item["bits"]==154 and order not in entries,"Bad field range")
        entries[order]=(item,raw[start:start+20])
    check(len(entries)==receipt["target_fields"]==count and len(raw)==20*len(entries),"Field coverage")
    return receipt,entries


def append_fields(prior,entries,extra,parent,codec,stats):
    check(stats["status"].total()==2911 and stats["status"]["105/outside_match"]==1,
          "Wrong original target population")
    held=Counter(prior["withheld"])
    for key,count in stats["status"].items():
        kind,reason=key.split("/")
        if kind=="105" and reason!="outside_match":
            held["no_live_primary"]-=count
            if reason!="included":
                held["lane_"+reason]+=count
    return merge_fields(prior,entries,extra,parent,codec,stats,held,7498,BASE,PREVIOUS)


def merge_fields(prior,entries,extra,parent,codec,stats,held,expected,base,previous):
    check(entries.keys().isdisjoint(extra),"Overlapping target fields")
    added=Counter(e["unit"] for e,_ in extra.values())
    peers=Counter(e["unit"] for e,_ in extra.values() if e["peer_confirmed"])
    wire=bytearray()
    index=bytearray()
    complete={i:r["m_target"] for i,r in parent.items() if r["_eventid"]==105}
    check(complete.keys()<=entries.keys() and len(complete)==27,"Prior complete inputs")
    all_entries={**entries,**extra}
    for i,(entry,data) in sorted(all_entries.items()):
        check(entry["ordinal"]==i and len(data)==20 and entry["bits"]==154,"Field framing")
        check(entry["parent_has_complete_input"]==(i in complete),"Complete input status")
        if i in complete:
            check(codec.encode(complete[i])[:2]==(data,154),"Complete target changed")
        index.extend(compact(dict(entry,offset=len(wire)))+b"\n")
        wire.extend(data)
    admitted=Counter(prior["admitted"])+added
    check(admitted.total()==len(all_entries)==expected and admitted.total()+held.total()==10851
          and min(held.values())>=0,"Detached accounting")
    report=dict(build=98858,root=ROOT,source=SOURCE,source_updates=10851,target_fields=len(all_entries),
                parent_complete=len(complete),outside_parent=len(all_entries)-len(complete),complete_inputs_added=0,
                admitted=admitted,withheld=held,controls=MOBILE,baseline_wire=base[1],prior_receipt=previous[1],
                prior_position_conflicts=prior["prior_position_conflicts"],added=added,peer_confirmed=peers,
                added_sequences=stats["update_sequences"],wire_bytes=len(wire),wire_sha256=digest(wire),
                index_sha256=digest(index),positions_simulated=False,allocation_verified=False)
    return wire,index,report


def project(a):
    check(not a.output.exists(),"Fresh output required")
    pinned(a.source,635140,SOURCE)
    labels,counts=references(a.observations)
    codec=TargetField()
    parent=read_parent(a.parent,BASE,LEDGER,codec.p)
    previous,entries=read_fields(a.prior)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256 and binding["map_sha256"]==WELLS,"Wrong game or map")
    with closing(MPQArchive(a.source)) as arc:
        events=list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        head=old.decode_replay_header(arc.header["user_data_header"]["content"])
        slots=old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    teams={s["m_userId"]:s["m_teamId"] for s in slots if s["m_userId"] in users}
    check(len(teams)==10 and Counter(teams.values())=={0:5,1:5},"Team mapping")
    groups=birth_evidence(a,events,head["m_elapsedGameLoops"])
    histories,frames=history(old,raw)
    orders,updates,stats=collect(old,histories,frames,parent,timeline(events),users,geo,conflicts,teams,
                                groups,labels,counts,codec)
    wire,index,fields=append_fields(previous,entries,updates,parent,codec,stats)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"stage"
        stage.mkdir()
        branch=emit(orders,stage/"orders")
        folder=stage/"fields"
        folder.mkdir()
        (folder/"unit-targets.private.bin").write_bytes(wire)
        (folder/"unit-targets.private.jsonl").write_bytes(index)
        save(folder/"report.json",fields)
        report=dict(build=98858,root=ROOT,source=SOURCE,map=WELLS,captures=CAPTURE,schedule=SCHEDULE,
                    mobile=MOBILE,orders=ORDER_CONTROLS,parent=BASE[1],prior_fields=PREVIOUS[1],
                    branch=branch,counts=stats,field_receipt=digest((folder/"report.json").read_bytes()),
                    allocation_verified=False,positions_simulated=False,detached_updates_promoted=0)
        save(stage/"report.json",report)
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","legacy","stock","gate","wells","mechanics","curve","catalogs","observations",
                 "intervals","paths","parent","prior","output"):
        cli.add_argument(name,type=Path)
    result=project(cli.parse_args())
    print(result["branch"],result["field_receipt"])
