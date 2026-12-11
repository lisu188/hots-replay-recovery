"""Score command closings with masked target keys and either two known points or the original interval condition."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from anchored_closes_98858 import predictors
from bounded_point_sequences_98858 import BREAKS,FAMILY
from encoders import encode_game_events
from implicit_point_issues import eligible, LEGACY_FLAGS
from literal_inputs_98785 import ROOT_KEY,check,digest,native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import cohorts,HISTORICAL

RECENT={"dfd8454ed84aca3bd176097e0b84a003babf4676d59428762aee87cb2c920d1f",
        "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a"}


def candidates(items,old):
    for (i,r,_,_),(issuer,order),(anchor,upd,_,_),seq,labels in predictors(items,old):
        for label in labels:
            yield i,issuer,(anchor,),seq,"one/"+label
    starts=[j for j,(_,r,_,_) in enumerate(items) if r["_eventid"] in BREAKS or r["_eventid"]==27]
    busy=Counter(r["_gameloop"] for _,r,_,_ in items)
    seen=set()
    for left,right in zip(starts,starts[1:]+[len(items)]):
        ix,cmd,_,_=items[left]
        if cmd["_eventid"]!=27:
            seen.clear()
            continue
        seq=cmd["m_sequence"]
        unique=seq not in seen
        seen.add(seq)
        if not unique or not eligible(cmd):continue
        flag=LEGACY_FLAGS.get(cmd["m_cmdFlags"]) if old else cmd["m_cmdFlags"]
        if flag not in LEGACY_FLAGS.values():continue
        stop=next((k for k in range(left+1,right) if items[k][1]["_eventid"]!=104),right)
        if stop>=right or stop-left<3:continue
        i,close,_,_=items[stop]
        if close["_eventid"]!=103 or close["m_state"]!=0:continue
        first=items[left+1][1]
        a,b=items[stop-2],items[stop-1]
        if any(v[1]["m_sequence"]!=seq and not(old and v[1]["m_sequence"] is None) for v in (a,b)):continue
        bounds=["two_prior"]
        t=close["_gameloop"]; issuing=cmd["_gameloop"];ta=a[1]["_gameloop"];tb=b[1]["_gameloop"]
        if not ta<tb:continue
        if first["_gameloop"]==issuing and busy[issuing]==2:bounds.append("issuing_pair")
        if t==tb and busy[t]==2:bounds.append("closing_pair")
        if t>tb and busy[t]==1:bounds.append("single_close")
        if all(v[1]["m_target"]!=cmd["m_data"]["TargetPoint"] for v in (a,b)):bounds.append("updated_position")
        nxt=items[right][1] if right<len(items) else None
        if nxt and nxt["_eventid"]==27 and nxt["m_sequence"]==seq+1:bounds.append("consecutive")
        if stop+1==right:bounds.append("terminal")
        if "consecutive" in bounds and "terminal" in bounds:bounds.append("terminal_consecutive")
        if "issuing_pair" in bounds:
            bounds.extend("issuing_pair_"+k for k in ("closing_pair","single_close","consecutive","terminal_consecutive") if k in bounds)
        if all(v[1]["m_sequence"]==seq or old and v[1]["m_sequence"] is None for v in items[left+1:stop]):
            all_anchors=tuple(v[0] for v in items[left+1:stop])
            for k in bounds:yield i,ix,all_anchors,seq,f"all/{flag:x}/{k}"
        for k in bounds:yield i,ix,(a[0],b[0]),seq,f"two/{flag:x}/{k}"


def scan(job,retain=False):
    path,key,build=job
    old=build==41810
    check(digest(path.read_bytes())==key,"Wrong physical replay")
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"]);v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3,"Different build")
        if not old:check(h["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Different root")
        raw=read_member(arc,"replay.game.events")
    by_user=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in BREAKS|FAMILY:by_user[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    scores=defaultdict(Counter);examples={};candidates_by_id=defaultdict(list)
    batch=[];captured=bytearray()
    def flush():
        if batch:
            check(native_encode(batch)==captured,"Independent physical frames mismatch")
            batch.clear();captured.clear()
    for records in by_user.values():
        lookup={i:(r,prev,frame) for i,r,prev,frame in records}
        checked=set()
        for i,issuer,anchors,seq,label in candidates(records,old):
            close,prev,frame=lookup[i]
            state="absent" if close["m_sequence"] is None else "match" if seq==close["m_sequence"] else "different"
            scores[label][state]+=1
            if state=="different" and label not in examples:
                examples[label]=[i,seq,close["m_sequence"],digest(frame)]
            for j in (i,issuer,*anchors):
                if j in checked:continue
                r,prior,actual=lookup[j]
                check(encode_game_events([dict(r,_gameloop=r["_gameloop"]-prior)],p)==actual,"Named frame mismatch")
                if not old:
                    batch.append(native_row(r,prior,p));captured.extend(actual)
                    if len(batch)==256:flush()
                checked.add(j)
            if retain:candidates_by_id[i].append((label,issuer,anchors,seq,close,digest(frame)))
    flush()
    result=dict(sha256=key,build=build,scores=scores,counterexamples=examples)
    return (result,dict(candidates_by_id)) if retain else result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cohort",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("replays",nargs="+",type=Path);cli.add_argument("--jobs",type=int,default=3)
    a=cli.parse_args()
    prior,first,later=cohorts(a.cohort)
    revisions={h:build for group,build in [(prior,98785),(first|later|RECENT,98858),(set(HISTORICAL),41810)] for h in group}
    indexed={digest(p.read_bytes()):p for p in a.replays}
    check(indexed.keys()==revisions.keys() and len(indexed)==len(a.replays),"Incorrect replay cohort")
    with ProcessPoolExecutor(a.jobs) as pool:
        result=list(pool.map(scan,[(indexed[k],k,revisions[k]) for k in sorted(indexed)]))
    with a.output.open("xb") as file:file.write((json.dumps(result,separators=(",",":"))+"\n").encode())
    print([(r["build"],r["sha256"][:8],len(r["scores"])) for r in result])
