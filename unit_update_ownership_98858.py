"""Compare whole-match command-sequence ownership for physically explicit unit updates."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import HISTORICAL, cohorts


def ownership(case):
    path,h,build=case
    check(digest(path.read_bytes())==h,"Wrong reference")
    p=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if build!=41810:
            check(header["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        wire=read_member(arc,"replay.game.events")
    groups=defaultdict(list)
    optional=Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(p,wire)):
        k=r["_eventid"]
        if k not in (27,103,104,105):
            continue
        seq=r["m_sequence"]
        if k==105:
            optional["absent" if seq is None else "explicit"]+=1
        if seq is not None:
            groups[r["_userid"]["m_userId"],seq].append((i,r,prev,frame))
    signatures=Counter()
    update_counts=Counter()
    r108=Counter()
    for stream in groups.values():
        ids=[r["_eventid"] for _,r,_,_ in stream]
        if 105 not in ids:
            continue
        full=[(str(k) if k!=103 else f"103/{r['m_state']}") for k,(_,r,_,_) in zip(ids,stream,strict=True)]
        simple="/".join(full) if len(full)<=3 else "four_or_more"
        signatures[simple]+=1
        for j,(ix,row,prev,frame) in enumerate(stream):
            check(encode_game_events([{**row,"_gameloop":row["_gameloop"]-prev}],p)==frame,
                  "Explicit ownership frame differs")
            if build!=41810:
                check(native_encode([native_row(row,prev,p)])==frame,"Independent native ownership frame differs")
            if row["_eventid"]!=105:
                continue
            earlier=27 in ids[:j]
            following=27 in ids[j+1:]
            update_counts["has_earlier_issue" if earlier else "no_earlier_issue"]+=1
            if following:
                update_counts["has_later_issue"]+=1
            if ids.count(105)==1 and len(stream)>j+1 and ids[j+1]==103:
                nxt=stream[j+1][1]
                r108[f"next_state_{nxt['m_state']}"]+=1
                if nxt["_gameloop"]==row["_gameloop"]:
                    r108[f"same_loop_state_{nxt['m_state']}"]+=1
    check(sum(v for k,v in update_counts.items() if k in ("has_earlier_issue","no_earlier_issue"))
          ==optional["explicit"],"Incomplete unit update population")
    return dict(sha256=h,build=build,optional=optional,explicit_user_sequence_groups=sum(signatures.values()),
                ordered_group_shapes=signatures,updates=update_counts,subsequent_manager=r108)


def summarize(reports):
    def counts(k):
        return sum((Counter(r[k]) for r in reports),Counter())
    return dict(recordings=len(reports),sha256=sorted(r["sha256"] for r in reports),
                optional=counts("optional"),explicit_user_sequence_groups=sum(r["explicit_user_sequence_groups"] for r in reports),
                ordered_group_shapes=counts("ordered_group_shapes"),updates=counts("updates"),
                subsequent_manager=counts("subsequent_manager"))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cohort",type=Path)
    cli.add_argument("source",type=Path)
    cli.add_argument("references",nargs=31,type=Path)
    cli.add_argument("--history",type=Path,nargs=4,required=True)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    older,train,test=cohorts(a.cohort)
    hist={digest(path.read_bytes()):path for path in a.history}
    newer={digest(path.read_bytes()):path for path in a.references}
    check(set(hist)==set(HISTORICAL) and set(newer)==older|train|test,"Different physical recordings")
    cases=[(a.source,SOURCE,41810)]+[(path,h,41810) for h,path in hist.items()]
    cases += [(path,h,98785 if h in older else 98858) for h,path in newer.items()]
    with ProcessPoolExecutor(max_workers=3) as pool:
        measurements=list(pool.map(ownership,cases))
    report={k:summarize([r for r in measurements if r["sha256"] in g]) for k,g in (
        ("ten",{SOURCE}),("other_41810",set(hist)),("previous_98785",older),("current_98858",train),("held_out_98858",test))}
    a.out.write_bytes((json.dumps(report,indent=2)+"\n").encode())
