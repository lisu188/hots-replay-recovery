"""Score the two fixed one-update-per-loop point rules before admitting any new TEN frames."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_game_events as named_encode
from first_sound_timing import verify_manifest
from first_sync_game import game
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import CURRENT, check, native_row, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import HEAD65, SINGLE_CHAIN, SINGLE_IMMEDIATE, original_rows, qualified_intervals, strip
from predict_camp_captures import SOURCE


FIXED = (SINGLE_IMMEDIATE,SINGLE_CHAIN)
NINTH = ("b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18",1191738)
TENTH = ("23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb",1574655)
MAP = "377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1"
PARENT = "ce43e67536d87c50e6d57834ad414288cc8706b2acbb7d49970bdb766f34a678"
LEDGER = "119ef92ce17e1858181ba9cbdf65d4fd87b91b4d9129b31f26ac10acd87cea17"
TRAINING = "b7b27d7bd284c72a44521587b68cae01cbb23768b8df65d00b3b6828fef7425e"
PRIOR_R8 = "50328fad2a8e7808b978ace43e30a49ba175515998c83887a93305ca63e5af8d"


def digest(raw):
    return sha256(raw).hexdigest()


def score(case):
    path,fingerprint,build=case
    if build==CURRENT:
        p=target_protocol()
        data,_,_,_=read_case(path,fingerprint,path.stat().st_size,CURRENT,p)
    else:
        p,data=game(path,fingerprint,build)
    scores={name:Counter() for name in FIXED}
    seen={name:set() for name in FIXED}
    fails=[]
    for (i,row,prev,frame),sequence,label in qualified_intervals(p,data,41810 if build==41810 else 98348):
        if label not in FIXED:
            continue
        check(row["_eventid"]==104 and i not in seen[label],"Different event or repeated qualification")
        seen[label].add(i)
        actual=row["m_sequence"]
        result="omitted" if actual is None else "match" if actual==sequence else "different"
        scores[label][result]+=1
        encoded=named_encode([{**row,"_gameloop":row["_gameloop"]-prev}],p)
        check(encoded==frame,"Source frame re-encoding differs")
        replace={**row,"m_sequence":sequence}
        encoded_prediction=named_encode([{**replace,"_gameloop":row["_gameloop"]-prev}],p)
        check((encoded_prediction==frame)==(result=="match"),"Unexpected prediction encoding")
        if build!=41810:
            check(native_encode([native_row(row,prev,p)])==frame and native_encode([native_row(replace,prev,p)])==encoded_prediction,
                  "Independent target codec disagrees")
        if result=="different":
            fails.append(dict(rule=label,ordinal=i,loop=row["_gameloop"],expected=sequence,recorded=actual))
    return dict(sha256=fingerprint,build=build,scores=scores,counterexamples=fails)


def original_cohort(manifest,jobs):
    cases=[(Path(f),h,b) for f,h,b in verify_manifest(json.loads(manifest.read_bytes()))]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(score,cases))


def roster(file):
    p=target_protocol()
    with closing(MPQArchive(file)) as archive:
        players=p.decode_replay_details(archive.read_file("replay.details"))["m_playerList"]
    values={(x["m_toon"]["m_region"], x["m_toon"]["m_realm"], x["m_toon"]["m_id"]) for x in players}
    check(len(values)==10,"Different number of distinct players in the held-out match")
    return values


def geometry(gate,ordered):
    check(digest(gate.read_bytes())==GATE_MAP,"Unknown historical layout")
    pinned(ordered,2220850,MAP)
    def members(path):
        with closing(MPQArchive(path)) as arc:
            return {k:read_member(arc,k) for k in ("MapInfo","t3SyncHeightMap")}
    source=members(gate)
    check(members(ordered)==source,"Ordered map bounds or sync heightmap differ")
    return {k:digest(v) for k,v in source.items()}


def project(source,gate,prior_r8,parent,output):
    check(not output.exists(),"Choose a fresh output directory")
    proposed,reasons,_,_,found=original_rows(source,gate,set(FIXED))
    added={i:r for i,r in proposed.items() if r["_eventid"]==104}
    check(len(added)==sum(found.values()) and all(len(reasons[i])==1 for i in added),"Unexpected filtered source rows")
    p=target_protocol()
    pinned(prior_r8,4214430,PRIOR_R8)
    with closing(MPQArchive(prior_r8)) as arc:
        old_game=read_member(arc,"replay.game.events")
    agreement={i:strip(r) for i,r in enumerate(p.decode_replay_game_events(old_game)) if i in added}
    check(agreement==added,"Different protected intermediate projection")
    baseline=pinned(parent/"game-inputs.private.bin",178571,PARENT)
    index=json.loads(pinned(parent/"ordinals.private.json",339236,LEDGER))
    old={}
    for (i,t,k),r in zip(index,p.decode_replay_game_events(baseline),strict=True):
        check(i not in old and (r["_gameloop"],r["_eventid"])==(t,k),"Different parent ledger")
        old[i]=strip(r)
    check(len(old)==20636 and list(old)==sorted(old) and not old.keys() & added.keys(),"Unexpected overlap or order")
    lookup={}
    for i,r in proposed.items():
        if r["_eventid"]==27:
            lookup.setdefault((r["_userid"]["m_userId"],r["m_sequence"]),[]).append(i)
    records=[]
    for i,r in sorted(added.items()):
        issue,=lookup[r["_userid"]["m_userId"],r["m_sequence"]]
        check(issue<i and old.get(issue)==proposed[issue],"Issuing command not already verified in parent")
        records.append([i,issue,reasons[i][0]])
    merged={**old,**added}
    order=sorted(merged)
    rows=[merged[i] for i in order]
    packed=named_encode(rows,p)
    native=[native_row(row,rows[j-1]["_gameloop"] if j else 0,p) for j,row in enumerate(rows)]
    check(native_encode(native)==packed and [f.event for f in iter_game_events(packed)]==native and
          [strip(r) for r in p.decode_replay_game_events(packed)]==rows,"Different target representation")
    check(named_encode([merged[i] for i in order if i in old],p)==baseline and
          order[:33]==list(range(33)) and order[33]>33 and digest(packed[:701])==HEAD65,"Parent or opening differs")
    ledger=json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in zip(order,rows)],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as temp:
        stage=Path(temp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(packed)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"additional-ordinals.private.json").write_text(json.dumps(records,separators=(",",":")),encoding="ascii")
        stage.rename(output)
    return dict(parent_sha256=PARENT,parent_rows=len(old),new_rows=len(added),new_by_rule=found,admitted=len(order),
                omitted=104257-len(order),game_sha256=digest(packed),game_bytes=len(packed),ledger_sha256=digest(ledger),
                ledger_bytes=len(ledger),prior_projected_records_matching=len(agreement),continuous_opening_rows=33)


def generate(manifest,training,ninth,tenth,source,gate,ordered,prior_r8,parent,output,jobs):
    geo=geometry(gate,ordered)
    training_data=training.read_bytes()
    check(digest(training_data)==TRAINING,"Different original eight-control report")
    preliminary=json.loads(training_data)
    training_set={c["sha256"] for c in preliminary["controls"]}
    check(len(training_set)==8 and not training_set & {NINTH[0],TENTH[0]},"Repeated held-out control")
    tested=[]
    for file,(h,size) in zip((ninth,tenth),(NINTH,TENTH),strict=True):
        pinned(file,size,h)
        tested.append(score((file,h,CURRENT)))
    historic=original_cohort(manifest,jobs)
    cohorts=[("numeric_98348",[r for r in historic if r["build"]==98348]),
             ("historical_41810",[r for r in historic if r["build"]==41810]),("heldout_98785",tested)]
    totals={}
    for name,cohort in cohorts:
        totals[name]={}
        for rule in FIXED:
            tally=Counter()
            for r in cohort:tally.update(r["scores"][rule])
            check(tally["different"]==0,"Physical counterexample: "+name+" "+rule)
            if name!="historical_41810":
                check(all(r["scores"][rule]["match"]>0 for r in cohort),"Missing numeric examples in a control")
            totals[name][rule]=dict(tally)
    old_scores={k:dict(sum((Counter(c["sequence_rules"].get(k,{})) for c in preliminary["controls"]),Counter())) for k in FIXED}
    check(all(v.get("match",0)>0 and v.get("different",0)==0 for v in old_scores.values()),"Development scores differ")
    shared=len(roster(ninth)&roster(tenth))
    return dict(target_build=CURRENT,source_sha256=SOURCE,map_sha256=MAP,layout=geo,heldout_controls=tested,
                heldout_shared_accounts=shared,development_counts=old_scores,
                comparison_counts={n:len(c) for n,c in cohorts},scores=totals,
                source_numeric_confirmation_available=any(r["scores"][k]["match"]>0 for r in cohorts[1][1] for k in FIXED),
                game=project(source,gate,prior_r8,parent,output),verified_target_sync_records=0,
                target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("manifest","training","ninth","tenth","source","gate","ordered","prior_r8","parent","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--jobs",type=int,choices=(1,2,3,4),default=1)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
