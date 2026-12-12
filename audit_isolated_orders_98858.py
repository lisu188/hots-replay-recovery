"""Cold-read the isolated-order extension from TEN, the 23,790-input parent and detached events."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol

BASE = (235883,"f855832b5cffcb2ab10528b80af48738c32f49b130a5ad6a4dbc1fab70f65c66")
INDEX = (392563,"798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b")
PARENTS = {
    23790:(BASE,INDEX),
    25087:((255381,"7dcc422e4944f214750c7571a958d8564910e0ffc08f157d4d12c1cd2ab7c50b"),
           (414686,"016bb3ddfb4312aa139b42e1a95c507f7320006efc33bb249e53e2daeb3a2068")),
}
FILTER = {25,27,28,29,101,102,103,104,105}


def load_parent(path,p,parent_rows=23790):
    wire,ledger = PARENTS[parent_rows]
    data = pinned(path/"game-inputs.private.bin",*wire)
    ids = json.loads(pinned(path/"ordinals.private.json",*ledger))
    rows = {}
    for (i,t,k),r in zip(ids,p.decode_replay_game_events(data),strict=True):
        check((t,k)==(r["_gameloop"],r["_eventid"]) and i not in rows,"Parent ordinal mismatch")
        r.pop("_bits")
        rows[i] = r
    check(len(rows)==parent_rows and list(rows)==sorted(rows),"Incorrect parent")
    return rows


def predict(source,parent,parent_rows=23790):
    baseline = load_parent(parent,target_protocol(),parent_rows)
    pinned(source,635140,SOURCE)
    original = load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        data = read_member(arc,"replay.game.events")
    by_user = defaultdict(list)
    counts,rows,wire = Counter(),{},{}
    previous = cursor = 0
    for i,r in enumerate(original.decode_replay_game_events(data)):
        size,tail = divmod(r.pop("_bits"),8)
        tick,uid,k = r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        check(not tail and size>0 and tick>=previous,"Unexpected source frame boundary")
        if k in FILTER:
            by_user[uid].append(i)
            rows[i] = r
            wire[i] = previous,cursor,cursor+size
            if k==27:
                counts[uid,r["m_sequence"]]+=1
        previous,cursor = tick,cursor+size
    check(cursor==len(data) and i+1==104257,"Truncated historical stream")
    additions,runs,framed = {},set(),set()
    reasons = Counter()
    def consecutive(r,seq):
        return r["_eventid"]==27 and r["m_sequence"]==seq
    for user,ids in by_user.items():
        # A zero-state close fixes the right boundary. Walk back to its only possible issue.
        for end in range(2,len(ids)-1):
            close = rows[ids[end]]
            if close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None:
                continue
            j = end-1
            while j>0 and rows[ids[j]]["_eventid"]==104:
                j -= 1
            if j<1 or ids[j] not in baseline:
                continue
            cmd = rows[ids[j]]
            if (cmd["_eventid"]!=27 or cmd["m_cmdFlags"]!=0x100108 or set(cmd["m_data"])!={"TargetPoint"}
                    or any(cmd.get(key) is not None for key in ("m_abil","m_unitGroup","m_vector","m_otherUnit"))):
                continue
            seq = cmd["m_sequence"]
            points = ids[j+1:end]
            if (type(seq) is not int or counts[user,seq]!=1
                    or any(rows[idx]["m_sequence"] is not None for idx in points)):
                continue
            before,after = rows[ids[j-1]],rows[ids[end+1]]
            gap = min(cmd["_gameloop"]-before["_gameloop"],after["_gameloop"]-close["_gameloop"])
            if gap<2:
                continue
            check(baseline[ids[j]]==dict(cmd,m_cmdFlags=0x80108,m_vector=None),"Different parent issue")
            after_next = consecutive(after,seq+1)
            distinct = len({rows[idx]["_gameloop"] for idx in points})==len(points)
            offered = {}
            if not points:
                if after_next:
                    offered[ids[end]] = "empty_next"
            else:
                if distinct or consecutive(before,seq-1):
                    for idx in points:
                        offered[idx] = "distinct_ticks" if distinct else "previous_key"
                all_in_parent = all(baseline.get(idx)==dict(rows[idx],m_sequence=seq) for idx in points)
                same_start = rows[points[0]]["_gameloop"]==cmd["_gameloop"]
                if all_in_parent and (after_next or (gap>=3 and same_start)):
                    offered[ids[end]] = "covered_next" if after_next else "covered_start"
            if not offered.keys()-baseline.keys():
                continue
            for idx in ids[j-1:end+2]:
                if idx in framed:
                    continue
                prev,lo,hi = wire[idx]
                r = rows[idx]
                physical = encode_game_events([dict(r,_gameloop=r["_gameloop"]-prev)],original)
                check(physical==data[lo:hi],"Original witness bytes differ")
                framed.add(idx)
            for idx,reason in offered.items():
                target = dict(rows[idx],m_sequence=seq)
                if idx in baseline:
                    check(baseline[idx]==target,"Sequence conflict with parent")
                    continue
                check(idx not in additions,"Repeated isolated order")
                additions[idx] = target
                runs.add(ids[j])
                reasons[reason]+=1
    ordered = sorted(additions)
    result = [additions[i] for i in ordered]
    index = [[i,additions[i]["_gameloop"],additions[i]["_eventid"]] for i in ordered]
    stats = dict(source=SOURCE,parent=len(baseline),runs=len(runs),checked_original_frames=len(framed),
                 added=len(result),added_by_kind=Counter(r["_eventid"] for r in result),grounds=reasons)
    return result,index,stats


def native(rows):
    events = []
    previous = 0
    for r in rows:
        t,k,seq = r["_gameloop"],r["_eventid"],r["m_sequence"]
        check(k in (103,104) and type(seq) is int and 1<=seq<=2**32,"Invalid projected sequence")
        body = (0,seq) if k==103 else (seq,tuple(r["m_target"][key] for key in "xyz"))
        events.append(GameEvent(t-previous,r["_userid"]["m_userId"],k,body))
        previous = t
    return events


def compact(index):
    return json.dumps(index,separators=(",",":")).encode()


def compare(wire,ledger,expected,index,p):
    check(ledger==compact(index),"Wrong ordinal, loop or event type")
    refs = native(expected)
    check(wire==native_encode(refs) and [f.event for f in iter_game_events(wire)]==refs
          and encode_game_events(expected,p)==wire,"Different native reconstruction")
    for r,t in zip(p.decode_replay_game_events(wire),expected,strict=True):
        r.pop("_bits")
        check(r==t,"Projected fields differ")


def audit(source,parent,branch,parent_rows=23790):
    expected,index,stats = predict(source,parent,parent_rows)
    check(expected,"No projected inputs")
    p = target_protocol()
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ledger = (branch/"ordinals.private.json").read_bytes()
    compare(wire,ledger,expected,index,p)
    mutations = []
    for kind in sorted(stats["added_by_kind"]):
        j = next(j for j,r in enumerate(expected) if r["_eventid"]==kind)
        for field in ("absent","sequence","ordinal","point" if kind==104 else "state"):
            rows,ids = deepcopy(expected),deepcopy(index)
            if field=="absent":
                rows[j]["m_sequence"] = None
            elif field=="sequence":
                seq = rows[j]["m_sequence"]
                rows[j]["m_sequence"] = seq+1 if seq<2**32 else seq-1
            elif field=="ordinal":
                ids[j][0]+=1
            elif field=="point":
                rows[j]["m_target"]["x"] ^= 1
            else:
                rows[j]["m_state"] = 1
            altered = encode_game_events(rows,p)
            try:
                compare(altered,compact(ids),expected,index,p)
            except ValueError:
                mutations.append([kind,field])
            else:
                raise AssertionError("Corruption accepted")
    return dict(stats,wire_bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(ledger),
                mutations=mutations,execution_verified=False,sync_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","parent","branch"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--parent-rows",type=int,choices=sorted(PARENTS),default=23790)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
