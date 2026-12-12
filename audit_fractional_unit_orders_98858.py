"""Rebuild eligible implicit hero orders directly from physical targets and the height grid."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
import struct

from fractional_unit_orders_98858 import BASE, LEDGER, ISSUES, INDEX, FIELDS
from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from unit_updates_98858 import json_report
from well_resources_98785 import WELLS


def on_slope(grid, xyz):
    width, height = struct.unpack_from("<II",grid,8)
    x,y,z = xyz
    i,dx = divmod(x,4096)
    j,dy = divmod(y,4096)
    if not (0 <= i < width-1 and 0 <= j < height-1):
        return False
    rows = []
    for v in (j,j+1):
        a,b = struct.unpack_from("<HxxH",grid,64+(v*width+i)*4)
        if max(a,b) >= 32768:
            return False
        rows.append((4096-dx)*a*16+dx*b*16)
    full = (4096-dy)*rows[0]+dy*rows[1]
    truncated = ((4096-dy)*(rows[0]>>12)+dy*(rows[1]>>12))>>12
    return bool(full % (4096*4096)) and truncated == z


def audit(source,wells,issues,fields,parent,branch):
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    pinned(parent/"game-inputs.private.bin", *BASE)
    occupied = {i for i,t,k in json.loads(pinned(parent/"ordinals.private.json", *LEDGER))}
    index = {x["ordinal"]:x for x in map(json.loads,pinned(fields/"unit-targets.private.jsonl",*INDEX).splitlines())}
    payload = pinned(fields/"unit-targets.private.bin", *FIELDS)
    links = json_report(issues,*ISSUES)["confirmed_source_snapshot_types"]
    p, old = target_protocol(), load_protocol(41810)
    wrapper = p.game_event_types[105][0]
    target_type, = [typ for key,typ,_ in p.typeinfos[wrapper][1][0] if key=="m_target"]
    with closing(MPQArchive(source)) as arc:
        states = timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    peers, candidates = defaultdict(list), []
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        kind = r["_eventid"]
        snap = r["m_target"] if kind == 105 else r["m_data"].get("TargetUnit") if kind == 27 else None
        if not snap:
            continue
        tick, uid = r["_gameloop"],r["_userid"]["m_userId"]
        peers[tick,snap["m_tag"]].append((i,uid,kind,snap))
        if kind == 27 and i not in occupied and r["m_abil"] is None:
            del r["_bits"]
            candidates.append((i,r))
    expected, ledger = [], []
    names = Counter()
    last = matches = encoded_fields = 0
    for i,r in candidates:
        tick, uid = r["_gameloop"],r["_userid"]["m_userId"]
        src = r["m_data"]["TargetUnit"]
        index18,recycle = divmod(src["m_tag"],1<<18)
        state = at(states.get((index18,recycle),()),tick)
        if not state or not state[3] or state[0]>=tick or not state[1].startswith("Hero") or state[1] not in links:
            continue
        sample = tuple(src["m_snapshotPoint"][k] for k in "xyz")
        others = [(j,k,s) for j,u,k,s in peers[tick,src["m_tag"]] if u!=uid]
        if not others or not all(s["m_snapshotPoint"]==src["m_snapshotPoint"] for _,_,s in others):
            continue
        if not on_slope(grid,sample):
            continue
        check((src["m_timer"],src["m_targetUnitFlags"]) == (0,111)
              and src["m_snapshotControlPlayerId"] == state[2] == src["m_snapshotUpkeepPlayerId"]
              and r["m_cmdFlags"] == 0x100108 and r["m_otherUnit"] is None and r["m_unitGroup"] is None
              and links[state[1]]["matched_implicit_issues"]>0, "Historical order or type differs")
        target = dict(src,m_tag=(index18<<22)|recycle,m_snapshotUnitLink=links[state[1]]["type_link"])
        found = False
        check(any(k==105 and v==src for j,k,v in others), "Missing independent physical target")
        for j,k,v in others:
            if k != 105 or j not in index:
                continue
            start = index[j]["offset"]
            decoder = BitPackedDecoder(payload[start:start+20],p.typeinfos)
            check(decoder.instance(target_type) == target and decoder.used_bits() == index[j]["bits"],
                  "Previously encoded field differs")
            found = True
            encoded_fields += 1
        matches += int(found)
        names[state[1]] += 1
        r.update(m_data={"TargetUnit":target},m_cmdFlags=0x80108,m_vector=None)
        expected.append(native_row(r,last,p))
        ledger.append([i,tick,27])
        last = tick
    wire = (branch/"game-inputs.private.bin").read_bytes()
    idx = (branch/"ordinals.private.json").read_bytes()
    check(len(candidates)==663 and (len(expected),matches,encoded_fields)==(6,5,6), "Coverage changed")
    check(json.loads(idx)==ledger and encode_game_events(expected)==wire and
          [f.event for f in iter_game_events(wire)]==expected, "Wrong projected stream")
    print(json.dumps(dict(withheld_before=len(candidates),added=len(ledger),targets=names,
        exact_detached_orders=matches,exact_detached_peer_fields=encoded_fields,
        wire_sha256=digest(wire),index_sha256=digest(idx)),indent=2,sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("source","wells","issues","fields","parent","branch"):
        parser.add_argument(arg,type=Path)
    audit(**vars(parser.parse_args()))
