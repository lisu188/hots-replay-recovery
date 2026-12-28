"""Cross-check unit orders from three TEN heroes in all 80 indexed games on 98858."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from ability_retention_controls_98858 import explicit, identify
from ability_retention_summary_98858 import HELD_OUT
from bounded_aim_controls_98858 import check_boundary
from closed_point_controls_98858 import table
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from literal_inputs_98785 import check, digest
from match_selections import timeline
from mobile_target_controls_98858 import DEFENDERS, TYPES
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from paired_unit_links_98858 import eligible
from repair_r8_command_sequences import encode_physical
from single_prefix_98858 import REPORT
from unit_issues_98785 import identity


MOBILE = "867b4c7914fcf50f680b234fef9913a972bd7a4afc4c63863fa82c86045c35b5"
HEROES = {"Barbarian":261,"Greymane":354,"Kaelthas":387}
FLAGS = (256,1048832)


def qualifies(hero,order):
    if hero not in HEROES or not order["m_abil"]:
        return False
    mode=identify(order)
    if mode is None:
        return False
    link,flags,shape=mode
    return link in (26,HEROES[hero]) and flags in FLAGS and shape=="TargetUnit"


def actors(events,slots):
    result={}
    for e in events:
        if e["_gameloop"]>0:
            break
        if e["_eventid"]==9 and e["m_userId"] is not None:
            uid=e["m_userId"]
            check(uid not in result,"Duplicate user setup")
            name=slots[e["m_slotId"]]["m_hero"].decode()
            result[uid]=name
    return result


def inspect(job):
    key,paths,proof,labels=job
    path,index=map(Path,paths)
    check(digest(path.read_bytes())==key,"Recording identity")
    p=target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(98858,)*3
              and head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Control version")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tracker=read_member(arc,"replay.tracker.events")
        heroes=actors(p.decode_replay_tracker_events(tracker),slots)
        check(len(heroes)==10,"Missing user")
        selected={u:h for u,h in heroes.items() if h in HEROES}
        if not selected:
            return dict(roster=[],matches={},labelled={})
        raw=read_member(arc,"replay.game.events")
    meta,users,mark=table(index)
    check((meta["build"],meta["replay"],meta["game"],meta["size"],mark)==
          (98858,key,proof["game"],path.stat().st_size,proof["index"])
          and digest(raw)==proof["game"],"Changed control index or stream")
    events=list(p.decode_replay_tracker_events(tracker))
    state=timeline(events)
    owner=OwnerHistory(events)
    matches=Counter()
    labelled=Counter()
    for u,h in selected.items():
        for rec in users[str(u)]:
            i,t,kind,seq,_,_,offset,size,prior=rec
            if kind!=27 or not explicit(raw,offset):
                continue
            row=check_boundary(raw,rec,u,p)
            if not qualifies(h,row):
                continue
            row["_gameloop"]=t
            check(encode_physical(p,row,prior)==raw[offset:offset+size],"Changed order")
            snap=row["m_data"]["TargetUnit"]
            if not eligible(snap):
                continue
            label=f"{h}/{row['m_abil']['m_abilLink']}/{row['m_cmdFlags']}"
            matches[label]+=1
            who=identity(t,snap["m_tag"],state,owner,22)
            if not who or who[2]!=tuple(snap[d] for d in OWNER_FIELDS):
                continue
            _,name,owners=who
            if name in TYPES:
                if name in DEFENDERS and owners!=(15,15):
                    continue
                if name not in DEFENDERS and owners not in ((11,11),(12,12)):
                    continue
                check(snap["m_snapshotUnitLink"]==labels[name],"Different labelled link")
                labelled[label+"/"+name]+=1
    return dict(roster=sorted(selected.values()),matches=matches,labelled=labelled)


def inventory(path,pin):
    raw=path.read_bytes()
    check(digest(raw)==pin,"Different inventory")
    return json.loads(raw)


def measure(paths,original,extra,mobile,workers):
    files=json.loads(paths.read_bytes())
    proof={k:c for k,c in inventory(original,REPORT)["controls"].items()
           if c["group"] not in ("98785","41810")}
    more=inventory(extra,HELD_OUT)["games"]
    check(len(proof)==57 and len(more)==23 and proof.keys().isdisjoint(more),"Different cohort")
    proof.update(more)
    check(files.keys()==proof.keys() and len({c["game"] for c in proof.values()})==80,
          "Missing or duplicate controls")
    labels={n:c["link"] for n,c in inventory(mobile,MOBILE)["summary"].items()}
    jobs=[(k,files[k],c,labels) for k,c in sorted(proof.items())]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(inspect,jobs))
    counts={n:Counter() for n in ("roster","matches","labelled")}
    seen={n:Counter() for n in ("matches","labelled")}
    for row in results:
        for name,c in counts.items():
            c.update(row[name])
        for name,c in seen.items():
            c.update(row[name].keys())
    return dict(build=98858,games=len(results),inventory=REPORT,validation=HELD_OUT,
                mobile=MOBILE,with_actor=sum(bool(x["roster"]) for x in results),
                counts=counts,recordings=seen,per_game=digest(json.dumps(
                    results,sort_keys=True,separators=(",",":")).encode()),
                acceptance_proven=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","original","extra","mobile","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2),default=2)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["with_actor"],receipt["counts"]["matches"])
    print({k:v for k,v in receipt["counts"]["labelled"].items() if "Defender" in k})
