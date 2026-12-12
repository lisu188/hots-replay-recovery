"""Reconstruct type 39 from the primary lobby tag, life model and projected selection."""
from argparse import ArgumentParser
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events

BASE = (275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX = (436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")


def ledger(rows):
    return json.dumps(rows,separators=(",",":")).encode()


def verify(expected,ids,payload,index,protocol):
    check(ledger(ids) == index, "Different click ledger")
    frames = []
    previous = 0
    for event in expected:
        tick = event["_gameloop"]
        frames.append(GameEvent(tick-previous,event["_userid"]["m_userId"],39,(event["m_unitTag"],)))
        previous = tick
    check(native_encode(frames) == payload and [f.event for f in iter_game_events(payload)] == frames,
          "Different native click data")
    check(encode_game_events(expected,protocol) == payload, "Protocol mismatch")
    for event,proposed in zip(protocol.decode_replay_game_events(payload),expected,strict=True):
        event.pop("_bits")
        check(event == proposed, "Unexpected click payload")


def audit(source,curve,intervals,baseline,branch):
    pinned(source,635140,SOURCE)
    old,new = hero.load_protocol(41810),hero.target_protocol()
    with closing(hero.MPQArchive(source)) as arc:
        raw = hero.read_member(arc,"replay.game.events")
        tracker = list(old.decode_replay_tracker_events(hero.read_member(arc,"replay.tracker.events")))
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    states = hero.timeline(tracker)
    model = hero.independent_histories(hero.lobby_predictions(source,41810),tracker,
                                       hero.source_curve(curve),19521)
    live = hero.life_test(intervals,model,states,hero.OwnerHistory(tracker))
    (tag,(owner,_,life)), = [(tag,item) for tag,item in model.items() if item[1] == b"HeroNova"]
    old_word = (tag[0] << 18) | tag[1]
    word = (tag[0] << 22) | tag[1]
    parent,primary = set(),[]
    records = new.decode_replay_game_events(pinned(baseline/"game-inputs.private.bin", *BASE))
    for (i,t,k),r in zip(json.loads(pinned(baseline/"ordinals.private.json", *INDEX)), records, strict=True):
        check((t,k) == (r["_gameloop"],r["_eventid"]) and i not in parent,"Parent identity")
        parent.add(i)
        if k == 28 and r["m_controlGroupId"] == 10 and word in r["m_delta"]["m_addUnitTags"]:
            d = r["m_delta"]
            check(d["m_addUnitTags"] == [word] and [g["m_unitLink"] for g in d["m_addSubgroups"]] == [112],
                  "Ambiguous primary selection")
            primary.append(t)
    check(len(parent) == 26365 and primary == [life[0][0]+1],"Parent selection or coverage")
    expected,ids = [],[]
    previous = cursor = total = original_bytes = 0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        t = r["_gameloop"]
        width,remain = divmod(r.pop("_bits"),8)
        check(width and not remain, "Invalid source boundary")
        if r["_eventid"] == 39:
            total += 1
            if r["m_unitTag"] == old_word and live(old_word,t,owner) == ("HeroNova",(owner,owner)):
                check(i not in parent, "Already complete")
                original = encode_game_events([dict(r,_gameloop=t-previous)],old)
                check(original == raw[cursor:cursor+width], "Different source click frame")
                original_bytes += width
                expected.append(dict(r,m_unitTag=word))
                ids.append([i,t,39])
        previous,cursor = t,cursor+width
    check(i+1 == 104257 and cursor == len(raw) and total == 2756 and len(expected) == 50,
          "Source or click coverage")
    data = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    verify(expected,ids,data,index,new)
    rejected = []
    for label in ("generation","index","user","loop","missing","ordinal"):
        rows,changed = deepcopy(expected),deepcopy(ids)
        if label == "generation":
            rows[0]["m_unitTag"] ^= 1
        elif label == "index":
            rows[0]["m_unitTag"] ^= 1 << 22
        elif label == "user":
            rows[0]["_userid"]["m_userId"] ^= 1
        elif label == "loop":
            rows[-1]["_gameloop"] += 1
        elif label == "ordinal":
            changed[0][0] += 1
        else:
            rows.pop()
        mutated = encode_game_events(rows,new)
        try:
            verify(expected,ids,mutated,ledger(changed),new)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    return dict(baseline=len(parent),clicks=total,added=len(expected),original_frame_bytes=original_bytes,
                wire_bytes=len(data),wire_sha256=digest(data),ledger_sha256=digest(index),rejected=rejected,
                source=SOURCE,playback_verified=False,sync_added=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","curve","intervals","baseline","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
