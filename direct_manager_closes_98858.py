"""Rebuild immediate state-zero manager frames for TEN's 0x88108 target point issues."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS, FAMILY, delta_rows
from encoders import encode_game_events
from implicit_point_issues import eligible
from literal_inputs_98785 import ROOT_KEY, SOURCE, check, digest
from match_end_score_98858 import GROUPS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_update_refs_98858 import HISTORICAL


OLD_FLAG = 0x110108
NEW_FLAG = 0x88108
GAME = (214133,"a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a")
INDEX = (369466,"92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8")
AFFECTED = "78b827c271ae3505bdc325315bca1dbf420e669593894bdda42c1fc5ee0a882c"
BLIND = {
    "c1c4b10e93a708db1cb2b337c08750a3406f0e979f9d48b1ee01bb4a75324335",
    "33331fd87de2bf36ef45568f5e1a584679fdb6fc34ce4d839aa016f8f34e3ed6",
    "49512a2218341ad2c3586e261c6a00622293d42f8cf44829e732bef55e921852",
}


def scan(job, keep=False):
    build,h,path = job
    old = build==41810
    p = load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==h,"Unexpected physical recording")
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=head["m_version"]
        check((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3,"Mixed build")
        if not old:
            check(head["m_ngdpRootKey"]["m_data"].hex()==(ROOT if build==98858 else ROOT_KEY),"Wrong content")
        raw=read_member(arc,"replay.game.events")
    # Do not use any manager key to select an eligible issuer. Hold it aside until scoring.
    prefix={}
    issues=Counter()
    pairs=[]
    total=Counter()
    raw_states=Counter()
    flag = OLD_FLAG if old else NEW_FLAG
    alternate = 0x100108 if old else 0x80108
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if k not in BREAKS|FAMILY:
            continue
        if k==103:
            raw_states[r["m_state"]]+=1
        prior=prefix.pop(u,None)
        if prior is not None and k==103 and r["m_state"]==0 and prior[1]["_gameloop"]==t:
            j,order,order_prev,order_frame=prior
            pairs.append((j,order,order_prev,order_frame,i,r,prev,frame))
        if k==27:
            issues[u,r["m_sequence"]]+=1
            if eligible(r) and r["m_cmdFlags"] in (flag,alternate):
                total[r["m_cmdFlags"]]+=1
                prefix[u]=(i,r,prev,frame)
    stats=Counter()
    retained=[]
    for j,order,order_prev,order_frame,i,r,prev,frame in pairs:
        seq=order["m_sequence"]
        if issues[order["_userid"]["m_userId"],seq]!=1:
            continue
        expected=None if old else seq
        if order["m_cmdFlags"]==alternate:
            stats["other_flag_pairs"]+=1
            stats["other_flag_different_key"]+=r["m_sequence"]!=expected
            continue
        stats["qualified_pairs"]+=1
        stats["matching_key_or_old_absence"]+=r["m_sequence"]==expected
        check(encode_physical(p,order,order_prev)==order_frame and encode_physical(p,r,prev)==frame,
              "Captured issue or manager bytes differ")
        if keep:
            retained.append((j,order,i,r))
    stats["eligible_flag_issues"]=total[flag]
    return dict(build=build,replay=h,states=raw_states,counts=stats),retained


def measure(job):
    return scan(job)[0]


def affected_issuers(path):
    data=path.read_bytes()
    check(digest(data)==AFFECTED,"Changed primary death-window ledger")
    return {entry["ordinal"] for line in data.splitlines() if (entry:=json.loads(line))["represented"]}


def project(path,baseline,affected):
    p=target_protocol()
    parent=read_parent(baseline,GAME,INDEX,p)
    source,rows=scan((41810,SOURCE,path),True)
    exclude=affected_issuers(affected)
    derived={}
    skipped=[]
    for issuer,old_order,i,r in rows:
        seq=old_order["m_sequence"]
        projected_order=dict(strip(old_order),m_cmdFlags=NEW_FLAG,m_vector=None)
        check(parent.get(issuer)==projected_order and i not in parent and r["m_sequence"] is None,
              "Missing or changed target issuer, duplicate manager, or explicit old key")
        if issuer in exclude:
            skipped.append((issuer,i))
            continue
        derived[i]=dict(strip(r),m_sequence=seq)
    check(len(parent)==22433 and len(rows)==66 and len(skipped)==4 and len(derived)==62,
          "Unexpected direct manager coverage")
    order=sorted(derived)
    data=[derived[i] for i in order]
    native=delta_rows(data,p)
    wire=encode_game_events(data,p)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==data,"Different native and named readbacks")
    ledger=json.dumps([[i,derived[i]["_gameloop"],103] for i in order],separators=(",",":")).encode()
    return wire,ledger,skipped,source


def main(args):
    check(digest(args.cohort.read_bytes())==GROUPS,"Different training receipt")
    groups=json.loads(args.cohort.read_bytes())["rule_groups"]
    recent=set().union(*groups[1:])
    past=set(groups[0])
    paths={h:Path(v) for h,v in json.loads(args.paths.read_bytes()).items()}
    needed=recent|BLIND|past|set(HISTORICAL)|{SOURCE}
    check(set(paths)==needed and len(needed)==46,"Different validation pool")
    jobs=[(41810 if h in HISTORICAL else 98785 if h in past else 98858,h,paths[h]) for h in sorted(needed-{SOURCE})]
    with ProcessPoolExecutor(max_workers=3) as pool:
        controls=list(pool.map(measure,jobs))
    wire,ledger,skipped,source=project(paths[SOURCE],args.baseline,args.affected)
    totals={}
    for name,group in (("current_24",recent),("held_out_98858",BLIND),("held_out_98785",past),
                       ("independent_41810",set(HISTORICAL))):
        counts=sum((Counter(c["counts"]) for c in controls if c["replay"] in group),Counter())
        check(counts["qualified_pairs"]>0 and counts["matching_key_or_old_absence"]==counts["qualified_pairs"],
              "Pair rule failed or has no exposure in "+name)
        totals[name]=dict(counts)
    check(totals["current_24"].get("other_flag_different_key",0)>0,"Missing flag discrimination")
    report=dict(build=98858,root=ROOT,source=source,source_rows=66,added=62,
                withheld_issuer_and_close=skipped,groups=totals,controls=controls,
                baseline_wire=GAME,baseline_ledger=INDEX,wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_bytes=len(ledger),ledger_sha256=digest(ledger),state_one_or_two_omissions=0)
    check(not args.output.exists(),"Use a fresh destination")
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        stage=Path(tmp)/"direct"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(args.output)
    print(json.dumps({k:v for k,v in report.items() if k not in ("controls","source")},sort_keys=True))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("cohort","paths","baseline","affected","output"):
        cli.add_argument(name,type=Path)
    main(cli.parse_args())
