"""Extend the 2,195 detached targets with physically issued primary-hero snapshots."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from fractional_unit_orders_98858 import FIELDS, INDEX
from hero_snapshot_orders_98858 import BRIGHTWING, living, references, unchanged_position, wing_link
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_issues_98785 import identity
from unit_target_fields_98858 import TargetField, compact
from unit_updates_98858 import geometry, json_report

BASE=(271064,"8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
TABLE=(431912,"57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")
PRIOR="d6b2fc41ff856c1439ad900d6e79771ce618711909e3e74cc85c96b401462bad"
FRAMED=(61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")


def evidence(proofs,links):
    current=[r for r in proofs if r["build"]==98858]
    check(len(current)==len({r["sha256"] for r in current})==17,"Control inventory")
    by_name={}
    for name,link in sorted(links):
        hits=[]
        for r in current:
            count=0
            for (kind,label,flags,timer),n in r["snapshots"]:
                if not n:
                    continue
                check((kind==name)==(label==link),"Update link alias")
                if kind==name and (flags,timer)==(111,0):
                    count+=n
            hits.append(count)
        check(sum(hits)>0 and name not in by_name,"No unique current update witness")
        by_name[name]=dict(link=link,updates=sum(hits),replays=sum(n>0 for n in hits))
    return by_name


def prior_records(folder):
    raw=(folder/"report.json").read_bytes()
    check(digest(raw)==PRIOR,"Wrong prior report")
    wire=pinned(folder/"unit-targets.private.bin",*FIELDS)
    index=pinned(folder/"unit-targets.private.jsonl",*INDEX)
    rows={}
    pos=0
    for r in map(json.loads,index.splitlines()):
        n=r["ordinal"]
        stop=pos+(r["bits"]+7)//8
        check(n not in rows and pos==r["offset"] and stop<=len(wire),"Bad prior target span")
        rows[n]=(r,wire[pos:stop])
        pos=stop
    check(pos==len(wire) and len(rows)==2195,"Prior count")
    return rows


def candidate(row,geo,states,conflicts,links,good,bad):
    src=row["m_target"]
    t=row["_gameloop"]
    u=row["_userid"]["m_userId"]
    owners,peers,_,_,_,_,_,heroes,cut,_=geo
    if not 0<t<cut:
        return "outside_match",None
    obj=identity(t,src["m_tag"],states,owners,18)
    if not obj or obj[0] not in heroes:
        return "no_live_primary",None
    tag,name,pair=obj
    if not living(tag,pair[0],t,states,heroes,conflicts):
        return "life_or_revival",None
    observations=peers[tag,t]
    if not unchanged_position(observations,src):
        return "different_same_tick_position",None
    snap=resolve(dict(row,m_data={"TargetUnit":src}),obj,geo,links,good,bad,brightwing=name==BRIGHTWING)
    if snap is None:
        return "type_owner_or_height",None
    check(snap["m_snapshotPoint"]==src["m_snapshotPoint"],"Moved snapshot")
    return name,(snap,any(v!=u for v in observations))


def project(a):
    pinned(a.source,635140,SOURCE)
    field=TargetField()
    parent=read_parent(a.parent,BASE,TABLE,field.p)
    previous=prior_records(a.prior)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    links,good,bad=references(a.observations,binding)
    links.update(wing_link(a.observations,a.observations/"brightwing-altitude-98858.json",parent))
    proof=evidence(json_report(a.framed,*FRAMED),links)
    old,raw,_,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source member")
    with closing(MPQArchive(a.source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    complete={n:r["m_target"] for n,r in parent.items() if r["_eventid"]==105}
    counts,added,held,sequence,peers=Counter(),Counter(),Counter(),Counter(),Counter()
    payload,index=bytearray(),bytearray()
    seen=set()
    conflicts_in_prior=[]
    for i,(r,before,frame) in enumerate(iter_frames(old,raw)):
        if r["_eventid"]!=105:
            continue
        if i in previous:
            prior,data=previous[i]
            name,bits=prior["unit"],prior["bits"]
            check(prior["source_frame_sha256"]==digest(frame),"Different prior source frame")
            entry=dict(prior,offset=len(payload),parent_has_complete_input=i in complete)
            if name.startswith("Hero"):
                src=r["m_target"]
                tag=divmod(src["m_tag"],1<<18)
                if not unchanged_position(geo[1][tag,r["_gameloop"]],src):
                    check(i not in complete,"Contradictory position in complete input")
                    conflicts_in_prior.append(i)
            if i in complete:
                check(field.encode(complete[i])[:2]==(data,bits),"Parent target mismatch")
        else:
            name,result=candidate(r,geo,states,conflicts,links,good,bad)
            if result is None:
                held[name]+=1
                continue
            check(i not in parent,"Unexpected overlap with complete input")
            snap,peer=result
            check(encode_physical(old,r,before)==frame,"Different original field frame")
            data,bits,_=field.encode(snap)
            check(bits==154 and len(data)==20,"Unexpected unit field")
            entry=dict(ordinal=i,loop=r["_gameloop"],user=r["_userid"]["m_userId"],
                       source_frame_sha256=digest(frame),unit=name,offset=len(payload),bits=bits,
                       parent_has_complete_input=False,peer_confirmed=peer)
            added[name]+=1
            if peer:
                peers[name]+=1
            sequence["absent" if r["m_sequence"] is None else "present"]+=1
        counts[name]+=1
        index.extend(compact(entry)+b"\n")
        payload.extend(data)
        seen.add(i)
    check(len(complete)==27 and set(complete)<=set(previous)<=seen,"Prior coverage")
    check(counts.total()==len(seen)==2195+added.total() and len(seen)+held.total()==10851,"Coverage")
    check(len(conflicts_in_prior)==18,"Unexpected prior position exclusions")
    report=dict(build=98858,root=ROOT,source=SOURCE,source_updates=10851,target_fields=len(seen),
                parent_complete=len(complete),outside_parent=len(seen)-len(complete),complete_inputs_added=0,
                admitted=counts,withheld=held,controls=proof,baseline_wire=BASE[1],prior_receipt=PRIOR,
                prior_position_conflicts=conflicts_in_prior,
                added=added,peer_confirmed=peers,added_sequences=sequence,wire_bytes=len(payload),
                wire_sha256=digest(payload),index_sha256=digest(index),positions_simulated=False)
    check(not a.output.exists(),"Existing output")
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"fields"
        stage.mkdir()
        (stage/"unit-targets.private.bin").write_bytes(payload)
        (stage/"unit-targets.private.jsonl").write_bytes(index)
        (stage/"report.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","observations","intervals","framed","parent","prior","output"):
        cli.add_argument(key,type=Path)
    result=project(cli.parse_args())
    print({k:result[k] for k in ("added","peer_confirmed","withheld","target_fields","added_sequences","wire_sha256","index_sha256")})
