"""Identify defender, lane and soldier target links in five labelled Dragon Shire recordings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from bounded_aim_controls_98858 import check_boundary
from camp_owner_wire import STOCK
from closed_point_controls_98858 import table
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from literal_inputs_98785 import check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from order_exposure_98858 import target
from paired_unit_links_98858 import eligible
from repair_r8_command_sequences import encode_physical
from single_prefix_98858 import REPORT
from slam_height_controls_98858 import heights
from unit_issues_98785 import identity, terrain


DEFENDERS=("MercDefenderMeleeKnight","MercDefenderRangedMage","MercDefenderSiegeGiant")
LANERS=tuple(n.replace("Defender","Laner") for n in DEFENDERS)
TYPES=DEFENDERS+LANERS+("WizardMinion","FootmanMinion","RangedMinion","CatapultMinion")


def mode(row):
    if row["_eventid"]==105:
        return "update"
    flags=row["m_cmdFlags"]
    if any(row[k] is not None for k in ("m_vector","m_otherUnit","m_unitGroup")):
        return "other"
    a=row["m_abil"]
    if not a:
        return f"implicit/{flags}"
    if a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None:
        return f"ability/{a['m_abilLink']}/{flags}"
    return "other"


def grounded(plane,snap):
    x,y,z=(snap["m_snapshotPoint"][c] for c in "xyz")
    if not 0<=x<(plane.width-1)*4096 or not 0<=y<(plane.height-1)*4096:
        return "outside"
    try:
        value,_,_,remainder=heights(plane,x,y)
    except ValueError as exc:
        if str(exc)!="Unverified sign of terrain height":
            raise
        return "unverified_sign"
    if value!=z:
        return "different_height"
    return "fractional" if remainder else "exact"


def identify(path,k,frames,case,plane):
    pinned(path,EXPECTED[k],k)
    p=target_protocol()
    meta,users,index=table(frames/(k+".private.z"))
    check(meta["build"]==98858 and meta["replay"]==k and index==case["index"],"Frame inventory")
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        details=p.decode_replay_details(read_member(arc,"replay.details"))
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(98858,)*3
              and head["m_ngdpRootKey"]["m_data"].hex()==ROOT
              and details["m_cacheHandles"][-1][8:].hex()==STOCK,"Different game or map")
        raw=read_member(arc,"replay.game.events")
        tracker=read_member(arc,"replay.tracker.events")
    check(digest(raw)==meta["game"]==case["game"],"Different input data")
    events=list(p.decode_replay_tracker_events(tracker))
    state=timeline(events)
    owner=OwnerHistory(events)
    markers=defaultdict(set)
    signatures=defaultdict(Counter)
    current=defaultdict(Counter)
    samples=defaultdict(Counter)
    for uid,records in users.items():
        u=int(uid)
        for rec in records:
            i,t,kind,key,flags,_,offset,size,prior=rec
            if kind==27 and flags is None:
                row=check_boundary(raw,rec,u,p)
                snap=row["m_data"].get("TargetUnit")
                if not snap:
                    continue
                row["_gameloop"]=t
            elif kind==105:
                x=target(raw,rec,u)
                check(x[0]=="U","Expected unit reference")
                row,=p.decode_replay_game_events(raw[offset:offset+size])
                snap=row["m_target"]
                check((row["_eventid"],row["_userid"]["m_userId"],row["_gameloop"],row["m_sequence"])==
                      (105,u,t-prior,key) and x[1]==tuple(snap["m_snapshotPoint"][d] for d in "xyz")
                      and x[2]==tuple(snap[d] for d in ("m_targetUnitFlags","m_timer","m_tag",
                              "m_snapshotUnitLink",*OWNER_FIELDS)),"Physical update discrepancy")
                row["_gameloop"]=t
            else:
                continue
            who=identity(t,snap["m_tag"],state,owner,22)
            if not who or who[2]!=tuple(snap[d] for d in OWNER_FIELDS):
                continue
            _,name,owners=who
            link=snap["m_snapshotUnitLink"]
            markers[name].add(link)
            if name not in TYPES or not eligible(snap):
                continue
            if name in DEFENDERS and owners!=(15,15):
                continue
            if name not in DEFENDERS and owners not in ((11,11),(12,12)):
                continue
            check(encode_physical(p,row,prior)==raw[offset:offset+size],"Changed original order or update")
            label=mode(row)
            current[name][label]+=1
            status=grounded(plane,snap)
            samples[name][status]+=1
            if status in ("exact","fractional"):
                signatures[name][label]+=1
    return dict(game=meta["game"],tracker=digest(tracker),grounded=dict(signatures),samples=dict(samples),
                labelled=dict(current)),markers


def unique(seen):
    decided={}
    for name in TYPES:
        links=seen.get(name,set())
        if len(links)!=1:
            continue
        link,=links
        if {n for n,labels in seen.items() if link in labels}=={name}:
            decided[name]=link
    return decided


def score(paths,inventory,frames,stock):
    files=json.loads(paths.read_bytes())
    raw=inventory.read_bytes()
    check(digest(raw)==REPORT,"Different reference manifest")
    manifest=json.loads(raw)["controls"]
    pinned(stock,2228175,STOCK)
    plane=terrain(stock)
    evidence={}
    seen=defaultdict(set)
    for key in sorted(EXPECTED):
        evidence[key],index=identify(Path(files[key]),key,frames,manifest[key],plane)
        for name,ids in index.items():
            seen[name].update(ids)
        print(key[:8],flush=True)
    links=unique(seen)
    check(len({r["game"] for r in evidence.values()})==len(evidence)==5,"Repeated control")
    total={}
    for n in links:
        cases=[q["grounded"].get(n,{}) for q in evidence.values()]
        total[n]=dict(link=links[n],grounded=sum(sum(q.values()) for q in cases),
                      recordings=sum(bool(q) for q in cases),
                      updates=sum(q.get("update",0) for q in cases))
    return dict(build=98858,stock=STOCK,inventory=REPORT,summary=total,controls=evidence,
                slot_allocation_verified=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","inventory","frames","stock","output"):
        cli.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=score(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["summary"])
