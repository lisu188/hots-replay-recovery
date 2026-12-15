"""Preserve physically recorded implicit orders against live identified primary heroes."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
from common_attack_orders_98858 import resolve
from encoders import encode_game_events
from fractional_slam_98858 import report_file
from fractional_unit_orders_98858 import ISSUES
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import LEGACY, history
from point_sessions_98785 import strip
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from target_clicks_98858 import CONTROL_RECEIPT
from unit_issues_98785 import identity
from unit_updates_98858 import geometry, json_report

BASE = (265238, "a4f5c210cad4527f6f0a4271bb30f8bd55705b2644ac5cd43c68a2536e72d385")
INDEX = (428757, "d9e58a104e31d9af21c167b03597fee2990f729495a5742bc998fe1b8232eaab")
EXTRA = "3ec592fb06025806317569f85a95c968d3ef5dd93c544746a667c1477e2e8227"


def references(observations, binding):
    reports = [
        json_report(observations/"unit-issues-98858.json", *ISSUES),
        report_file(observations/"click-controls-98858.json", CONTROL_RECEIPT),
        report_file(observations/"extra-target-clicks-98858.json", EXTRA),
    ]
    for item in reports:
        check((item["build"],item["root"])==(98858,ROOT),"Wrong build")
    check(all(reports[i]["map"]["map_sha256"]==binding["map_sha256"] for i in (0,2)),"Map mismatch")
    good,bad=Counter(),Counter()
    for control in [*reports[1]["controls"],reports[2]["control"]]:
        good.update(control["exact_ordinary_lives"])
        bad.update(control["different_ordinary_lives"])
    native=set()
    for name,evidence in reports[0]["confirmed_source_snapshot_types"].items():
        if not name.startswith("Hero"):
            continue
        ref=evidence["native_link_reference"]
        check(evidence["type_link"]==ref["link"] and evidence["matched_implicit_issues"]>0
              and evidence["distinct_issue_replays"]>0 and ref["update_recordings"]>0
              and ref["selection_recordings"]>0 and not ref["observed_aliases"],"No current unit witness")
        native.add((name,evidence["type_link"]))
    return native,good,bad


def living(tag, owner, tick, states, heroes, conflicts):
    if tag not in heroes or any(lo<=tick<=hi for lo,hi,*_ in conflicts.get(tag,())):
        return False
    name,pair,pred,recorded=heroes[tag]
    current=at(states.get(tag,()),tick)
    life=at(pred,tick)
    return bool(current and current[0]<tick and current[1:]==(name,owner,True)
                and pair[0]==owner and life and life[0]<tick and life[1] and life==at(recorded,tick))


def selected_orders(items):
    selected=set()
    anchor=None
    for i,r in items:
        k=r["_eventid"]
        if k in (25,29,101,102):
            selected=None
        if k==28 and r["m_controlGroupId"]==10:
            anchor=i
            delta=r["m_delta"]
            if selected is not None or delta["m_removeMask"]=={"ZeroIndices":[]}:
                survivors=remove_items(sorted(selected or ()),delta["m_removeMask"])
                selected=set(survivors)|set(delta["m_addUnitTags"])
        if k==27:
            actor=divmod(next(iter(selected)),1<<18) if selected and len(selected)==1 else None
            yield i,r,actor,anchor


def mapped(tag,selection,user):
    return (selection["_eventid"]==28 and selection["_userid"]["m_userId"]==user
            and selection["m_controlGroupId"]==10
            and selection["m_delta"]["m_addUnitTags"]==[(tag[0]<<22)|tag[1]])


def unchanged_position(peers, src):
    xyz=tuple(src["m_snapshotPoint"][k] for k in "xyz")
    return {p for points in peers.values() for p in points}=={xyz}


BBASE=(269768,"7bcd66596e4a88f6d696decb8c23ca65064cc8134b40273c0e28eb7bfdac12d1")
BINDEX=(431226,"9fb1e0aaad6920a82c8ee325dd6a52234b2d0866259a2185edb0dd08674de725")
BRIGHTWING="HeroFaerieDragon"
ALTITUDE="c4b201353b72be41c1aaa862c1a661fb5725183c953c271e83128fcfdf4af4fc"


def wing_link(observations,receipt,parent):
    data=report_file(receipt,ALTITUDE)
    check(data["root"]==ROOT and data["equal_legacy_height_bytes"] and
          (data["catalog"]["unit"],data["catalog"]["height"])==(BRIGHTWING,1),"Catalog or terrain")
    current=[r for r in data["controls"].values() if r["build"]==98858]
    check(len(current)==2 and all(r["link"]==470 and r["plus_4096"]["ordinary"]>0 for r in current)
          and data["controls"][SOURCE]["link"]==64,"Unverified height or link")
    cases=report_file(observations/"slam-snapshots-98858.json",
                      "1ecf62d3407ccd1ec63fda03567f4efb5bd21e9b8ec3794d06599d3b9e0f9279")
    evidence=cases["targets"][BRIGHTWING]
    link=evidence["link"]
    check(link==470 and evidence["roles"]["implicit_flags111_timer0"]==111
          and evidence["roles"]["updates"]==5,"Current Brightwing identity")
    for n in (23,48444):
        check(parent[n]["_eventid"]==28 and parent[n]["m_delta"]["m_addSubgroups"][0]["m_unitLink"]==link,
              "Translated Brightwing selection")
    return {(BRIGHTWING,link)}


MOVING_BASE = (281290,"ef0909b0a582993af7298c82d591f2ea4f1f8c395c0322fa64e99159e5dcd975")
MOVING_INDEX = (443224,"ec2360b37211aa1d0776d19fc3fd513be6fdc0620bb37daad5a484fb795fae80")


def unit_observations(histories):
    """Keep the original frames distinct, including equal positions on the same tag."""
    table={}
    for user,items in histories.items():
        for i,row in items:
            k=row["_eventid"]
            src=(row["m_target"] if k==105 else
                 row["m_data"].get("TargetUnit") if k==27 else None)
            if src:
                table.setdefault((src["m_tag"],row["_gameloop"]),[]).append((i,user,row))
    return table


def moving_pair(table,i,user,row):
    """Require one recorded order and one following keyless update on the same unit."""
    src=row["m_data"]["TargetUnit"]
    group=table.get((src["m_tag"],row["_gameloop"]),[])
    if len(group)!=2 or group[0]!=(i,user,row):
        return None
    j,owner,nxt=group[1]
    if j!=i+1 or user!=owner or nxt["_eventid"]!=105 or nxt["m_sequence"] is not None:
        return None
    target=nxt["m_target"]
    point=target["m_snapshotPoint"]
    if target!=dict(src,m_snapshotPoint=point):
        return None
    if all(point[c]==src["m_snapshotPoint"][c] for c in "xy"):
        return None
    return target


def project(a):
    pinned(a.source,635140,SOURCE)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    native,good,bad=references(a.observations,binding)
    owners,peers,_,_,_,_,_,heroes,_,_=geo
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(a.source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    histories,frames=history(old,raw)
    target=target_protocol()
    extended=getattr(a,"brightwing",None) is not None
    moving=getattr(a,"moving",False)
    check(not (moving and extended),"Separate source populations")
    base,index=(BBASE,BINDEX) if extended else (BASE,INDEX)
    if moving:
        base,index=MOVING_BASE,MOVING_INDEX
        observations=unit_observations(histories)
    parent=read_parent(a.parent,base,index,target)
    if extended:
        native=wing_link(a.observations,a.brightwing,parent)
    by_target,by_actor,counts=Counter(),Counter(),Counter()
    chosen={}
    movement=Counter()
    for u,items in histories.items():
        usage=Counter(r["m_sequence"] for _,r in items if r["_eventid"]==27)
        for i,row,actor,anchor in selected_orders(items):
            if row["m_abil"] is not None or set(row["m_data"])!={"TargetUnit"}:
                continue
            counts["physical"]+=1
            if i in parent:
                counts["parent"]+=1
                continue
            seq=row["m_sequence"]
            tick=row["_gameloop"]
            src=row["m_data"]["TargetUnit"]
            if descriptor(row)!=LEGACY or type(seq) is not int or seq<=0 or usage[seq]!=1:
                counts["order_shape_or_reuse"]+=1
                continue
            obj=identity(tick,src["m_tag"],states,owners,18)
            if not obj or obj[0] not in heroes:
                counts["not_live_primary"]+=1
                continue
            tag,name,pair=obj
            if anchor not in parent or actor is None or not mapped(actor,parent[anchor],u):
                counts["selection"]+=1
                continue
            if not living(actor,users[u],tick,states,heroes,conflicts):
                counts["actor"]+=1
                continue
            if not living(tag,pair[0],tick,states,heroes,conflicts):
                counts["target_life"]+=1
                continue
            seen=peers[tag,tick]
            if moving:
                later=moving_pair(observations,i,u,row)
                if later is None or i+1 in parent or set(seen)!={u}:
                    counts["outside_pair"]+=1
                    continue
                other=dict(row,m_data={"TargetUnit":later})
                if resolve(other,obj,geo,native,good,bad) is None:
                    counts["second_snapshot_unresolved"]+=1
                    continue
                prev,bits=frames[i+1]
                following=observations[src["m_tag"],tick][1][2]
                check(prev==tick and encode_physical(old,following,prev)==bits,"Update frame")
            elif not unchanged_position(seen,src):
                counts["position_conflict"]+=1
                continue
            if extended and name!=BRIGHTWING:
                counts["other_primary"]+=1
                continue
            snap=resolve(row,obj,geo,native,good,bad,brightwing=extended)
            if snap is None:
                counts["link_lifetime_or_ground"]+=1
                continue
            before,frame=frames[i]
            check(encode_physical(old,row,before)==frame,"Source frame")
            flags,={delete_zero_bit(row["m_cmdFlags"],b) for b in range(9,15)}
            check(flags==0x80108 and snap["m_snapshotPoint"]==src["m_snapshotPoint"],"Shape")
            chosen[i]=dict(row,m_cmdFlags=flags,m_vector=None,m_data={"TargetUnit":snap})
            if moving:
                first,second=src["m_snapshotPoint"],later["m_snapshotPoint"]
                d2=sum((first[c]-second[c])**2 for c in "xy")
                movement["xy_squared_min"]=min(movement.get("xy_squared_min",d2),d2)
                movement["xy_squared_max"]=max(movement["xy_squared_max"],d2)
            by_target[name]+=1
            by_actor[heroes[actor][0]]+=1
            counts["corroborating_user" if any(v!=u for v in seen) else "issuer_only"]+=1
    expected=285 if moving else 237 if extended else 86
    check(counts["physical"]==740 and counts["parent"]==expected and sum(counts.values())==1480,"Population")
    if moving:
        check(len(chosen)==21 and counts["issuer_only"]==21,"Changed pair population")
    check(chosen and not set(chosen).intersection(parent),"Branch")
    order=sorted(chosen)
    rows=[chosen[i] for i in order]
    ledger=[[i,chosen[i]["_gameloop"],27] for i in order]
    wire=encode_game_events(rows,target)
    expected=delta_rows(rows,target)
    check(native_encode(expected)==wire and [f.event for f in iter_game_events(wire)]==expected
          and [strip(r) for r in target.decode_replay_game_events(wire)]==rows,"Different wire")
    idx=json.dumps(ledger,separators=(",",":")).encode()
    report=dict(source=SOURCE,baseline=len(parent),map_sha256=binding["map_sha256"],
                counts=counts,actors=by_actor,targets=by_target,added=len(chosen),
                wire_bytes=len(wire),wire_sha256=digest(wire),index_bytes=len(idx),index_sha256=digest(idx),
                world_positions_recomputed=False,execution_verified=False,synchronization_verified=False)
    if extended:
        report.update(altitude_sha256=ALTITUDE,terrain_offset=4096)
    if moving:
        report.update(movement=movement,updates_added=0,update_keys_inferred=0,
                      order_snapshot="first frame",same_loop_different_positions=len(order))
    a.output.mkdir()
    (a.output/"game-inputs.private.bin").write_bytes(wire)
    (a.output/"ordinals.private.json").write_bytes(idx)
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(report))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","observations","intervals","parent","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--brightwing",type=Path,help="Use the 26,057 parent and verified Brightwing flight evidence")
    cli.add_argument("--moving",action="store_true",help="Use adjacent distinct issuer snapshots and parent 26,763")
    project(cli.parse_args())
