"""Independently recover the eligible closed point runs from physical 41810 event boundaries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def load_parent(path, protocol):
    ledger = json.loads(pinned(path/"ordinals.private.json",379817,
        "a1772099ca8ec995d74463a4818d9fa6f4ff2386155edc0b4532200dbbe3d007"))
    wire = pinned(path/"game-inputs.private.bin",223922,
        "edf662a8002a393d881663dcc0fda2d521b4f4cd38be80e416471c6dbd39ef8c")
    parent = {}
    for (i,t,k),row in zip(ledger,protocol.decode_replay_game_events(wire),strict=True):
        check((t,k)==(row["_gameloop"],row["_eventid"]) and i not in parent,"Parent frame mismatch")
        row.pop("_bits")
        parent[i] = row
    check(len(parent)==23049 and list(parent)==sorted(parent),"Unexpected parent ledger")
    return parent


def collect(source):
    pinned(source,635140,SOURCE)
    original = load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc,"replay.game.events")
    by_user = defaultdict(list)
    frames = {}
    counts = Counter()
    offset = prior = 0
    for i,r in enumerate(original.decode_replay_game_events(game)):
        size,tail = divmod(r.pop("_bits"),8)
        tick,kind,user = r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        check(size>0 and tail==0 and tick>=prior,"Invalid original framing")
        if kind in (25,27,28,29,101,102,103,104,105):
            frames[i] = (r,prior,offset,size)
            by_user[user].append(i)
            if kind==27:
                counts[user,r["m_sequence"]] += 1
        offset += size
        prior = tick
    check(offset==len(game) and i+1==104257,"Incomplete source")
    return original,game,by_user,frames,counts


def audit(source,parent,branch):
    p = target_protocol()
    baseline = load_parent(parent,p)
    old,game,users,frames,counts = collect(source)
    candidate = {}
    checked = set()
    represented = Counter()
    runs = set()
    for user,ids in users.items():
        # Walk backwards from each state-zero record. Stop at the first non-point update.
        for end in range(3,len(ids)-1):
            close = frames[ids[end]][0]
            if close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None:
                continue
            j = end-1
            while j>=0 and frames[ids[j]][0]["_eventid"]==104:
                j -= 1
            if j<1 or j==end-1:
                continue
            order = frames[ids[j]][0]
            if (order["_eventid"]!=27 or ids[j] not in baseline or order["m_cmdFlags"]!=0x100108
                    or set(order["m_data"])!={"TargetPoint"} or any(order.get(k) is not None for k in
                    ("m_abil","m_otherUnit","m_unitGroup","m_vector"))):
                continue
            seq = order["m_sequence"]
            if counts[user,seq]!=1 or any(frames[k][0]["m_sequence"] is not None for k in ids[j+1:end]):
                continue
            left = frames[ids[j-1]][0]
            right = frames[ids[end+1]][0]
            gap = min(order["_gameloop"]-left["_gameloop"],right["_gameloop"]-close["_gameloop"])
            if gap<3:
                continue
            check(baseline[ids[j]]==dict(order,m_cmdFlags=0x80108,m_vector=None),"Issuing order changed")
            for k in ids[j-1:end+2]:
                r,prior,offset,size = frames[k]
                check(encode_game_events([dict(r,_gameloop=r["_gameloop"]-prior)],old)==game[offset:offset+size],
                      "Physical source frame differs")
                checked.add(k)
            eligible = ids[j+1:end]
            for k in eligible:
                target = dict(frames[k][0],m_sequence=seq)
                if k in baseline:
                    check(baseline[k]==target,"Conflicting earlier sequence")
                    represented[target["_eventid"]]+=1
                    continue
                check(k not in candidate,"Repeated candidate")
                candidate[k] = target
                runs.add(ids[j])

    rows = [candidate[i] for i in sorted(candidate)]
    index = [[i,candidate[i]["_gameloop"],candidate[i]["_eventid"]] for i in sorted(candidate)]
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ledger = (branch/"ordinals.private.json").read_bytes()
    check(rows and json.loads(ledger)==index,"Missing, extra, or reordered ordinal")
    native = []
    previous = 0
    for r in rows:
        k,t,seq = r["_eventid"],r["_gameloop"],r["m_sequence"]
        payload = (0,seq) if k==103 else (seq,tuple(r["m_target"][key] for key in "xyz"))
        native.append(GameEvent(t-previous,r["_userid"]["m_userId"],k,payload))
        previous = t
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          encode_game_events(rows,p)==wire,"Target bytes disagree")
    for expected,actual in zip(rows,p.decode_replay_game_events(wire),strict=True):
        actual.pop("_bits")
        check(actual==expected,"Field beyond sequence changed")
    mutations = 0
    for kind in sorted({r["_eventid"] for r in rows}):
        i = next(i for i,row in enumerate(rows) if row["_eventid"]==kind)
        seq = rows[i]["m_sequence"]
        for wrong in (None,seq+1 if seq<2**32 else seq-1):
            changed = rows.copy()
            changed[i] = dict(rows[i],m_sequence=wrong)
            check(encode_game_events(changed,p)!=wire,"Sequence mutation undetected")
            mutations += 1
    return dict(source=SOURCE,parent=len(baseline),runs=len(runs),checked_original_frames=len(checked),
                already_present=represented,added=len(rows),added_by_kind=Counter(r["_eventid"] for r in rows),
                mutations=mutations,wire_bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(ledger))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","parent","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2))
