"""Translate explicit TEN closing frames and selected point keys before a higher activation."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from activation_boundaries_98858 import intervals
from anchored_closes_98858 import read_parent
from command_descriptor_history_98858 import descriptor
from first_sync_game import game
from historical_point_delta_98858 import distance2, RADIUS
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from opening_birth_wire import target_protocol
from paired_checkpoint_98858 import compact, encode
from paired_point_starts_98858 import FAMILY, LEGACY, MODERN, history
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical
from talent_inverse_98858 import read_report

PARENT = (282459,"6d849b0647cd9a7bc85fb42ac733724aca2f92e29256160d5d98b8b3681c7f02")
INDEX = (444902,"6c7b58ad13adbff80a0d8343d7c355afd7c9017ab98b2ee7f6dc73cb7366ab90")
OLD = "6b6e00a97d7b0698db31a52782e980ce3bbfe23cbb0cc1cefc6686fc6ee10e87"
CURRENT = "08904f7112af2665cd21de0bf2fd2c870a517c863781edcda2848dc0c088d984"
MORE = "88db857d9aa6cd597b051c00e9585f0cc32710179330e4363c54611dd3c47df6"


def evidence(early,modern,additional):
    historical = read_report(early,OLD)
    controls = read_report(modern,CURRENT)
    extra = read_report(additional,MORE)
    check(len(historical["recordings"])==33 and
          all(v["one"]==v["windows"] and not v.get("more_after") for v in historical["groups"]["all"].values()),
          "Unexpected closure count")
    prior = {k for files in controls["recordings"].values() for k in files}
    check(len(prior)==71 and not prior.intersection(extra["controls"]),"Control repeated")
    counts = defaultdict(Counter)
    for part in [*controls["summary"].values(),extra["intervals"]]:
        for rel,cells in part.items():
            counts[rel].update(cells)
    check(counts["next"]["other_close"]==counts["jump"]["other_close"]==0 and
          counts["jump"]["other_update"]==0 and counts["next"]["other_update"]>0,
          "Different masked controls")
    return counts


def windows(items,parent):
    """The right-hand marker is temporal evidence only. No hidden command is created."""
    rows = [dict(e,i=i) for i,e in items]
    tracks = defaultdict(list)
    for i,e in items:
        if e["_eventid"] in FAMILY and i in parent:
            tracks[parent[i]["m_sequence"]].append(i)
    for x,pos,limit,j,role,shape,relation in intervals(rows,41810):
        if role!="issue":
            continue
        i,order = items[pos]
        boundary,later = items[j]
        body = items[pos+1:limit]
        if i not in parent or not body:
            continue
        z,close = body[-1]
        updates = body[:-1]
        if (z in parent or close.get("m_state")!=0 or close["m_sequence"] is not None or
            later["_gameloop"]<=close["_gameloop"] or
            any(e["_eventid"] not in (104,105) or e["m_sequence"] is not None for n,e in updates)):
            continue
        key = order["m_sequence"]
        if tracks[key]!=[i,*[n for n,_ in updates if n in parent]] or tracks.get(later["m_sequence"]):
            continue
        check(x==pos and descriptor(order)==LEGACY and descriptor(parent[i])==MODERN
              and order["m_sequence"]==parent[i]["m_sequence"] and parent[i]["_userid"]==order["_userid"]
              and order["_gameloop"]==parent[i]["_gameloop"] and
              order["m_data"].keys()==parent[i]["m_data"].keys(),"Changed issuing command")
        for n,r in updates:
            if n in parent:
                check(parent[n]["m_sequence"]==key and
                      all(r[k]==parent[n][k] for k in ("_eventid","_userid","_gameloop")),
                      "Conflicting existing update")
        yield items[pos:j+1],updates,z,close,boundary,shape,relation


def point_additions(order,updates,relation,parent):
    if relation!="jump" or any(e["_eventid"]!=104 for _,e in updates):
        return
    prev = order["m_data"].get("TargetPoint")
    for n,r in updates:
        if prev is not None:
            check(distance2(r["m_target"],prev)>RADIUS**2,"Short point step")
        prev = r["m_target"]
        projected = dict(r,m_sequence=order["m_sequence"])
        if n in parent:
            check(parent[n]==projected,"Existing point has a different key or target")
        else:
            yield n,projected

def project(source,baseline,gate,wells,early,modern,additional,output):
    check(not output.exists(),"Use a fresh destination")
    controls = evidence(early,modern,additional)
    verify_map(gate,wells)
    p = target_protocol()
    parent = read_parent(baseline,PARENT,INDEX,p)
    old,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source input")
    histories,frames = history(old,raw)
    anchors = []
    entries = {}
    counts,origins,boundaries = Counter(),Counter(),Counter()
    for items in histories.values():
        for window,updates,z,close,b,role,rel in windows(items,parent):
            i,order = window[0]
            key = order["m_sequence"]
            for n,event in window:
                prior,wire = frames[n]
                check(encode_physical(old,event,prior)==wire,"Different historical frame")
            points = list(point_additions(order,updates,rel,parent))
            extra = [(z,dict(close,m_sequence=key)),*points]
            for n,row in extra:
                check(n not in entries and n not in parent,"Reassigned input")
                check(encode_physical(old,dict(row,m_sequence=None),frames[n][0])==frames[n][1],
                      "Original wire mismatch")
                entries[n] = row
            anchors.append([i,z,b,key,window[-1][1]["m_sequence"],[n for n,_ in points]])
            counts[rel+"_closes"] += 1
            counts["point_updates"] += len(points)
            counts["points_missing"] += sum(n not in parent and n not in entries and e["_eventid"]==104
                                            for n,e in updates)
            counts["units_missing"] += sum(n not in parent and e["_eventid"]==105 for n,e in updates)
            counts["existing_updates"] += sum(n in parent for n,e in updates)
            origins[next(iter(order["m_data"]))] += 1
            boundaries[role] += 1
    ordered = sorted(entries)
    check(ordered and len(parent)==26861,"No additions or different parent")
    wire = encode([entries[i] for i in ordered],p)
    index = compact([[i,entries[i]["_gameloop"],entries[i]["_eventid"]] for i in ordered])
    links = compact(sorted(anchors))
    receipt = dict(build=98858,source=SOURCE,parent=PARENT[1],baseline=len(parent),rows=len(ordered),
                   counts=counts,origins=origins,boundaries=boundaries,anchors_sha256=digest(links),
                   controls=controls,wire_bytes=len(wire),wire_sha256=digest(wire),
                   ledger_bytes=len(index),ledger_sha256=digest(index),sync_added=0,playback_verified=False,
                   keys_inferred=True,state_two_translated=False,execution_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issue-anchors.private.json").write_bytes(links)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","baseline","gate","wells","early","modern","additional","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args())),sort_keys=True))
