"""Rebuild delayed point updates between consecutively numbered historical orders."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS,FAMILY,delta_rows
from encoders import encode_game_events
from implicit_point_issues import eligible
from literal_inputs_98785 import ROOT_KEY,SOURCE,check,digest,native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical,iter_frames
from unit_update_refs_98858 import HISTORICAL,cohorts

GAME=(214133,"a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a")
LEDGER=(369466,"92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8")
SAMPLE="013b445822fafd3d946469e2d6cfef9bad0d72e375a48cc0d15aaf692632eab0"
RULES=("previous_close_open","previous_close_closed","isolated_close","paired_close")


def windows(items,old):
    busy=Counter(r["_gameloop"] for _,r,_,_ in items)
    starts=[j for j,(_,r,_,_) in enumerate(items) if r["_eventid"] in BREAKS or r["_eventid"]==27]
    occurrences=Counter(r["m_sequence"] for _,r,_,_ in items if r["_eventid"]==27)
    for j,(left,right) in enumerate(zip(starts,starts[1:])):
        ix,issuer,_,_=items[left]; next_ix,following,_,_=items[right]
        if not eligible(issuer) or issuer["m_cmdFlags"]!=(0x100108 if old else 0x80108):continue
        seq=issuer["m_sequence"]
        if seq is None or occurrences[seq]!=1:continue
        inside=items[left+1:right]
        if not inside or inside[0][1]["_eventid"]!=104 or inside[0][1]["_gameloop"]<=issuer["_gameloop"]:continue
        sequence_bound=following["_eventid"]==27 and following["m_sequence"]==seq+1
        closed=inside[-1][1]["_eventid"]==103 and inside[-1][1]["m_state"]==0
        points=inside[:-1] if closed else inside
        clean=sequence_bound and all(r["_eventid"]==104 for _,r,_,_ in points)
        rules={}
        if clean:
            if j:
                a=starts[j-1];prior_ix,prior,_,_=items[a];prior_end=items[left-1][1]
                if (prior["_eventid"]==27 and prior["m_sequence"]==seq-1 and a+1<left and
                    prior_end["_eventid"]==103 and prior_end["m_state"]==0 and prior_end["_gameloop"]<issuer["_gameloop"] and
                    all(r["_eventid"]==104 for _,r,_,_ in items[a+1:left-1])):
                    rules["previous_close_closed" if closed else "previous_close_open"]=(prior_ix,ix,next_ix)
            if closed:
                close_time=inside[-1][1]["_gameloop"];final_time=points[-1][1]["_gameloop"]
                if close_time>final_time and busy[close_time]==1 and all(busy[r["_gameloop"]]==1 for _,r,_,_ in points):
                    rules["isolated_close"]=(ix,next_ix)
                if close_time==final_time and busy[close_time]==2 and all(busy[r["_gameloop"]]==1 for _,r,_,_ in points[:-1]):
                    rules["paired_close"]=(ix,next_ix)
        for item in inside:
            if item[1]["_eventid"]!=104:break
            yield item,seq,rules


def inspect(job,parent=None):
    path,key,build=job;old=build==41810
    check(digest(path.read_bytes())==key,"wrong capture identity")
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"]);v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build]),"wrong build triple or root")
        raw=read_member(arc,"replay.game.events")
    groups=defaultdict(list);counts=defaultdict(Counter);broad=Counter();example=None;hits={};skipped=Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in BREAKS|FAMILY:groups[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    expected=bytearray();actual=[]
    explicit=Counter();all_issues=defaultdict(list)
    for u,items in groups.items():
        for i,r,_,_ in items:
            if r["_eventid"]==27:all_issues[u,r["m_sequence"]].append(i)
        for (i,r,prev,frame),seq,rules in windows(items,old):
            truth=r["m_sequence"];status="absent" if truth is None else "match" if seq==truth else "wrong"
            broad[status]+=1
            if status=="wrong" and example is None:
                check(encode_physical(p,r,prev)==frame,"wrong counterexample bytes")
                example=dict(ordinal=i,loop=r["_gameloop"],proposed=seq,actual=truth,frame_sha256=digest(frame))
            if not rules:continue
            for name in rules:counts[name][status]+=1
            if old:
                check(encode_physical(p,r,prev)==frame,"wrong historical delayed frame")
            else:
                actual.append(native_row(r,prev,p));expected.extend(frame)
                if len(actual)>=512:
                    check(native_encode(actual)==expected,"wrong native delayed frames");actual.clear();expected.clear()
            if parent is None:continue
            check(old and truth in (None,seq),"historical sequence contradicts interval")
            valid={name:ords for name,ords in rules.items() if all(a in parent and parent[a]["_eventid"]==27 and parent[a]["_userid"]==r["_userid"] for a in ords[-2:])}
            if not valid:skipped["qualifying_order_not_in_parent"]+=1;continue
            for name,ords in valid.items():
                check([parent[a]["m_sequence"] for a in ords[-2:]]==[seq,seq+1],"parent anchor keys differ")
                issuing=parent[ords[-2]]
                check(eligible(issuing) and issuing["m_cmdFlags"]==0x80108,"parent issuing shape differs")
            row={**strip(r),"m_sequence":seq};pt=r["m_target"]
            check(0<=pt["x"]<=248*4096 and 0<=pt["y"]<=208*4096,"source target outside map")
            if i in parent:
                check(strip(parent[i])==row,"prior target fields differ");skipped["already_qualified"]+=1
            else:hits[i]=(row,valid)
        if parent is not None:
            for j,(i,r,_,_) in enumerate(items):
                if i in parent or r["_eventid"]!=104 or r["m_sequence"] is None:continue
                seq=r["m_sequence"];issues=all_issues[u,seq]
                follow=items[j+1][1] if j+1<len(items) else {}
                check(follow.get("_eventid")==103 and follow["m_sequence"]==seq and follow["_gameloop"]==r["_gameloop"],"different explicit manager pair")
                condition="earlier_issue" if any(v<i for v in issues) else "later_issue_only" if issues else "no_issue"
                explicit[f"state_{follow['m_state']}/{condition}"]+=1
    if actual:check(native_encode(actual)==expected,"wrong trailing native frames")
    return dict(build=build,sha256=key,physical_by_rule=dict(counts),blind_latest_issue=dict(broad),counterexample=example,
                withheld_explicit_104=dict(explicit),skipped=dict(skipped)),hits


def measure(job):
    return inspect(job)[0]


def verify_controls(paths,prior):
    older,seven,ten=cohorts(prior);keys={digest(f.read_bytes()):f for f in paths}
    modern=set(keys)-older-set(HISTORICAL);late=modern-seven-ten
    check(len(paths)==len(keys)==42 and set(HISTORICAL)<=keys.keys() and older<=keys.keys() and seven|ten<=modern and len(late)==7 and
          digest(" ".join(sorted(modern)).encode())==SAMPLE,"wrong comparison cohort")
    groupkeys=(older,seven,ten,late,set(HISTORICAL))
    jobs=[(p,k,41810 if k in HISTORICAL else 98785 if k in older else 98858) for k,p in sorted(keys.items())]
    with ProcessPoolExecutor(max_workers=4) as pool:receipts=list(pool.map(measure,jobs))
    summaries=[]
    for name,g in zip(("98785","98858_discovery","98858_holdout_10","98858_holdout_7","41810"),groupkeys):
        group=[r for r in receipts if r["sha256"] in g]
        summary={}
        for label in RULES:
            scores=sum((Counter(r["physical_by_rule"].get(label,{})) for r in group),Counter())
            n=sum(bool(r["physical_by_rule"].get(label)) for r in group)
            summary[label]=dict(matches=scores["match"],absent=scores["absent"],wrong=scores["wrong"],recordings=n)
        summaries.append(dict(group=name,rules=summary,loose=sum((Counter(r["blind_latest_issue"]) for r in group),Counter())))
    allowed=[rule for rule in RULES if all(g["rules"][rule]["recordings"]>=2 and not g["rules"][rule]["wrong"] and
            (g["group"]=="41810" or not g["rules"][rule]["absent"]) for g in summaries)]
    return dict(rules=list(RULES),admitted_rules=allowed,groups=summaries,controls=receipts)


def write_branch(source,baseline,gate,wells,control_receipt,context_receipt,output):
    control=json.loads(control_receipt.read_bytes())
    check(digest(control_receipt.read_bytes())=="6e6369631548bea7fc68a37a404ec9ccc48e12ecfc069ea51357ab780a902653","wrong physical control receipt")
    valid=set(control["admitted_rules"])
    check(valid=={"previous_close_open"},"wrong control qualification")
    check(digest(context_receipt.read_bytes())=="e731a95e56e59e642f8dacf25b30fc7bdc68741bd17aecb191bfb8e8972baace","wrong span controls")
    contexts=json.loads(context_receipt.read_bytes())["groups"]
    check([g["group"] for g in contexts]==["current24","blind3","98785","original4"] and all(
          g["observations"].get("wrong",0)==0 and g["observations"].get("absent",0)==0 and
          g["observations"].get("matching_order_shapes_match",0)>0 for g in contexts[:3]),"native comparison differs")
    geometry=verify_map(gate,wells);p=target_protocol();parent=read_parent(baseline,GAME,LEDGER,p)
    check(len(parent)==22433 and not output.exists(),"wrong baseline or destination")
    old,cases=inspect((source,SOURCE,41810),parent)
    from delayed_span_context_98858 import read,intervals
    _,users=read(source,41810);bounded={};proven=[]
    for items in users.values():
        for prev,close,cur,nxt,run,sig in intervals(items,True):
            seq=cur[1]["m_sequence"]
            if not sig or cur[0] not in parent or nxt[0] not in parent:continue
            prefix=[]
            for k,frame,_,_ in run:
                if k not in parent:break
                check(strip(parent[k])=={**strip(frame),"m_sequence":seq},"prior target update differs")
                prefix.append(k)
            if not prefix:continue
            if len(prefix)<len(run) and all(g["max_rows"]["matching_order_shapes"]>=len(run) for g in contexts[:3]):
                proven.append(dict(previous_issue=prev[0],source_close=close[0],issuer=cur[0],next_issue=nxt[0],
                                   previous_issue_in_baseline=prev[0] in parent,prefix=len(prefix),rows=len(run)))
                for k,_,_,_ in run[len(prefix):]:bounded[k]=(prev[0],cur[0],nxt[0],prefix)
    rows=[];index=[];anchors=[];labels=Counter()
    for i,(r,rules) in sorted(cases.items()):
        goods={k:v for k,v in rules.items() if k in valid}
        if not goods or i not in bounded:continue
        before,issuer,next_issue,prefix=bounded[i]
        check(goods["previous_close_open"]==(before,issuer,next_issue),"different historical boundaries")
        rows.append(r);index.append([i,r["_gameloop"],104]);anchors.append([i,goods,prefix]);labels.update(goods.keys())
    wire=encode_game_events(rows,p);native=delta_rows(rows,p)
    check(rows and native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"delayed update encoding")
    ledger=json.dumps(index,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire);(stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issue-anchors.private.json").write_bytes(json.dumps(anchors,separators=(",",":")).encode())
        stage.rename(output)
    return dict(build=98858,source=SOURCE,baseline=22433,geometry=geometry,controls_sha256=digest(control_receipt.read_bytes()),
                original=old,added=len(rows),by_rule=labels,supported_spans=proven,context_sha256=digest(context_receipt.read_bytes()),
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(ledger),
                ledger_sha256=digest(ledger),overlap=0,sync_added=0)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);subs=cli.add_subparsers(dest="action",required=True)
    refs=subs.add_parser("controls");refs.add_argument("prior",type=Path);refs.add_argument("report",type=Path);refs.add_argument("paths",type=Path,nargs="+")
    emit=subs.add_parser("emit")
    for k in ("source","baseline","gate","wells","control_receipt","context_receipt","output","report"):emit.add_argument(k,type=Path)
    args=vars(cli.parse_args());mode=args.pop("action");report=args.pop("report")
    result=verify_controls(**args) if mode=="controls" else write_branch(**args)
    report.write_bytes((json.dumps(result,indent=2)+"\n").encode())
