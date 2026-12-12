"""Verify every click during the same-generation tower type transition against map object ranks."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from audit_click_extension_98858 import BASE, INDEX, ledger, verify
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from map_startup_identity import parse_objects
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


def spans(objects,histories):
    result = {}
    for rank,obj in enumerate(objects):
        if obj.unit_type not in ("TownCannonTowerL2","TownCannonTowerL3"):
            continue
        series = histories[rank,1]
        if len(series) != 3:
            continue
        start,changed,end = series
        owner = start[2]
        if (owner in (11,12) and start == (0,obj.unit_type,owner,True)
                and changed[1:] == ("TownCannonTowerDead",owner,True)
                and end[1:] == ("TownCannonTowerDead",owner,False) and 0 < changed[0] < end[0]):
            result[(rank << 18) | 1] = (changed[0],end[0],(rank << 22) | 1)
    return result


def audit(source,wells,baseline,branch):
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    old,new = load_protocol(41810),target_protocol()
    with closing(MPQArchive(source)) as arc, closing(MPQArchive(wells)) as candidate:
        raw = read_member(arc,"replay.game.events")
        states = timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        objects = parse_objects(read_member(candidate,"Objects"))
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    ranges = spans(objects,states)
    prior = {i for i,t,k in json.loads(pinned(baseline/"ordinals.private.json",*INDEX))}
    pinned(baseline/"game-inputs.private.bin",*BASE)
    check(len(prior) == 26365, "Different parent")
    expected,ids,delays,durations = [],[],[],{}
    cursor = previous = original_bytes = 0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        t = r["_gameloop"]
        width,remain = divmod(r.pop("_bits"),8)
        check(width and not remain, "Invalid source boundary")
        if r["_eventid"] == 39 and r["m_unitTag"] in ranges:
            start,end,word = ranges[r["m_unitTag"]]
            if start < t < end:
                check(i not in prior, "Already projected")
                frame = encode_game_events([dict(r,_gameloop=t-previous)],old)
                check(frame == raw[cursor:cursor+width], "Source frame")
                original_bytes += width
                expected.append(dict(r,m_unitTag=word))
                ids.append([i,t,39])
                delays.append(t-start)
                durations[word] = end-start
        previous,cursor = t,cursor+width
    check(i+1 == 104257 and cursor == len(raw) and len(expected) == 24 and len(durations) == 4,
          "Unexpected click set")
    data = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    verify(expected,ids,data,index,new)
    rejected = []
    for name in ("generation","index","ordinal","missing"):
        changed = [dict(r) for r in expected]
        entries = [r[:] for r in ids]
        if name == "ordinal":
            entries[0][0] += 1
        elif name == "missing":
            changed.pop()
        else:
            changed[0]["m_unitTag"] ^= 1 if name == "generation" else (1 << 22)
        try:
            verify(expected,ids,encode_game_events(changed,new),ledger(entries),new)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted modified "+name)
    return dict(baseline=len(prior),source=SOURCE,added=len(ids),original_frame_bytes=original_bytes,
                type_change_to_retirement_loops=sorted(durations.values()),
                click_delay_range=[min(delays),max(delays)],wire_bytes=len(data),wire_sha256=digest(data),
                ledger_sha256=digest(index),rejected=rejected,playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","wells","baseline","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
