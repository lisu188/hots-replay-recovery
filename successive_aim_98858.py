"""Recover ordinary point runs following closed abilities or ending before skipped keys."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_aim_98858 import boundary, clear_history
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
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

BASE = (279675,"9cbbaf7d1114c20d37dbe1eefae943829331df8a19fd92c00793a4c53830fc04")
INDEX = (441104,"638e7ed74e1af17c33fea9087caf82478c7215e5a9994c0d252ce28e8c6eb67e")
CONTROL = "c7eeff35886fa89bc5349c5c49b419cb77d6d3ce586db2967b0d10c2abb357ea"


def calibration(data):
    result = {}
    for family,bounds in (("held_close",(1,2)),("after_tap",(2,))):
        for bound in bounds:
            total = Counter()
            for gap in range(4):
                counts = Counter()
                for group in data["summary"].values():
                    counts.update(group.get(f"{family}_{gap}_{bound}",{}))
                check(counts["points"] and counts["checked_close"] > counts["absent_close"]
                      and not any(counts[k] for k in ("absent_point","wrong_point","wrong_close","reported_in_gap")),
                      "Unsupported control")
                total.update(counts)
            result[f"{family}_{bound}"] = dict(windows=total["windows"],points=total["points"],
                closes=total["checked_close"]-total["absent_close"],prior_close_errors=total["wrong_prior_close"])
    return result


def prefix(items,j,uses,high):
    if not j:
        return None
    h = j-1
    prev = items[h][1]
    if prev.get("m_state") == 0:
        if j < 3 or prev["m_sequence"] is not None:
            return None
        h -= 1
        e = items[h][1]
        k = items[j][1]["m_sequence"]-1
        if (e["_eventid"] != 27 or e["m_sequence"] != k or k <= high[h] or uses[k] != 1
                or e["m_cmdFlags"] != 0x100100 or e["m_abil"] is None or e["m_data"] != {"None":None}
                or e["m_otherUnit"] is not None or e["m_unitGroup"] is not None):
            return None
        label = "held_close"
    else:
        h = j
        label = "after_tap"
    if not clear_history(items,h):
        return None
    start = h-1
    while items[start][1].get("m_state") != 0:
        _,r = items[start]
        if r["_eventid"] == 103 and (label == "held_close" or uses[r["m_sequence"]] != 2
                                      or r["m_sequence"] <= high[start-1]):
            return None
        start -= 1
    return start,label


def windows_for_user(items,parent):
    high,uses,tracks = [0],Counter(),defaultdict(list)
    for n,r in items:
        key = r.get("m_sequence") if r["_eventid"] in FAMILY else None
        if key:
            uses[key] += 1
        high.append(max(high[-1],key or 0))
        if n in parent and parent[n]["_eventid"] in FAMILY:
            tracks[parent[n]["m_sequence"]].append(n)
    for j,(i,r) in enumerate(items):
        if (i not in parent or r["_eventid"] != 27 or descriptor(r) != LEGACY or set(r["m_data"]) != {"TargetPoint"}):
            continue
        key = r["m_sequence"]
        if not key or key <= high[j] or uses[key] != 1:
            continue
        left = prefix(items,j,uses,high)
        if left is None:
            continue
        start,label = left
        c = j+1
        while c < len(items) and items[c][1]["_eventid"] == 104 and items[c][1]["m_sequence"] is None:
            c += 1
        if c == j+1 or c+1 >= len(items):
            continue
        z,close = items[c]
        if close.get("m_state") != 0 or close["m_sequence"] is not None or z in parent:
            continue
        q = items[c+1][1].get("m_sequence")
        if not q or q-key not in (1,2) or (q == key+1 and label == "after_tap"):
            continue
        if any(uses[k] or tracks[k] for k in range(key+1,q)):
            continue
        end = boundary(items,c,uses,q-1)
        if end is None:
            continue
        b,after = items[end]
        if after["_eventid"] == 27:
            if tracks[q] and tracks[q][0] != b:
                continue
            check(b not in parent or parent[b]["m_sequence"] == q,"Different following order")
        elif tracks[q]:
            continue
        updates = [idx for idx,_ in items[j+1:c]]
        missing = [idx for idx in updates if idx not in parent]
        if tracks[key] != [i]+[idx for idx in updates if idx in parent]:
            continue
        check(parent[i] == dict(r,m_cmdFlags=0x80108,m_vector=None),"Different point origin")
        for idx,event in items[j+1:c]:
            check(idx not in parent or parent[idx] == dict(event,m_sequence=key),"Changed prior update")
        yield items[start:end+1],items[j:c+1],[i,z,b,key,q,updates,missing],label


def project(source,gate,wells,intervals,parent_dir,controls,output):
    evidence = calibration(report_file(controls,CONTROL))
    pinned(source,635140,SOURCE)
    geometry = verify_map(gate,wells)
    planes = terrain(gate),terrain(wells)
    old,raw,users,_,conflicts = windows(source,intervals)
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,primary = timeline(tr),recorded_histories(tr)
    p = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,p)
    histories,frames = history(old,raw)
    selected,links,gaps,offsets = {},[],[],[]
    counts,actors = Counter(),Counter()
    for u,items in histories.items():
        choices = {i:tag for i,_,tag,_ in selected_orders(items)}
        for window,body,link,label in windows_for_user(items,parent):
            i,z,b,key,q,updates,missing = link
            tag = choices[i]
            if tag not in primary:
                continue
            name = actor(body,{(tag[0]<<18)|tag[1]},users[u],states,conflicts)
            check(primary[tag][:2] == (users[u],name.encode("ascii")),"Primary owner")
            actors[name] += 1
            order = body[0][1]
            counts["skipped_keys"] += q-key-1
            counts[f"{label}_delta_{q-key}"] += 1
            counts[label] += 1
            counts["existing_points"] += len(updates)-len(missing)
            counts["next_order" if window[-1][1]["_eventid"] == 27 else "next_activation"] += 1
            counts["state_one_pairs"] += sum(r.get("m_state") == 1 for _,r in window)
            points = [order["m_data"]["TargetPoint"]]+[r["m_target"] for _,r in body[1:] if r["_eventid"] == 104]
            verify_points(points,planes,gaps,offsets)
            for n,r in window:
                prev,frame = frames[n]
                check(encode_physical(old,r,prev) == frame,"Source frame")
            for n,r in body[1:]:
                if n in parent:
                    continue
                check(n not in selected,"Overlapping intervals")
                selected[n] = dict(r,m_sequence=key)
            links.append(link)
    check(len(links) == 31 and len(selected) == 59 and counts["existing_points"] == 30,"Coverage")
    rows = [selected[n] for n in sorted(selected)]
    index = [[n,selected[n]["_gameloop"],selected[n]["_eventid"]] for n in sorted(selected)]
    wire = encode_game_events(rows,p)
    native = delta_rows(rows,p)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in p.decode_replay_game_events(wire)] == rows,"Target wire")
    ledger,anchors = [json.dumps(a,separators=(",",":")).encode() for a in (index,sorted(links))]
    result = dict(source=SOURCE,baseline=len(parent),geometry=geometry,calibration=evidence,
                  windows=counts,actors=actors,updates=sum(r["_eventid"] == 104 for r in rows),
                  closes=sum(r["_eventid"] == 103 for r in rows),rows=len(rows),
                  minimum_xy_squared=min(gaps),aim_minus_ground=[min(offsets),max(offsets)],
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
    for name in ("source","gate","wells","intervals","parent_dir","controls","output"):
        cli.add_argument(name,type=Path)
    print(project(**vars(cli.parse_args()))["wire_sha256"])
