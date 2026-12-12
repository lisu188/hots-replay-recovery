"""Rebuild uninterrupted aim updates after two loops of separation from a non-hold issue."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_aim_98858 import boundary, clear_history
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor, receipt
from encoders import encode_game_events
from fractional_slam_98858 import report_file
from hero_camera_lifetimes import recorded_histories
from hero_snapshot_orders_98858 import selected_orders
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, history
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical
from snapshot_wire import terrain
from spaced_points_98858 import actor, verify_points

BASE = (275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX = (436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")
CALIBRATION = "3e7eab306fbeb65e799535c5775a0f845308f1338a9762ead3c5f1dbb4cba46f"
DESCRIPTORS = "b98c5e928bfb8e229e422c534bc8680d8680affec4d8612953dcedfae0bb8cf3"


def evidence(data):
    support = {}
    for form in ("P","U"):
        counts = Counter()
        for group in data["summary"].values():
            for name in ("clear_"+form+"_same","clear_"+form+"_later"):
                counts.update(group.get(name,{}))
        check(counts["windows"] and counts["points"] and counts["windows"] > counts["absent_close"]
              and not (counts["wrong_close"] or counts["wrong_point"] or counts["absent_point"]),
              "Missing or conflicting calibration")
        support[form] = dict(points=counts["points"],closes=counts["windows"]-counts["absent_close"])
        if form == "P":
            check(counts["repeated_26"] and counts["repeated_387"], "Missing repeated spell evidence")
    return support


def prefix(rows,j,uses,high):
    if (not j or rows[j][1]["_gameloop"]-rows[j-1][1]["_gameloop"] != 2
            or rows[j-1][1].get("m_state") == 0 or not clear_history(rows,j)):
        return None
    start = j-1
    while rows[start][1].get("m_state") != 0:
        start -= 1
    pairs = 0
    for pos in range(start+1,j):
        _,r = rows[pos]
        if r["_eventid"] == 27:
            explicit = r
        elif r["_eventid"] == 103:
            key = r["m_sequence"]
            if (explicit["m_cmdFlags"] != 256 or explicit["m_abil"]["m_abilLink"] not in (31,572)
                    or uses[key] != 2 or key <= high[pos-1]):
                return None
            pairs += 1
    return start,pairs


def eligible(rows,parent):
    high,uses,tracks = [0],Counter(),defaultdict(list)
    for i,r in rows:
        key = r.get("m_sequence") if r["_eventid"] in FAMILY else None
        high.append(max(high[-1],key or 0))
        if key:
            uses[key] += 1
        if i in parent and parent[i]["_eventid"] in FAMILY:
            tracks[parent[i]["m_sequence"]].append(i)
    for j,(i,r) in enumerate(rows):
        if i not in parent or r["_eventid"] != 27 or descriptor(r) != LEGACY:
            continue
        key = r["m_sequence"]
        if not key or key <= high[j] or uses[key] != 1 or tracks[key] != [i]:
            continue
        left = prefix(rows,j,uses,high)
        if left is None:
            continue
        start,pairs = left
        form = next(iter(r["m_data"]))
        if form not in ("TargetPoint","TargetUnit") or (form == "TargetUnit" and pairs):
            continue
        c = j+1
        while c < len(rows) and rows[c][1]["_eventid"] == 104 and rows[c][1]["m_sequence"] is None:
            c += 1
        if c == j+1 or c >= len(rows):
            continue
        z,close = rows[c]
        if (close.get("m_state") != 0 or close["m_sequence"] is not None
                or any(n in parent for n,_ in rows[j+1:c+1])):
            continue
        end = boundary(rows,c,uses,key)
        if end is None:
            continue
        b,following = rows[end]
        if following["_eventid"] == 27:
            if tracks[key+1] and tracks[key+1][0] != b:
                continue
            check(b not in parent or parent[b]["m_sequence"] == key+1,"Different next key")
        elif tracks[key+1]:
            continue
        updates = [n for n,_ in rows[j+1:c]]
        yield rows[start:end+1],rows[j:c+1],[i,z,b,key,key+1,updates,updates],pairs


def origin(order,mapped):
    data = order["m_data"]
    if "TargetPoint" in data:
        point = data["TargetPoint"]
    else:
        snap = data["TargetUnit"]
        idx,gen = divmod(snap["m_tag"],1<<18)
        point = snap["m_snapshotPoint"]
        check((snap["m_snapshotUnitLink"],snap["m_targetUnitFlags"],snap["m_timer"]) == (64,111,0),
              "Different initial unit")
        data = {"TargetUnit":dict(snap,m_snapshotUnitLink=470,m_tag=(idx<<22)|gen)}
    check(mapped == dict(order,m_vector=None,m_data=data,m_cmdFlags=0x80108),"Unconfirmed projected issuer")
    return point


def project(source,gate,wells,intervals,parent_dir,calibration,output):
    support = evidence(report_file(calibration,CALIBRATION))
    legacy = receipt("command-descriptor-history-98858.json",DESCRIPTORS)["TEN"]
    check(legacy["state_1_prior_0x100"] == 1030 and not legacy.get("wrong_state_from_physical_prior"),
          "Different historical state evidence")
    pinned(source,635140,SOURCE)
    geometry = verify_map(gate,wells)
    planes = terrain(gate),terrain(wells)
    p,raw,users,_,conflicts = windows(source,intervals)
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(source)) as arc:
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,primary = timeline(tracker),recorded_histories(tracker)
    target = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,target)
    histories,frames = history(p,raw)
    chosen,links,gaps,offsets = {},[],[],[]
    counts,actors = Counter(),Counter()
    for u,items in histories.items():
        selected = {i:tag for i,_,tag,_ in selected_orders(items)}
        for window,body,link,pairs in eligible(items,parent):
            i,z,b,key,q,updates,_ = link
            tag = selected[i]
            check(tag in primary and primary[tag][0] == users[u],"Wrong primary caster")
            who = actor(body,{(tag[0]<<18)|tag[1]},users[u],states,conflicts)
            check(who == primary[tag][1].decode("ascii"),"Changed caster")
            actors[who] += 1
            order = body[0][1]
            form = next(iter(order["m_data"]))
            counts[form] += 1
            counts["with_state_one"] += int(bool(pairs))
            counts["state_one_pairs"] += pairs
            counts["next_order" if window[-1][1]["_eventid"] == 27 else "next_activation"] += 1
            pts = [origin(order,parent[i])]+[event["m_target"] for _,event in body[1:-1]]
            verify_points(pts,planes,gaps,offsets)
            for n,event in window:
                prev,frame = frames[n]
                check(encode_physical(p,event,prev) == frame,"Source frame")
            for n,event in body[1:]:
                check(n not in chosen and n not in parent,"Overlap")
                chosen[n] = dict(event,m_sequence=key)
            links.append(link)
    check(len(links) == 22 and len(chosen) == 53 and len(gaps) == 31,"Window count")
    rows = [chosen[i] for i in sorted(chosen)]
    index = [[i,chosen[i]["_gameloop"],chosen[i]["_eventid"]] for i in sorted(chosen)]
    wire = encode_game_events(rows,target)
    native = delta_rows(rows,target)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in target.decode_replay_game_events(wire)] == rows,"Projection")
    ledger,anchors = [json.dumps(x,separators=(",",":")).encode() for x in (index,sorted(links))]
    result = dict(source=SOURCE,baseline=len(parent),geometry=geometry,actors=actors,windows=counts,
                  calibration=support,rows=len(rows),updates=len(gaps),closes=len(links),minimum_xy_squared=min(gaps),
                  aim_minus_ground=[min(offsets),max(offsets)],aim_equal_ground=offsets.count(0),
                  wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                  anchors_sha256=digest(anchors),sync_added=0,playback_verified=False)
    output.mkdir()
    (output/"game-inputs.private.bin").write_bytes(wire)
    (output/"ordinals.private.json").write_bytes(ledger)
    (output/"issue-anchors.private.json").write_bytes(anchors)
    (output/"receipt.json").write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent_dir","calibration","output"):
        cli.add_argument(name,type=Path)
    print(project(**vars(cli.parse_args()))["wire_sha256"])
