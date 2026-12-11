"""Test whether an explicitly numbered unit-target update predicts a future command or numbered operation."""
import argparse
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY, check,digest,native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import HISTORICAL,cohorts


def original_point(event):
    target=event.get("m_data",{}).get("TargetUnit")
    return target or event.get("m_target")


def hit(stats, key, observed, predicted):
    stats[key+"/"+("match" if observed==predicted else "different")]+=1


def scan_one(case):
    path,h,build,*extra=case
    recovered=None
    if extra:
        raw=extra[0].read_bytes()
        check(h==SOURCE and digest(raw)=="fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb",
              "Incorrect TEN projection ledger")
        recovered={i for i,t,k in json.loads(raw) if k==27}
    old=build==41810
    p=load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==h,"Wrong replay")
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        ver=head["m_version"]
        check((ver["m_build"],ver["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if not old:
            check(head["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        raw=read_member(arc,"replay.game.events")
    users=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in (25,27,103,104,105):
            users[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    stats=Counter()
    later_shapes=Counter()
    by_state=Counter()
    reuse_intervening_orders=Counter()
    number_steps=Counter()
    examples={}
    for records in users.values():
        issues=[j for j,(_,r,_,_) in enumerate(records) if r["_eventid"]==27]
        same=defaultdict(list)
        markers=[]
        associations={}
        for j,(_,r,_,_) in enumerate(records):
            k=r["_eventid"]
            if k==27:
                same[r["m_sequence"]].append(j)
                markers.append(j)
            elif k==103 and r["m_state"] in (1,2):
                markers.append(j)
                if j and records[j-1][1]["_eventid"] in (104,105) and records[j-1][1]["_gameloop"]==r["_gameloop"]:
                    associations[j-1]=j
        marker_rank={j:i for i,j in enumerate(markers)}
        masked={at for row,at in associations.items() if records[row][1]["_eventid"]==105}
        independent=[at for at,j in enumerate(markers) if j not in masked and records[j][1]["m_sequence"] is not None]
        high,previous_max=0,{}
        for at,j in enumerate(markers):
            previous_max[at]=high
            number=records[j][1]["m_sequence"]
            if number is not None:
                high=max(high,number)
        for j,(i,r,prev,frame) in enumerate(records):
            k=r["_eventid"]
            if k!=105 or r["m_sequence"] is None:
                continue
            seq=r["m_sequence"]
            stats["explicit_updates"]+=1
            check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prev}],p)==frame,"Source update bytes differ")
            if not old:
                check(native_encode([native_row(r,prev,p)])==frame,"Native update bytes differ")
            prior_i=bisect_left(issues,j)-1
            next_i=bisect_right(issues,j)
            prior=issues[prior_i] if prior_i>=0 else None
            future=issues[next_i] if next_i<len(issues) else None
            past_same=[q for q in same[seq] if q<j]
            future_same=[q for q in same[seq] if q>j]
            stats["any_prior_same_number"]+=bool(past_same)
            stats["any_future_same_number"]+=bool(future_same)
            stats["next_issue_same_number"]+=future in future_same
            if next_i+1<len(issues):
                second=records[issues[next_i+1]][1]
                immediate=records[future][1]["m_sequence"]
                direction=immediate-second["m_sequence"]
                if direction in (-1,1):
                    name="next_two_descending" if direction==1 else "next_two_ascending"
                    hit(stats,name,seq,second["m_sequence"])
                    if original_point(second)==r["m_target"]:
                        hit(stats,name+"_matching_snapshot",seq,second["m_sequence"])
                    m=associations.get(j)
                    if m is not None and records[m][1]["m_state"]==2:
                        hit(stats,name+"_state_two",seq,second["m_sequence"])
                        if original_point(second)==r["m_target"]:
                            hit(stats,name+"_state_two_matching_snapshot",seq,second["m_sequence"])
            if not old:
                continue
            m=associations.get(j)
            check(m==j+1,"An explicit legacy unit update lacks its same-loop issuing manager")
            _,mgr,mprev,mwire=records[m]
            check(mgr["m_sequence"]==seq and encode_game_events([{**mgr,"_gameloop":mgr["_gameloop"]-mprev}],p)==mwire,
                  "Legacy manager sequence or bytes disagree")
            if prior is not None:
                previous=records[prior][1]["m_sequence"]
                hit(stats,"direct_previous_issue_plus_one",seq,previous+1)
                predicted=previous+marker_rank[m]-marker_rank[prior]
                hit(stats,"previous_issue_plus_count",seq,predicted)
            if future is not None:
                following=records[future][1]["m_sequence"]
                hit(stats,"direct_future_issue_minus_one",seq,following-1)
                predicted=following-marker_rank[future]+marker_rank[m]
                hit(stats,"future_issue_minus_count",seq,predicted)
            at=marker_rank[m]
            hit(stats,"one_based_marker_rank",seq,at+1)
            hit(stats,"prior_marker_high_water_plus_one",seq,previous_max[at]+1)
            head=bisect_left(independent,at)-1
            tail=bisect_right(independent,at)
            if head>=0 and tail<len(independent):
                lo,hi=independent[head],independent[tail]
                low=records[markers[lo]][1]["m_sequence"]
                high=records[markers[hi]][1]["m_sequence"]
                # Mask every paired unit-update and manager in the entire bracket, including this pair.
                if high-low==hi-lo and all(markers[k] in masked for k in range(lo+1,hi)):
                    hit(stats,"isolated_blind_gap",seq,low+at-lo)
                if high==low+2 and hi==lo+2:
                    hit(stats,"single_missing_number",seq,low+1)
            if at:
                prevnum=records[markers[at-1]][1]["m_sequence"]
                if prevnum is not None:
                    hit(stats,"preceding_marker_plus_one",seq,prevnum+1)
                    number_steps[str(seq-prevnum)]+=1
            if at+1<len(markers):
                nextnum=records[markers[at+1]][1]["m_sequence"]
                if nextnum is not None:
                    hit(stats,"following_marker_minus_one",seq,nextnum-1)
            if not future_same:
                continue
            later=future_same[0]
            ix,cmd,cprev,cwire=records[later]
            intervening=[records[q][1]["m_sequence"]-seq for q in issues[next_i:bisect_left(issues,later)]]
            relative=",".join(str(x) for x in intervening)
            reuse_intervening_orders[relative]+=1
            snap=original_point(cmd)
            shape=next(iter(cmd["m_data"]))
            by_state[str(mgr["m_state"])]+=1
            stats["unique_future_same_number"]+=len(future_same)==1
            stats["first_next_user_record_after_manager"]+=later==m+1
            stats["first_next_user_marker_after_manager"]+=at+1<len(markers) and markers[at+1]==later
            stats["future_issue_same_loop"]+=cmd["_gameloop"]==r["_gameloop"]
            stats["future_issue_same_snapshot"]+=snap==r["m_target"]
            stats["future_issue_same_tag"]+=bool(snap and snap.get("m_tag")==r["m_target"]["m_tag"])
            if recovered is not None:
                stats["future_issue_in_projection"]+=ix in recovered
                stats["projected_future_issue_same_snapshot"]+=ix in recovered and snap==r["m_target"]
            later_shapes[(shape,"implicit" if cmd["m_abil"] is None else "ability",hex(cmd["m_cmdFlags"]))]+=1
            check(encode_game_events([{**cmd,"_gameloop":cmd["_gameloop"]-cprev}],p)==cwire,
                  "Later order bytes differ")
            label=shape+("/same_snapshot" if snap==r["m_target"] else "/different_snapshot")
            if label not in examples:
                examples[label]=dict(update=i,manager=records[m][0],order=ix,loop_delta=cmd["_gameloop"]-r["_gameloop"],
                                     intervening_user_records=later-m-1,source_frame_sha256=digest(frame),
                                     later_frame_sha256=digest(cwire))
    return dict(sha256=h,build=build,counts=stats,later_shapes={"/".join(k):v for k,v in sorted(later_shapes.items())},
                manager_states_with_reuse=by_state,examples=examples,
                offsets_of_intervening_issue_keys=reuse_intervening_orders,
                previous_numbered_marker_delta=number_steps)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cohort",type=Path)
    cli.add_argument("source",type=Path)
    cli.add_argument("parent_ledger",type=Path)
    cli.add_argument("references",nargs=17,type=Path)
    cli.add_argument("--history",nargs=4,required=True,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    a=cli.parse_args()
    _,train,test=cohorts(a.cohort)
    ref={digest(p.read_bytes()):p for p in a.references}
    old={digest(p.read_bytes()):p for p in a.history}
    check(set(ref)==train|test and set(old)==set(HISTORICAL),"Different cohort")
    cases=[(a.source,SOURCE,41810,a.parent_ledger)]+[(p,h,41810) for h,p in old.items()]+[(p,h,98858) for h,p in ref.items()]
    with ProcessPoolExecutor(max_workers=3) as pool:
        outcomes=sorted(pool.map(scan_one,cases),key=lambda d:d["sha256"])
    a.out.write_bytes((json.dumps(outcomes,indent=2)+"\n").encode())
