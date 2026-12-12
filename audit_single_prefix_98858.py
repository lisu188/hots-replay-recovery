"""Independently recover the single-outstanding command prefix from TEN and its 24,111-input parent."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol

WIRE = (241856, "002192edda96a1e3de2e6451757a01772a4d9a9e221642372f7360fd910ec563")
INDEX = (398039, "185acc7131d909491525974347171f2a8bae4265d495c1dfb2368802232bbc2e")
FILTER = {25, 27, 28, 29, 101, 102, 103, 104, 105}
ORDINARY = {0x100108: 0x80108, 0x110108: 0x88108}


def read_parent(path, protocol):
    events = pinned(path / "game-inputs.private.bin", *WIRE)
    ledger = json.loads(pinned(path / "ordinals.private.json", *INDEX))
    previous = -1
    result = {}
    for (i,t,k), event in zip(ledger, protocol.decode_replay_game_events(events), strict=True):
        check(previous < i and (event["_gameloop"],event["_eventid"]) == (t,k), "Parent identity changed")
        event.pop("_bits")
        result[i] = event
        previous = i
    check(len(result) == 24111, "Unexpected parent size")
    return result


def historical(source, parent):
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as archive:
        raw = read_member(archive, "replay.game.events")
    check(digest(raw) == SOURCE_GAME_SHA256, "Different TEN event stream")
    protocol = load_protocol(41810)
    histories = defaultdict(list)
    offset = previous = 0
    for i, event in enumerate(protocol.decode_replay_game_events(raw)):
        size, remainder = divmod(event.pop("_bits"), 8)
        tick, kind = event["_gameloop"], event["_eventid"]
        check(size > 0 and not remainder and tick >= previous, "Bad source frame")
        delta = dict(event, _gameloop=tick-previous)
        check(encode_game_events([delta], protocol) == raw[offset:offset+size], "Different historical frame")
        if i in parent:
            check(all(parent[i][f] == event[f] for f in ("_gameloop","_userid","_eventid","_event")),
                  "Parent no longer identifies original event")
        if kind in FILTER:
            histories[event["_userid"]["m_userId"]].append((i,event))
        offset += size
        previous = tick
    check(i+1 == 104257 and offset == len(raw), "Incomplete historical stream")
    return histories


def limits(history):
    """Check balance from the first user event and mark orders establishing a new maximum."""
    seen = set()
    eligible = set()
    depth = highest = 0
    for j,(i,event) in enumerate(history):
        k, key = event["_eventid"], event.get("m_sequence")
        if k in (25,101,102):
            return j, eligible
        if k == 27:
            if key in seen:
                return j, eligible
            seen.add(key)
            if key > highest:
                eligible.add(i)
            highest = max(highest,key)
            flags = event["m_cmdFlags"]
            depth += int(bool(flags & 0x100000) or flags in (0x10a,0x1010a))
        elif k == 103:
            state = event["m_state"]
            check(state in (0,1,2), "Unknown historical manager state")
            depth += state-1
            if state:
                highest = max(highest,key or 0)
        elif k in (104,105):
            if key is None:
                if depth == 0:
                    return j, eligible
            else:
                if j+1 == len(history):
                    return j, eligible
                mate = history[j+1][1]
                if (mate["_eventid"] != 103 or mate["m_state"] not in (1,2) or
                        (mate["_gameloop"],mate["m_sequence"]) != (event["_gameloop"],key)):
                    return j, eligible
        if not 0 <= depth <= 1:
            return j, eligible
    return len(history), eligible


def recover(histories, parent):
    represented = {}
    actors = set()
    overlaps = 0
    for history in histories.values():
        counts = Counter(e["m_sequence"] for i,e in history if e["_eventid"] == 27)
        stop, maxima = limits(history)
        # Work backwards from each state-zero close. A contiguous suffix of
        # keyless points must lead directly to an eligible recorded issue.
        for end in range(stop):
            close = history[end][1]
            if close["_eventid"] != 103 or close["m_state"] or close["m_sequence"] is not None:
                continue
            j = end-1
            while j >= 0 and history[j][1]["_eventid"] == 104 and history[j][1]["m_sequence"] is None:
                j -= 1
            if j < 0:
                continue
            actor, issue = history[j]
            if actor not in maxima or actor not in parent:
                continue
            key, flags = issue["m_sequence"], issue["m_cmdFlags"]
            if (flags not in ORDINARY or counts[key] != 1 or set(issue["m_data"]) != {"TargetPoint"}
                    or any(issue.get(f) is not None for f in ("m_abil","m_otherUnit","m_unitGroup","m_vector"))):
                continue
            check(parent[actor] == dict(issue,m_cmdFlags=ORDINARY[flags],m_vector=None), "Wrong issuing order")
            for i,event in history[j+1:end+1]:
                projected = dict(event,m_sequence=key)
                if i in parent:
                    check(parent[i] == projected, "Reference conflicts with parent")
                    overlaps += 1
                else:
                    check(i not in represented, "Repeated addition")
                    actors.add(actor)
                    represented[i] = projected
    return represented, actors, overlaps


def compact(data):
    return json.dumps(data,separators=(",",":")).encode()


def compare(expected, ledger, data, index, protocol):
    check(index == compact(ledger), "Wrong or repeated ordinal")
    records = []
    last = 0
    for event in expected:
        tick, key = event["_gameloop"], event["m_sequence"]
        kind, uid = event["_eventid"], event["_userid"]["m_userId"]
        body = (0,key) if kind == 103 else (key,tuple(event["m_target"][f] for f in "xyz"))
        records.append(GameEvent(tick-last,uid,kind,body))
        last = tick
    check(native_encode(records) == data and [f.event for f in iter_game_events(data)] == records,
          "Incorrect physical event stream")
    check(encode_game_events(expected,protocol) == data, "Wrong protocol encoding")
    for row, event in zip(protocol.decode_replay_game_events(data), expected, strict=True):
        row.pop("_bits")
        check(row == event, "Wrong event fields")


def audit(source, baseline, branch):
    protocol = target_protocol()
    parent = read_parent(baseline, protocol)
    histories = historical(source, parent)
    proposed, actors, overlaps = recover(histories, parent)
    rows = [proposed[i] for i in sorted(proposed)]
    ledger = [[i,proposed[i]["_gameloop"],proposed[i]["_eventid"]] for i in sorted(proposed)]
    data = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    compare(rows,ledger,data,index,protocol)
    mutations = []
    kinds = Counter(e["_eventid"] for e in rows)
    check(set(kinds)=={103,104}, "Incomplete event coverage")
    for kind in sorted(kinds):
        j = next(j for j,r in enumerate(rows) if r["_eventid"]==kind
                 and any(parent[i]["_userid"] == r["_userid"] and
                         parent[i]["m_sequence"] != r["m_sequence"] for i in actors))
        for key in ("missing","other_issue","user","ordinal","duplicate","point" if kind==104 else "state"):
            altered, ids = deepcopy(rows), deepcopy(ledger)
            event = altered[j]
            if key == "missing":
                event["m_sequence"] = None
            elif key == "other_issue":
                other = next(parent[i] for i in sorted(actors) if parent[i]["_userid"] == event["_userid"]
                             and parent[i]["m_sequence"] != event["m_sequence"])
                event["m_sequence"] = other["m_sequence"]
            elif key == "user":
                event["_userid"]["m_userId"] ^= 1
            elif key == "ordinal":
                ids[j][0] += 1
            elif key == "duplicate":
                altered.insert(j,event)
                ids.insert(j,ids[j])
            elif key == "point":
                event["m_target"]["y"] ^= 1
            else:
                event["m_state"] = 1
            wire = encode_game_events(altered, protocol)
            try:
                compare(rows,ledger,wire,compact(ids),protocol)
            except ValueError:
                mutations.append([kind,key])
            else:
                raise ValueError("Invalid reference accepted")
    return dict(source=SOURCE, checked_original_frames=104257, parent=len(parent), overlaps=overlaps,
                distinct_issuers=len(actors), added=len(rows), added_by_kind=kinds, wire_bytes=len(data),
                wire_sha256=digest(data), ledger_sha256=digest(index), mutations=mutations,
                execution_verified=False, sync_added=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","baseline","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
