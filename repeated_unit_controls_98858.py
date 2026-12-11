"""Verify persistence of an ordinary unit command reference across two identical unit snapshots."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from command_chain_controls_98858 import HISTORICAL,RECENT,cohorts
from bounded_point_sequences_98858 import FAMILY,BREAKS
from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY,check,digest,native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import issue_class

BLIND={
    "15b898ce08ce4f7acd514f920508c5e4c27b92ca6e7446b0d1c758fbc1a1fc75",
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a",
    "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172",
    "aa1bbeb5ac8c30a77434b701faefe3d54882cb888b533e6282934ab334cd7ca9",
    "e4ea38615186e82141a1baebee46f3cf27d6613f385754ae24483b74eb0b9ca8"}


def scan_units(job,keep=False):
    path,key,build=job
    old=build==41810
    check(digest(path.read_bytes())==key,"Wrong replay hash")
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if not old:check(head["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        raw=read_member(arc,"replay.game.events")
    seen=defaultdict(set);issuer={};before={};direct={}
    summary=Counter()
    counts=defaultdict(Counter);examples={};candidates={};checked=set()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u=r["_userid"]["m_userId"];k=r["_eventid"]
        if k not in BREAKS|FAMILY:continue
        if k==105:
            summary["unit_updates"]+=1
            if u in direct:
                previous=direct[u]
                summary["adjacent_unit_updates"]+=1
                same=r["m_target"]==previous["m_target"]
                summary["adjacent_identical_snapshots"]+=same
                summary["adjacent_identical_snapshots_and_keys"]+=same and r["m_sequence"]==previous["m_sequence"]
                summary["adjacent_matching_tags"]+= r["m_target"]["m_tag"]==previous["m_target"]["m_tag"]
            direct[u]=r
        else:
            direct.pop(u,None)
        if k in BREAKS:
            seen[u].clear();issuer.pop(u,None);before.pop(u,None)
        elif k==27:
            seq=r["m_sequence"]
            if issue_class(r)=="ordinary_TargetUnit" and seq not in seen[u]:
                issuer[u]=i,r,prev,frame
            else: issuer.pop(u,None)
            seen[u].add(seq);before.pop(u,None)
        elif k!=105:before.pop(u,None)
        elif u in issuer:
            ix,cmd,prior,cwire=issuer[u]
            seq=cmd["m_sequence"]
            if u in before:
                a,anchor,aprev,awire=before[u]
                if (r["m_target"]==anchor["m_target"] and anchor["m_sequence"] in ((None,seq) if old else (seq,))):
                    labels=["repeat"]
                    if anchor["_gameloop"]<r["_gameloop"]:labels.append("later_loop")
                    if cmd["m_data"]["TargetUnit"]==r["m_target"]:labels.append("same_issue_snapshot")
                    found=r["m_sequence"]
                    status="absent" if found is None else "match" if found==seq else "different"
                    for label in labels:
                        counts[label][status]+=1
                        if status=="different" and label not in examples:examples[label]=[i,seq,found,digest(frame)]
                    for j,row,pr,wire in ((ix,cmd,prior,cwire),(a,anchor,aprev,awire),(i,r,prev,frame)):
                        if j in checked:continue
                        check(encode_game_events([dict(row,_gameloop=row["_gameloop"]-pr)],p)==wire,"Wrong covered source")
                        if not old:check(native_encode([native_row(row,pr,p)])==wire,"Independent native frame differs")
                        checked.add(j)
                    if keep:candidates[i]=(r,ix,a,seq,labels,digest(frame))
            before[u]=i,r,prev,frame
    result=dict(sha256=key,build=build,scores=counts,counterexamples=examples,adjacent=summary)
    return (result,candidates) if keep else result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cohort",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("replays",nargs="+",type=Path);cli.add_argument("--jobs",type=int,default=3)
    a=cli.parse_args();prior,first,later=cohorts(a.cohort)
    revisions={h:build for group,build in [(prior,98785),(first|later|RECENT|BLIND,98858),(set(HISTORICAL),41810)] for h in group}
    indexed={digest(p.read_bytes()):p for p in a.replays}
    check(indexed.keys()==revisions.keys() and len(indexed)==len(a.replays),"Incorrect replay cohort")
    with ProcessPoolExecutor(a.jobs) as pool:
        result=list(pool.map(scan_units,[(indexed[k],k,revisions[k]) for k in sorted(indexed)]))
    with a.output.open("xb") as file:file.write((json.dumps(result,indent=2)+"\n").encode())
    print([(r["build"],r["sha256"][:8],r["scores"].get("repeat")) for r in result])
