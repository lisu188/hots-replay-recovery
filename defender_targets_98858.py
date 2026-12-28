"""Translate recorded attempts against the historical camp defenders and detach matching update targets."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from build_historical_camp_map import HANDLER, REGISTER, SCHEDULE, SCHEDULER
from command_snapshot_owners import OWNER_FIELDS
from defender_order_controls_98858 import MOBILE, inventory
from hero_snapshot_orders_98858 import living, mapped, selected_orders, unchanged_position
from input_revive_windows_98858 import windows
from legacy_camp_wave_model import MAP, map_slots, map_wave, score_case
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, timeline
from mobile_target_controls_98858 import DEFENDERS, grounded
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from paired_point_starts_98858 import history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from unit_issues_98785 import identity, pack
from unit_target_fields_98858 import TargetField, compact
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS


BASE=(284664,"b663bd92c7e7e6a0ee1ef5e3ab75852413c5d92bc2de87e44f257c9d39554ddf")
LEDGER=(448470,"7cc9fd0f7cb298ce69a91bd15b4fa4ca649bfd8c046f7a885267c6cf1503d7c7")
PREVIOUS=(2539,"62ccc5d6e5f9b9c7d7171515bc7db691f7ffb253825e9fbe532b9a052f6cdd96")
FIELD_BASE=(95720,"dc7889dda055c239ef95738f9f5ff3cc870cc226ad244d142ab2625aa4aba849")
FIELD_INDEX=(1073198,"fa02c1902baf57dbf4ba1474067afdc93b61058fd03df80b79e8c25ec48a570a")
CLOCK="58a01981ec63ea82c642e02cbcd6e28f24c602b24c56547ae6164aba18f34d43"
ORDER_CONTROLS="8ca81cc097c1c2aa42dbd99d59efeeb32ef63fad7a8eaa8e2d2e33c944d26efc"
SPELLS={"HeroBarbarian":(261,261),"HeroKaelthas":(572,387),"HeroGreymane":(551,354)}


def camp_evidence(source,legacy,wells,observations):
    pinned(legacy,2129774,MAP)
    pinned(wells,2240899,WELLS)
    check(map_wave(legacy)==map_wave(wells),"Different authored defender slots")
    with closing(MPQArchive(legacy)) as a, closing(MPQArchive(wells)) as b:
        plane=read_member(a,"t3SyncHeightMap")
        check(plane==read_member(b,"t3SyncHeightMap"),"Different elevation grid")
        script=read_member(b,"MapScript.galaxy").decode("ascii").replace("\r\n","\n")
    check(all(script.count(s)==1 for s in (HANDLER,SCHEDULER,SCHEDULE+"();",REGISTER+"();")),
          "Missing historical camp code")
    clock=score_case(source,SOURCE,*map_slots(legacy))
    recorded=inventory(observations/"legacy-camp-wave-lifetimes.json",CLOCK)["cases"][0]
    check(clock==recorded and clock["all_births"]==dict(matches=46,misses=0,false_positives=0)
          and clock["no_defender_death_input_same_birth_forecast"]
          and clock["all_neutral_birth_records_removed_same_forecast"] and not clock["state_diagnostics"],
          "Unverified birth or return")
    return dict(terrain=digest(plane),clock=CLOCK,verified_births=46,recorded_deaths=clock["mapped_neutral_unit_deaths"])


def check_controls(observations):
    mobile=inventory(observations/"mobile-target-controls-98858.json",MOBILE)
    orders=inventory(observations/"defender-order-controls-98858.json",ORDER_CONTROLS)
    check(orders["mobile"]==MOBILE and orders["games"]==80,"Unexpected controls")
    labels={}
    for name in DEFENDERS:
        c=mobile["summary"][name]
        modes=sum((Counter(m["grounded"].get(name,{})) for m in mobile["controls"].values()),Counter())
        check(c["recordings"]==5 and c["updates"]==modes["update"]>0
              and modes["implicit/524552"]>0 and modes.total()==c["grounded"],"No current type witness")
        check(c["link"] not in labels.values(),"Type collision")
        labels[name]=c["link"]
    return labels,orders["counts"]["matches"]


def read_fields(folder):
    receipt=json.loads(pinned(folder/"report.json",*PREVIOUS))
    raw=pinned(folder/"unit-targets.private.bin",*FIELD_BASE)
    index=pinned(folder/"unit-targets.private.jsonl",*FIELD_INDEX)
    check((receipt["wire_sha256"],receipt["index_sha256"])==(digest(raw),digest(index)),"Previous field report")
    entries={}
    for line in index.splitlines():
        item=json.loads(line)
        start=item["offset"]
        order=item["ordinal"]
        check(start==len(entries)*20 and item["bits"]==154 and order not in entries,"Bad field range")
        entries[order]=(item,raw[start:start+20])
    check(len(entries)==receipt["target_fields"]==4786 and len(raw)==20*len(entries),"Field coverage")
    return receipt,entries


def snapshot(src,t,who,states,geo,current):
    tag,name,pair=who
    owners,peers,labels,rev,_,_,_,heroes,cut,plane=geo
    check(0<t<cut and tag not in heroes and pair==(15,15),"Non-neutral target")
    status=at(states[tag],t)
    check(status[0]<t and status[1:]==(name,15,True)
          and owners.lookup(src["m_tag"],t,18)==(pair,"alive"),"Ambiguous lifetime")
    link=src["m_snapshotUnitLink"]
    check(labels[name]=={link} and rev[link]=={name} and name in current,"Ambiguous type")
    expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=link,
                  **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=src["m_snapshotPoint"])
    check(src==expected and unchanged_position(peers[tag,t],src),"Disagreeing snapshot")
    kind=grounded(plane,src)
    if kind not in ("exact","fractional"):
        return None,kind
    return dict(src,m_tag=pack(*tag,22),m_snapshotUnitLink=current[name]),kind


def mode(row):
    ability=row["m_abil"]
    check(set(row["m_data"])=={"TargetUnit"} and all(row.get(k) is None for k in
          ("m_unitGroup","m_vector","m_otherUnit")),"Other command payload")
    if ability is None:
        return None,row["m_cmdFlags"]
    check(ability==dict(m_abilLink=ability["m_abilLink"],m_abilCmdIndex=0,m_abilCmdData=None),
          "Unexpected ability index or data")
    return ability["m_abilLink"],row["m_cmdFlags"]


def witnessed(histories,parent):
    modes=defaultdict(set)
    for u,items in histories.items():
        for i,row in items:
            if i not in parent or row["_eventid"]!=27 or "TargetUnit" not in row["m_data"]:
                continue
            if row.get("m_otherUnit") is not None or row.get("m_unitGroup") is not None:
                continue
            if row["m_abil"] and (row["m_abil"]["m_abilCmdIndex"] or row["m_abil"]["m_abilCmdData"] is not None):
                continue
            modes[u,mode(row)].add(mode(parent[i]))
    return modes


def reused(rows):
    by_key=defaultdict(list)
    for i,r in rows:
        if r["_eventid"] in (27,103,104,105):
            by_key[r["m_sequence"]].append((i,r))
    return {k:g for k,g in by_key.items() if sum(r["_eventid"]==27 for _,r in g)>1}


def exact_repeat(group):
    if len(group)!=2:
        return False
    (i,a),(j,b)=group
    return (i<j and a["_eventid"]==27 and a.get("m_abil") is None
            and 0<b["_gameloop"]-a["_gameloop"]<=3
            and dict(a,_gameloop=b["_gameloop"])==b)


def translate(row,h,u,snap,modes,examples):
    link,raw=mode(row)
    flags,={delete_zero_bit(raw,b) for b in range(9,15)}
    ability=None
    if link is None:
        check(flags==524552,"Unexpected implicit mode")
        destination=None
    elif (h,link)==("HeroKaelthas",31):
        return None
    else:
        old,destination=SPELLS[h]
        check(link==old and flags in (256,1048832) and
              examples.get(f"{h[4:]}/{destination}/{flags}",0)>0,"Unattested spell")
        ability=dict(row["m_abil"],m_abilLink=destination)
    check(modes.get((u,(link,raw)))=={(destination,flags)},"No unambiguous earlier issuer mapping")
    return dict(row,m_abil=ability,m_cmdFlags=flags,m_vector=None,m_data={"TargetUnit":snap})

def collect(histories,frames,parent,states,users,geo,conflicts,old,codec,entries,labels,examples):
    modes=witnessed(histories,parent)
    attempts={}
    previous=set(entries)
    check(set(i for i,r in parent.items() if r["_eventid"]==105)<=previous,"Uncovered original target")
    seen=set()
    totals=Counter()
    heights=Counter()
    holds=Counter()
    spells=Counter()
    updates=Counter()
    sequences=Counter()
    peers=Counter()
    targets=Counter()
    repeats=set()
    for u,items in histories.items():
        anchors={i:(actor,anchor) for i,_,actor,anchor in selected_orders(items)}
        duplicates=reused(items)
        for i,row in items:
            k=row["_eventid"]
            if k not in (27,105):
                continue
            t=row["_gameloop"]
            src=row["m_data"].get("TargetUnit") if k==27 else row["m_target"]
            if not src:
                continue
            who=identity(t,src["m_tag"],states,geo[0],18)
            if not who or who[1] not in DEFENDERS:
                continue
            tag,name,_=who
            check(i not in seen and i not in parent and i not in previous,"Overlapping input")
            seen.add(i)
            totals[str(k)]+=1
            prev,frame=frames[i]
            check(encode_physical(old,row,prev)==frame,"Source frame mismatch")
            snap,status=snapshot(src,t,who,states,geo,labels)
            heights[f"{k}/{status}"]+=1
            if snap is None:
                holds[f"{k}/{status}"]+=1
                continue
            key=row["m_sequence"]
            if k==27:
                actor,anchor=anchors[i]
                check(anchor in parent and actor is not None and mapped(actor,parent[anchor],u)
                      and living(actor,users[u],t,states,geo[7],conflicts),"Unresolved actor")
                check(type(key) is int and key>0,"Invalid order key")
                if key in duplicates:
                    group=duplicates[key]
                    check(exact_repeat(group),"Ambiguous repeated issue key")
                    repeats.add(tuple(j for j,_ in group))
                hero=geo[7][actor][0]
                mapped_order=translate(row,hero,u,snap,modes,examples)
                if mapped_order is None:
                    holds["27/no_current_attack_mode"]+=1
                    continue
                attempts[i]=mapped_order
                ability,flags=mode(mapped_order)
                spells[f"{hero}/{ability or 'implicit'}/{flags}"]+=1
                targets[name]+=1
            else:
                wire,bits,_=codec.encode(snap)
                check((len(wire),bits)==(20,154),"Unexpected field length")
                other=any(v!=u for v in geo[1][tag,t])
                entry=dict(ordinal=i,loop=t,user=u,source_frame_sha256=digest(frame),unit=name,
                           bits=bits,parent_has_complete_input=False,peer_confirmed=other)
                check(i not in entries,"Duplicate update")
                entries[i]=(entry,wire)
                sequences["absent" if key is None else "present"]+=1
                updates[name]+=1
                if other:
                    peers[name]+=1
    check(totals=={"27":208,"105":855} and holds=={"27/different_height":1,
          "105/different_height":1,"27/no_current_attack_mode":6},"Unaccounted defender inputs")
    check(len(attempts)==201 and len(entries)-len(previous)==854 and len(repeats)==3
          and all(set(pair)<=attempts.keys() for pair in repeats),"Unexpected accepted subset")
    stats=dict(physical=totals,ground=heights,withheld=holds,order_targets=targets,order_modes=spells,
               exact_repeated_key_pairs=len(repeats),added_fields=updates,field_sequences=sequences,
               other_observers=peers)
    return sorted(attempts.items()),stats


def merge(entries,prior,parent,codec,stats):
    wire=bytearray()
    index=bytearray()
    counts=Counter()
    complete={i:r["m_target"] for i,r in parent.items() if r["_eventid"]==105}
    for i,(entry,data) in sorted(entries.items()):
        check(entry["ordinal"]==i and len(data)==20 and entry["bits"]==154,"Field mismatch")
        if i in complete:
            check(codec.encode(complete[i])[:2]==(data,154),"Changed complete target")
        check(entry["parent_has_complete_input"]==(i in complete),"Parent target coverage")
        counts[entry["unit"]]+=1
        index.extend(compact(dict(entry,offset=len(wire)))+b"\n")
        wire.extend(data)
    held=Counter(prior["withheld"])
    held["no_live_primary"]-=stats["added_fields"].total()+stats["withheld"]["105/different_height"]
    held["defender_height"]=stats["withheld"]["105/different_height"]
    check(counts==Counter(prior["admitted"])+stats["added_fields"] and len(complete)==27
          and counts.total()+held.total()==10851 and len(entries)==5640,"Detached accounting")
    report=dict(build=98858,root=ROOT,source=SOURCE,source_updates=10851,target_fields=len(entries),
                parent_complete=len(complete),outside_parent=len(entries)-len(complete),complete_inputs_added=0,
                admitted=counts,withheld=held,controls=MOBILE,baseline_wire=BASE[1],prior_receipt=PREVIOUS[1],
                prior_position_conflicts=prior["prior_position_conflicts"],added=stats["added_fields"],
                peer_confirmed=stats["other_observers"],added_sequences=stats["field_sequences"],
                wire_bytes=len(wire),wire_sha256=digest(wire),index_sha256=digest(index),
                positions_simulated=False,allocation_verified=False)
    return wire,index,report


def save(path,data):
    with path.open("xb") as f:
        f.write((json.dumps(data,indent=2,sort_keys=True)+"\n").encode())


def project(a):
    check(not a.output.exists(),"Existing output")
    pinned(a.source,635140,SOURCE)
    camp=camp_evidence(a.source,a.legacy,a.wells,a.observations)
    labels,examples=check_controls(a.observations)
    codec=TargetField()
    parent=read_parent(a.parent,BASE,LEDGER,codec.p)
    previous,entries=read_fields(a.prior)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256 and binding["map_sha256"]==WELLS,"Wrong game or map")
    with closing(MPQArchive(a.source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    histories,frames=history(old,raw)
    orders,stats=collect(histories,frames,parent,states,users,geo,conflicts,old,codec,entries,labels,examples)
    wire,index,fields=merge(entries,previous,parent,codec,stats)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"stage"
        stage.mkdir()
        branch=emit(orders,stage/"orders")
        folder=stage/"fields"
        folder.mkdir()
        (folder/"unit-targets.private.bin").write_bytes(wire)
        (folder/"unit-targets.private.jsonl").write_bytes(index)
        save(folder/"report.json",fields)
        report=dict(build=98858,root=ROOT,source=SOURCE,map=WELLS,camp=camp,mobile=MOBILE,orders=ORDER_CONTROLS,
                    parent=BASE[1],prior_fields=PREVIOUS[1],branch=branch,counts=stats,
                    field_receipt=digest((folder/"report.json").read_bytes()),
                    allocation_verified=False,positions_simulated=False,detached_updates_promoted=0)
        save(stage/"report.json",report)
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","legacy","gate","wells","curve","catalogs","observations",
                 "intervals","parent","prior","output"):
        cli.add_argument(name,type=Path)
    result=project(cli.parse_args())
    print(result["branch"],result["field_receipt"])
