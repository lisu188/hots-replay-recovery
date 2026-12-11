"""Verify physical game-ping frame bytes, tracker targets, message coordinates and cue/death timing."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events as named_encode
from literal_inputs_98785 import CURRENT, check, native_row, read_case
from mpq_reader import MPQArchive
from native_game_events import encode_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import components


def shape(row):
    return f"{row['m_option']}/{int(row['m_pingedMinimap'])}/{int(bool(row['m_unit']))}"


def paired_offsets(messages,points):
    """Only count unambiguous one-to-one pairs in the same-to-two-loop window."""
    incoming=Counter()
    targets={}
    status=Counter()
    deltas=Counter()
    for (tick,user,xy),count in messages.items():
        key=(tick,user,xy)
        neighbors=[(tick+d,user,xy) for d in range(3) if (tick+d,user,xy) in points]
        for n in neighbors:
            incoming[n]+=count
        targets[key]=neighbors
    for key,neighbors in targets.items():
        count=messages[key]
        if not neighbors:
            status["absent"]+=count
        elif len(neighbors)!=1 or points[neighbors[0]]!=1 or incoming[neighbors[0]]!=1:
            status["ambiguous"]+=count
        else:
            deltas[neighbors[0][0]-key[0]]+=1
    return dict(unique_by_game_minus_message_loop=dict(sorted(deltas.items())),unmatched=dict(status))


def measure(case,target_build=CURRENT):
    path, fingerprint, size, build = case
    proto = target_protocol() if build == target_build else load_protocol(41810)
    raw, users, dims, map_hash = read_case(path, fingerprint, size, build, proto)
    with closing(MPQArchive(path)) as arc:
        tracker = list(proto.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
        msg = list(proto.decode_replay_message_events(arc.read_file("replay.message.events")))
    msg_points = Counter((e["_gameloop"], e["_userid"]["m_userId"], tuple(e["m_point"][k] for k in ("x","y")))
                         for e in msg if e["_event"].endswith(".SPingMessage"))
    user_player = {e["m_userId"]: e["m_playerId"] for e in tracker
                   if e["_eventid"] == 9 and e["m_userId"] is not None}
    pairs = {(e["m_unitTagIndex"],e["m_unitTagRecycle"]): e["_gameloop"] for e in tracker
             if e["_eventid"] in (1,6) and "m_unitTagIndex" in e}
    deaths = defaultdict(list)
    for row in tracker:
        if row.get("m_eventName") == b"PlayerDeath":
            player, = [v["m_value"] for v in row["m_intData"] if v["m_key"] == b"PlayerID"]
            deaths[player].append(row["_gameloop"])
    shapes, tagged, cutscenes, times, points = (Counter() for _ in range(5))
    offset = previous = ping_bytes = bounds = 0
    for row in proto.decode_replay_game_events(raw):
        length, bits = divmod(row["_bits"], 8)
        check(not bits and length > 0, "Invalid source alignment")
        tick = row["_gameloop"]
        event = row["_eventid"]
        user = row["_userid"]["m_userId"]
        if event in (36,98):
            check(user in users, "Report outside playing users")
            if build == target_build:
                physical = raw[offset:offset+length]
                projected = dict(row, _gameloop=tick-previous)
                check(encode_game_events([native_row(row,previous,proto)]) == physical ==
                      named_encode([projected], proto),"Current encoders disagree with native frame")
        if event == 36:
            ping_bytes += length
            shapes[shape(row)] += 1
            xy = tuple(row["m_point"][k] for k in ("x","y"))
            bounds += int(all(0 <= x < n*4096 for x,n in zip(xy,dims)))
            points[tick,user,xy] += 1
            if row["m_unit"]:
                for shift in (18,22):
                    pair = components(row["m_unit"],shift)
                    if pair in pairs and pairs[pair] <= tick:
                        tagged[shift] += 1
        if event == 98:
            cutscenes[row["m_cutsceneId"]] += 1
            timeline = deaths[user_player[user]]
            index = bisect_right(timeline,tick)
            if index:
                times[tick-timeline[index-1]] += 1
        previous = tick
        offset += length
    check(offset == len(raw),"Unconsumed game bytes")
    return dict(sha256=fingerprint, build=build, map=map_hash, dims=dims, pings=sum(shapes.values()),
                physical_ping_bytes=ping_bytes, shape_counts=dict(sorted(shapes.items())),
                explicit=sum(v for k,v in shapes.items() if k.endswith("/1")), in_bounds=bounds,
                seen_before_ping_by_shift=dict(tagged), message_pings=sum(msg_points.values()),
                equal_message_game_loop_user_xy=sum((msg_points & points).values()),
                message_pairs=paired_offsets(msg_points,points),
                cues=sum(cutscenes.values()), handles=dict(cutscenes), deaths=sum(map(len,deaths.values())),
                early=sum(times[t] for t in range(1,4)), late=sum(times[t] for t in range(88,95)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("controls",nargs="+",type=Path,help="SHA-256 named native replays")
    p.add_argument("--jobs",type=int,default=3)
    args = p.parse_args()
    files = [(f,f.name.split(".")[0],f.stat().st_size,CURRENT) for f in args.controls]
    check(len(set(f[1] for f in files))==len(files),"Duplicate controls")
    cases = [(args.source,SOURCE,args.source.stat().st_size,41810),*sorted(files)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        result = list(pool.map(measure,cases))
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
