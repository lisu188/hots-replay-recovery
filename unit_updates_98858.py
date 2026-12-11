"""Reconstruct source-bound unit target updates on the historical-layout 98858 well map."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bounded_point_sequences_98858 import delta_rows, summarize
from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from encoders import encode_game_events
from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from target_clicks_98858 import map_binding
from unit_update_refs_98858 import HISTORICAL, cohorts, issue_class, scan
from unit_issues_98785 import (
    OWNER_FIELDS, allowed, at, building_geometry, components, gather, hero_geometry,
    lifetime_ends, pack, parse_objects, source_curve, terrain, town_lifetimes,
)

def json_report(path, size, expected):
    raw=path.read_bytes().replace(b"\r\n",b"\n")
    check(len(raw)==size and digest(raw)==expected,"Different replay or catalog measurement")
    return json.loads(raw)


def geometry(source, gate, wells, curve, catalogs):
    p,tr,states,owners,_,peers,old_links,old_reverse,selections,_ = gather(source,SOURCE,635140,41810)
    files = catalog_files(catalogs)
    lib = files[LIBS+"/mapmechanicslib.galaxy"]
    curves = timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    binding = map_binding(gate,wells,lib,curve,curves)
    with closing(MPQArchive(gate)) as a, closing(MPQArchive(wells)) as b:
        check(read_member(a,"t3SyncHeightMap")==read_member(b,"t3SyncHeightMap"), "Candidate terrain differs")
        kinds = {u.unit_type for u in parse_objects(read_member(a,"Objects")) if allowed(u.unit_type)}
    fixed = building_geometry(source,41810,p,gate,lib,tr,kinds)
    ends = lifetime_ends(tr,fixed)
    heroes,cut = hero_geometry(source,41810,p,gate,lib,tr,source_curve(curve))
    town_lifetimes(fixed,tr,ends,cut)
    return binding,(owners,peers,old_links,old_reverse,selections,fixed,ends,heroes,cut,terrain(wells))


def reconstruct(r, geo, links, witnesses):
    owners,peers,old_links,old_reverse,selections,fixed,ends,heroes,cut,plane = geo
    src = r["m_target"]
    key = components(src["m_tag"],18)
    tick,user = r["_gameloop"],r["_userid"]["m_userId"]
    if tick > cut:
        return "after_core",None
    if key in fixed and 0 < tick < ends.get(key,cut+1):
        name,xyz,owner = fixed[key]
        role = "structure"
    elif key in heroes:
        name,owner,independent,original = heroes[key]
        life = at(independent,tick)
        if not life or life!=at(original,tick) or life[0]>=tick or not life[1]:
            return "historical_hero_life",None
        other = {q for uid,points in peers[key,tick].items() if uid!=user for q in points}
        if len(other)!=1:
            return "same_loop_independent_hero_position",None
        xyz, = other
        x,y,z = xyz
        if not (0 <= x < (plane.width-1)*4096 and 0 <= y < (plane.height-1)*4096) or plane.sample(x,y)!=(z,0):
            return "hero_terrain",None
        role = "hero"
    else:
        return "missing_live_placement_or_primary_hero",None
    if name not in links:
        return "unconfirmed_catalog_link",None
    if not witnesses[name]["current_labelled_updates"] or (role=="structure" and not witnesses[name]["stock_grounded_updates"]):
        return "no_native_update_for_exact_target_role",None
    old = old_links[name]
    if len(old)!=1 or (role=="hero" and selections[name]!=old):
        return "historical_label",None
    label, = old
    aliases = old_reverse[label]-{name}
    if aliases and not(name.startswith("TownCannonTower") and aliases=={"TownCannonTowerDead"}):
        return "historical_type_alias",None
    live,reason = owners.lookup(src["m_tag"],tick,18)
    if live!=owner or reason not in ("alive","revived"):
        return "ownership",None
    snap=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*key,22),m_snapshotUnitLink=links[name],
              **dict(zip(OWNER_FIELDS,owner)),m_snapshotPoint=dict(zip("xyz",xyz)))
    if src!={**snap,"m_tag":pack(*key,18),"m_snapshotUnitLink":label}:
        return "source_snapshot_differs",None
    return name,snap


def project(a):
    groups=cohorts(a.cohort)
    refs=json_report(a.refs,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
    history=json_report(a.history,7994,"d29098900121fdbfc9a2ac5caa77960423f188e8b136d980ce4b1bb73504e1e8")
    check(len(refs)==31 and {r["sha256"] for r in refs}==set.union(*groups)
          and all(r["build"]==(98785 if r["sha256"] in groups[0] else BUILD) for r in refs),
          "Different current controls")
    check(len(history)==4 and {r["sha256"] for r in history}==set(HISTORICAL)
          and all(r["build"]==41810 for r in history),"Different historical controls")
    origin,proposals=scan((a.source,SOURCE,41810,None))
    policy={}
    for label in sorted(origin["scores"]):
        groups_scored=[summarize([r for r in refs if r["sha256"] in keys],label) for keys in groups]
        h=summarize([origin,*history],label)
        accepted=(not h["differences"] and all(g["witnesses"]>=2 and not g["absent"] and not g["differences"]
                                              for g in groups_scored))
        policy[label]=dict(accepted=accepted,historical=h,controls=groups_scored)
    supported={k for k,v in policy.items() if v["accepted"]}
    links={name:v["type_link"] for name,v in json_report(a.issue_report,10382,
           "171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")["confirmed_source_snapshot_types"].items()}
    fort=json_report(a.fort_report,4365,"4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")
    links["TownTownHallL2"]=fort["label"]
    witnesses={}
    for name,lbl in links.items():
        role=[name,lbl,111,0]
        cur=[r for r in refs if r["build"]==BUILD]
        counts=[sum(n for k,n in r["snapshots"] if k==role) for r in cur]
        witnesses[name]=dict(current_labelled_updates=sum(counts),current_recordings=sum(bool(n) for n in counts),
            stock_grounded_updates=sum(n for r in cur for k,n in r["geometries"] if k==role))
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    p=target_protocol()
    base=pinned(a.baseline/"game-inputs.private.bin",193580,"ad45d47b9a974a11621ba894ff0f3195414f574df4c6be1caa0e21899bde67fc")
    ledger=pinned(a.baseline/"ordinals.private.json",351228,"fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb")
    parent={i:r for (i,t,k),r in zip(json.loads(ledger),p.decode_replay_game_events(base),strict=True)
            if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(parent)==21338,"Parent ordinal mismatch")
    admitted,detail,withheld={},[],Counter()
    rows_by_rule=Counter()
    for i,(r,issuer,seq,labels,direct,_,source_frame) in sorted(proposals.items()):
        qualified=sorted(supported.intersection(labels))
        if not qualified:
            withheld["unsupported_sequence_pattern"]+=1
            continue
        if issuer not in parent:
            withheld["missing_projected_issue"]+=1
            continue
        cmd=parent[issuer]
        check(issuer<i and cmd["_eventid"]==27 and cmd["m_sequence"]==seq and cmd["_userid"]==r["_userid"]
              and all(q.startswith(issue_class(cmd)+"/") for q in qualified),"Wrong projected issuer")
        check(r["m_sequence"] in (None,seq),"Historical update contradicts reference")
        name,snap=reconstruct(r,geo,links,witnesses)
        if snap is None:
            withheld[name]+=1
            continue
        check(i not in parent,"105 already present")
        row={**strip(r),"m_target":snap,"m_sequence":seq}
        admitted[i]=row
        rows_by_rule.update(qualified)
        detail.append(dict(ordinal=i,issuer=issuer,unit=name,sequence_rules=qualified,source_enclosing_sha256=source_frame))
    source_total=sum(origin["optional"].values())
    withheld["outside_tracked_command_window"]=source_total-len(proposals)
    check(source_total==10851 and len(admitted)+withheld.total()==source_total,"Incomplete source partition")
    rows=list(admitted.values())
    wire=encode_game_events(rows,p)
    native=delta_rows(rows,p)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Target codecs differ")
    index=json.dumps([[i,r["_gameloop"],105] for i,r in admitted.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issuer-links.private.json").write_bytes(json.dumps(detail,separators=(",",":")).encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    current=[r for r in refs if r["build"]==BUILD]
    return dict(build=BUILD,root=ROOT,source=SOURCE,map=binding,baseline_ordinals=len(parent),cohorts=[sorted(g) for g in groups],
      historical_controls=sorted(HISTORICAL),historical_optional=origin["optional"],native_optional=sum(
          (Counter(r["optional"]) for r in current),Counter()),source_explicit_with_unique_earlier_issuer_in_window=sum(
          d is not None for r,i,s,l,d,k,h in proposals.values()),rule_results=policy,snapshot_witnesses=witnesses,
      source_105=source_total,added=len(rows),withheld=withheld,added_by_type=Counter(d["unit"] for d in detail),
      added_rule_witnesses=rows_by_rule,wire_bytes=len(wire),wire_sha256=digest(wire),ordinal_bytes=len(index),
      ordinal_sha256=digest(index),verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","gate","wells","curve","catalogs","baseline","issue_report","fort_report","cohort","refs","history"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    args=cli.parse_args()
    args.report.write_bytes((json.dumps(project(args),indent=2)+"\n").encode())
