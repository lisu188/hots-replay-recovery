"""Rebuild explicit TEN point issues and their corroborated sequence references for build 98785."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from command_interval_sequences import RULES, candidates, intervals
from encoders import encode_game_events as named_encode
from first_sync_game import game
from first_tier_inputs_98785 import ABATHUR
from hero_revive_wire import GATE_MAP
from implicit_point_issues import LEGACY_FLAGS, check_schema, eligible, generate as source_issues, mapped_candidates
from immediate_point_updates import match as immediate
from literal_inputs_98785 import CONTROLS, CURRENT, ROOT_KEY, check, native_row, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE
from repair_r8_command_sequences import iter_frames, predictions_98285, source_predictions


MAPS={"0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35":2206738,
      "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2":2208125}
BASE="2d49de99a16cf7db15dbff1e37a87c8a9110fde1865c870b33f4630a361bfb58"
LEDGER="6892540c948a5ef5449143787f2ea7e99a3e74dbbdf26669286d106e6528415d"
HEAD65="c50b8e79e9ef5aa20be56dc0abb0df4cfa061b85aeb1c19977e4828b7516380a"
CONTINUATION=frozenset(("opening","interval","immediate"))
LATER="first_later_no_manager_closed"
SINGLE_IMMEDIATE="first_changed_point_between_consecutive_issues_one_update_per_loop"
SINGLE_CHAIN="later_point_between_consecutive_issues_one_update_per_loop"
NARROW=frozenset((LATER,SINGLE_IMMEDIATE,SINGLE_CHAIN))


def digest(raw):
    return sha256(raw).hexdigest()


def strip(row):
    return {k:v for k,v in row.items() if k!="_bits"}


def geometry(gate,maps):
    check(digest(gate.read_bytes())==GATE_MAP,"Unknown historical geometry")
    members=("MapInfo","t3SyncHeightMap")
    with closing(MPQArchive(gate)) as archive:
        expected={k:read_member(archive,k) for k in members}
    sizes={}
    for path in maps:
        data=path.read_bytes()
        h=digest(data)
        check(MAPS.get(h)==len(data) and h not in sizes,"Unexpected or repeated candidate map")
        with closing(MPQArchive(path)) as archive:
            check(all(read_member(archive,k)==v for k,v in expected.items()),"Different map bounds or height grid")
        sizes[h]=len(data)
    check(sizes==MAPS,"Both candidate layouts required")
    return {k:dict(bytes=len(v),sha256=digest(v)) for k,v in expected.items()}


def qualified_intervals(protocol,raw,profile):
    for issue,rows,nxt in intervals(protocol,raw,profile,{name:Counter() for name in RULES}):
        counts=Counter(r["_gameloop"] for _,r,_,_ in rows if r["_eventid"]==104)
        final_close=bool(rows and rows[-1][1]["_eventid"]==103 and rows[-1][1]["m_state"]==0)
        points=rows[:-1] if final_close else rows
        clean=(nxt is not None and nxt["m_sequence"]==issue["m_sequence"]+1 and points and
               all(r["_eventid"]==104 for _,r,_,_ in points) and max(counts.values(),default=0)==1)
        if clean and immediate(issue,rows[0][1],profile) is not None:
            yield rows[0],issue["m_sequence"],SINGLE_IMMEDIATE
        for item,seq,labels in candidates(issue,rows,nxt):
            if LATER in labels:
                yield item,seq,LATER
            if clean and "chain_firstsame" in labels:
                yield item,seq,SINGLE_CHAIN


def current_case(case, *, build=CURRENT, root=ROOT_KEY):
    path,h,size=case
    target=target_protocol()
    check_schema(target,98348)
    raw,_,_,_=read_case(path,h,size,build,target)
    with closing(MPQArchive(path)) as archive:
        header=target.decode_replay_header(archive.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex()==root,"Wrong reference data root")
    # These three selectors operate on the observed modern command family and flag layout.
    # The optional manager/update sequence is never used to generate a candidate.
    predictions=predictions_98285(target,raw)
    rules=defaultdict(Counter)
    qualified_rows={}
    flags=Counter()
    initial_flags=Counter()
    vectors=Counter()
    states=Counter()
    counterexamples=[]
    reached=set()
    first_command_users=set()
    enclosing_bytes=issue_bytes=0
    for (i,r,_,_),seq,label in qualified_intervals(target,raw,98348):
        check(i in predictions and predictions[i][0]==seq,"Bounded rule has no preceding issue evidence")
        previous,labels=qualified_rows.setdefault(i,(seq,set()))
        check(seq==previous,"Conflicting bounded rules")
        labels.add(label)
    for i,(r,prev,frame) in enumerate(iter_frames(target,raw)):
        kind=r["_eventid"]
        user=r["_userid"]["m_userId"]
        if kind in (25,27,103,104,105) and user not in first_command_users:
            first_command_users.add(user)
            if eligible(r) and r["m_sequence"]==1:
                initial_flags[hex(r["m_cmdFlags"])]+=1
        if kind==103:states[r["m_state"]]+=1
        if (kind==27 and r["m_abil"] is None and set(r["m_data"])=={"TargetPoint"} and
                r["m_otherUnit"] is None and r["m_unitGroup"] is None):
            vectors["present" if r["m_vector"] is not None else "absent"]+=1
        if eligible(r):
            flags[hex(r["m_cmdFlags"])]+=1
            check(native_encode([native_row(r,prev,target)])==frame,"Current issue bytes disagree")
            issue_bytes+=len(frame)
        if i not in predictions:continue
        seq,labels=predictions[i]
        labels=labels|qualified_rows.get(i,(None,set()))[1]
        proposed={**r,"m_sequence":seq}
        good=(r["m_sequence"]==seq)
        for rule in labels:
            rules[rule]["match" if good else "different"]+=1
        if good:
            check(native_encode([native_row(proposed,prev,target)])==frame,"Predicted current frame bytes disagree")
            enclosing_bytes+=len(frame)
        else:
            check(native_encode([native_row(r,prev,target)])==frame and
                  native_encode([native_row(proposed,prev,target)])!=frame,"Control counterexample bytes disagree")
            counterexamples.append(dict(ordinal=i,loop=r["_gameloop"],kind=kind,
                                    predicted_sequence=seq,recorded_sequence=r["m_sequence"],rules=sorted(labels)))
        reached.add(i)
    check(reached==predictions.keys(),"Missing physical control rows")
    return dict(sha256=h,bytes=size,states=dict(states),implicit_flags=dict(flags),initial_flags=dict(initial_flags),
                vectors=dict(vectors),implicit_issue_bytes=issue_bytes,unique_sequence_rows=len(reached),
                predicted_sequence_bytes=enclosing_bytes,sequence_rules=dict(rules),counterexamples=counterexamples)


def select_rules(controls):
    flags=Counter()
    rules=defaultdict(Counter)
    for c in controls:
        check(c["vectors"].get("present",0)==0,"Implicit point issue with an independent vector")
        flags.update({int(k,16):n for k,n in c["implicit_flags"].items()})
        for label,scores in c["sequence_rules"].items():rules[label].update(scores)
    check(all(sum(c["sequence_rules"].get(label,{}).get("match",0)>0 for c in controls)>=2 for label in CONTINUATION|NARROW),
          "Insufficient cross-recording evidence for continuation class")
    check(sum(c["initial_flags"].get("0x80108",0)>0 for c in controls)>=2,"Initial flag mapping lacks an anchor")
    possible=mapped_candidates(sorted(LEGACY_FLAGS),flags)
    check(set(possible.values())=={tuple(LEGACY_FLAGS[k] for k in sorted(LEGACY_FLAGS))},
          "Ambiguous flag translation across current controls")
    # The single-update restrictions were formulated after opening all eight recordings.
    # Their native scores are exploratory and cannot authorize new TEN rows.
    prior_rules=CONTINUATION|{LATER}
    admitted={label for label,scores in rules.items() if label in prior_rules and
              scores["different"]==0 and scores["match"]>0}
    return admitted,sorted(possible)


def original_rows(source,gate,allowed):
    issues,_,_=source_issues(source,gate)
    forecasts=source_predictions(source)
    p,raw=game(source,SOURCE,41810)
    discovery=Counter()
    for (i,r,_,_),seq,label in qualified_intervals(p,raw,41810):
        if r["m_sequence"] is not None:continue
        check(i in forecasts and forecasts[i][0]==seq,"New bounded subset conflicts with source prediction")
        forecasts[i][1].add(label)
        if label in (SINGLE_IMMEDIATE,SINGLE_CHAIN):discovery[label]+=1
    counts=Counter()
    issuers=defaultdict(list)
    entering={}
    reasons={}
    withheld=Counter()
    user_boundary={}
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        kind,uid=r["_eventid"],r["_userid"]["m_userId"]
        if kind in (25,101,102):
            user_boundary[uid]=i
        if kind==27:
            issuers[uid,r["m_sequence"]].append(i)
        if i in issues:
            row=strip(issues[i])
            label=("explicit_point_issue",)
        elif i in forecasts:
            seq,labels=forecasts[i]
            active=sorted(labels&allowed)
            if not active:
                withheld["failed_98785_control_rule"]+=1
                continue
            prior=issuers[uid,seq]
            if (len(prior)!=1 or prior[0]<=user_boundary.get(uid,-1) or
                    prior[0] not in entering or entering[prior[0]]["_eventid"]!=27):
                withheld["missing_unique_admitted_source_issue"]+=1
                continue
            check(kind in (103,104) and r["m_sequence"] in (None,seq),"Contradictory original sequence")
            row={**strip(r),"m_sequence":seq}
            label=tuple(active)
        else:
            continue
        point=row["m_data"]["TargetPoint"] if kind==27 else row["m_target"] if kind==104 else None
        if point is not None:
            check(0<=point["x"]<=248*4096 and 0<=point["y"]<=208*4096,"Outside the historical map")
        check(named_encode([{**r,"_gameloop":r["_gameloop"]-prev}],p)==frame,"Source physical frame differs")
        entering[i]=row
        reasons[i]=label
        counts[kind]+=1
    return entering,reasons,dict(counts),dict(withheld),dict(discovery)


def join(baseline,additions,output,*,parent_wire=(141275,BASE),parent_ledger=(290200,LEDGER),
         parent_count=17640,prefix_sha=HEAD65):
    check(not output.exists(),"Use a fresh output directory")
    target=target_protocol()
    raw=pinned(baseline/"game-inputs.private.bin",*parent_wire)
    ledger=json.loads(pinned(baseline/"ordinals.private.json",*parent_ledger))
    old={}
    for (i,tick,kind),r in zip(ledger,target.decode_replay_game_events(raw),strict=True):
        check(i not in old and [tick,kind]==[r["_gameloop"],r["_eventid"]],"Parent ledger differs")
        old[i]=strip(r)
    check(len(old)==parent_count and list(old)==sorted(old),"Parent ordinals differ")
    overlap=old.keys()&additions.keys()
    check(all(old[i]==additions[i] for i in overlap),"Conflicting overlap with parent")
    merged={**old,**additions}
    order=sorted(merged)
    rows=[merged[i] for i in order]
    packed=named_encode(rows,target)
    native=[native_row(r,rows[j-1]["_gameloop"] if j else 0,target) for j,r in enumerate(rows)]
    check(native_encode(native)==packed and [f.event for f in iter_game_events(packed)]==native and
          [strip(r) for r in target.decode_replay_game_events(packed)]==rows,"Merged game codecs differ")
    check(named_encode([merged[i] for i in order if i in old],target)==raw,"Parent byte comparison failed")
    check(order[:33]==list(range(33)) and order[33]>33 and digest(packed[:701])==prefix_sha,"Opening changed")
    ledger_wire=json.dumps([[i,merged[i]["_gameloop"],merged[i]["_eventid"]] for i in order],
                           separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as temp:
        stage=Path(temp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(packed)
        (stage/"ordinals.private.json").write_bytes(ledger_wire)
        stage.rename(output)
    new=set(additions)-old.keys()
    return dict(parent_rows=len(old),parent_sha256=parent_wire[1],overlap_rows=len(overlap),
                new_rows=len(new),new_by_kind=dict(Counter(merged[i]["_eventid"] for i in new)),
                projected_inputs=len(rows),omitted_inputs=104257-len(rows),game_bytes=len(packed),game_sha256=digest(packed),
                ledger_bytes=len(ledger_wire),ledger_sha256=digest(ledger_wire),continuous_game_rows=33,
                continuous_game_loop=65,continuous_game_bytes=701,continuous_game_sha256=prefix_sha)


def generate(source,gate,nest,cocktail,baseline,controls,extra,output,jobs):
    check(not output.exists(),"Use a fresh output directory")
    binding=geometry(gate,[nest,cocktail])
    cases=[(controls/(h+".StormReplay"),h,n) for h,n in sorted(CONTROLS.items())]
    cases.extend((extra/(h+".private.StormReplay"),h,n) for h,n in sorted({**MORE,ABATHUR:971815}.items()))
    if jobs==1:
        refs=[current_case(c) for c in cases]
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            refs=list(pool.map(current_case,cases))
    allowed,deletions=select_rules(refs)
    admitted,reasons,counts,withheld,discovery=original_rows(source,gate,allowed)
    report=join(baseline,admitted,output)
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,source_sha256=SOURCE,
                candidate_maps=MAPS,geometry=binding,controls=refs,admitted_sequence_rules=sorted(allowed),
                feasible_deleted_flag_bits=deletions,source_projected_by_kind=counts,
                source_matches_by_rule=dict(Counter(r for v in reasons.values() for r in v)),
                unresolved_candidates=withheld,exploratory_source_candidates=discovery,
                exploratory_rules_used_to_admit_rows=False,game=report,verified_target_sync_records=0,
                conditional_on=["transfer of the observed implicit-issue flag projection",
                                "same selected actor and command semantics for the recorded point",
                                "source issue context and validation of matched interval patterns"],
                target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","nest","cocktail","baseline","controls","extra","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--jobs",type=int,choices=(1,2,3,4),default=1)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
