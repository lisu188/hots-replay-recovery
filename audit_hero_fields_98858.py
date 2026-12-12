"""Rebuild detached primary-hero 105 targets independently from their TEN source frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from struct import pack
import json

import audit_hero_snapshot_orders_98858 as hero
import audit_brightwing_altitude_98858 as wing
from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from repair_r8_command_sequences import iter_frames

BASE = (271064, "8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
INDEX = (431912, "57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")
WIRE = (43900, "f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f")
LEDGER = (467150, "1c5c0d1324d00411c6dcba0ccd84b895ad8e404a947dc3fd5124813cb815441d")
STOCK = (61258, "eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
PRIOR = "d6b2fc41ff856c1439ad900d6e79771ce618711909e3e74cc85c96b401462bad"


def witnesses(records, links):
    check(len(links) == len(set(links.values())) == 6, "Hero link collision")
    counts, recordings, seen = Counter(), defaultdict(set), set()
    for ref in records:
        if ref["build"] != 98858:
            continue
        sha = ref["sha256"]
        check(sha not in seen, "Repeated control")
        seen.add(sha)
        for (name,link,flags,timer),n in ref["snapshots"]:
            if name in links or link in links.values():
                check(links.get(name) == link, "Contradictory 105 type")
                if flags == 111 and timer == 0:
                    check(n > 0, "Invalid 105 control count")
                    counts[name] += n
                    recordings[name].add(sha)
    check(len(seen) == 17, "Current update control inventory")
    check(all(counts[name] > 0 for name in links), "Missing 105 target witness")
    return {name:dict(link=link, updates=counts[name], replays=len(recordings[name]))
            for name,link in links.items()}


def viewpoint(src, user, points):
    xyz = tuple(src["m_snapshotPoint"][c] for c in "xyz")
    if (user,xyz) not in points or any(pos != xyz for _,pos in points):
        return None
    return any(uid != user for uid,_ in points)


def collect(old, game, states):
    names, labels, selected = defaultdict(set), defaultdict(set), defaultdict(set)
    views, rows = defaultdict(set), {}
    for i,(r,prev,frame) in enumerate(iter_frames(old,game)):
        t, k = r["_gameloop"], r["_eventid"]
        if k == 28:
            d = r["m_delta"]
            groups = (g["m_unitLink"] for g in d["m_addSubgroups"] for _ in range(g["m_count"]))
            for word,link in zip(d["m_addUnitTags"], groups, strict=True):
                state = hero.at(states.get(divmod(word, 1 << 18), ()), t)
                if state and state[3] and state[0] < t:
                    selected[state[1]].add(link)
        if k not in (27,105):
            continue
        if k == 105:
            rows[i] = r,prev,frame
        snap = r["m_target"] if k == 105 else r["m_data"].get("TargetUnit")
        if snap:
            word = snap["m_tag"]
            xyz = tuple(snap["m_snapshotPoint"][c] for c in "xyz")
            views[word,t].add((r["_userid"]["m_userId"],xyz))
            state = hero.at(states.get(divmod(word, 1 << 18), ()), t)
            if state and state[3] and state[0] < t:
                link = snap["m_snapshotUnitLink"]
                labels[state[1]].add(link)
                names[link].add(state[1])
    check(i+1 == 104257 and len(rows) == 10851, "Incomplete 41810 source")
    return rows, views, labels, names, selected


def admit(r, live, links, views, labels, names, selected, grid):
    src = r["m_target"]
    t,word = r["_gameloop"], src["m_tag"]
    obj = live(word,t,src["m_snapshotControlPlayerId"])
    if not obj:
        return None
    name,pair = obj
    label = src["m_snapshotUnitLink"]
    if (name not in links or not hero.snapshot_agrees(src,pair) or names[label] != {name}
            or labels[name] != {label} or selected[name] != {label}):
        return None
    peer = viewpoint(src,r["_userid"]["m_userId"],views[word,t])
    if peer is None:
        return None
    xyz = tuple(src["m_snapshotPoint"][c] for c in "xyz")
    if not hero.height_agrees(grid,xyz,name,4096 if name == wing.NAME else 0):
        return None
    return name,peer,dict(src,m_tag=hero.expanded(word),m_snapshotUnitLink=links[name])


def load(source,wells,curve,intervals,observations,controls,baseline):
    links = hero.links(observations)
    wing.read_controls(observations)
    links[wing.NAME] = wing.LINK
    evidence = witnesses(json.loads(pinned(controls,*STOCK)),links)
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,hero.WELLS)
    old, new = hero.load_protocol(41810), hero.target_protocol()
    with closing(hero.MPQArchive(source)) as arc:
        game = hero.read_member(arc,"replay.game.events")
        tracker = list(old.decode_replay_tracker_events(hero.read_member(arc,"replay.tracker.events")))
    check(digest(game) == SOURCE_GAME_SHA256, "Game digest")
    with closing(hero.MPQArchive(wells)) as arc:
        grid = hero.read_member(arc,"t3SyncHeightMap")
    states = hero.timeline(tracker)
    predicted = hero.independent_histories(hero.lobby_predictions(source,41810), tracker,
                                           hero.source_curve(curve), 19521)
    owners = hero.OwnerHistory(tracker)
    live = hero.life_test(intervals,predicted,states,owners)
    parent = {}
    decoded = new.decode_replay_game_events(pinned(baseline/"game-inputs.private.bin", *BASE))
    for (i,t,k),r in zip(json.loads(pinned(baseline/"ordinals.private.json", *INDEX)), decoded, strict=True):
        check(i not in parent and (t,k) == (r["_gameloop"],r["_eventid"]), "Baseline ledger")
        parent[i] = r
    check(len(parent) == 26099, "Unexpected baseline count")
    wing.selected(parent, [tag for tag,(_,name,_) in predicted.items() if name == wing.NAME.encode()])
    complete = {i:r for i,r in parent.items() if r["_eventid"] == 105}
    check(len(complete) == 27, "Different complete 105 count")
    rows, views, labels, names, selected = collect(old,game,states)
    eligible, reasons, conflicts = {}, {}, set()
    for i,(r,prev,frame) in rows.items():
        rec = admit(r, live, links, views, labels, names, selected, grid)
        if rec is not None:
            eligible[i] = rec
            continue
        src, t, u = r["m_target"], r["_gameloop"], r["_userid"]["m_userId"]
        word = src["m_tag"]
        tag = divmod(word, 1 << 18)
        state = hero.at(states.get(tag,()),t)
        pair,status = owners.lookup(word,t,18)
        if not 0 < t < 19521:
            reasons[i] = "outside_match"
        elif (tag not in predicted or not state or not state[3] or state[0] >= t
              or status not in ("alive","revived") or not pair or None in pair):
            reasons[i] = "no_live_primary"
        elif not live(word,t,pair[0]):
            reasons[i] = "life_or_revival"
        elif viewpoint(src,u,views[word,t]) is None:
            reasons[i] = "different_same_tick_position"
            xyz = tuple(src["m_snapshotPoint"][c] for c in "xyz")
            own = {pos for uid,pos in views[word,t] if uid == u}
            other = {pos for uid,pos in views[word,t] if uid != u}
            if len(own) == 2 and other == {xyz}:
                conflicts.add(i)
        else:
            reasons[i] = "type_owner_or_height"
    return old,new,rows,eligible,complete,evidence,reasons,conflicts


def pack_target(snap):
    """The detached 154-bit form has both optional 4-bit owners and a signed Z."""
    check((snap["m_targetUnitFlags"],snap["m_timer"]) == (111,0), "Nonordinary target")
    head = pack(">HBIH",111,0,snap["m_tag"],snap["m_snapshotUnitLink"])
    a,b = snap["m_snapshotControlPlayerId"],snap["m_snapshotUpkeepPlayerId"]
    x,y,z = (snap["m_snapshotPoint"][c] for c in "xyz")
    z += 1 << 31
    check(all(type(n) is int and 0 <= n < 1 << bits for n,bits in
              ((a,4),(b,4),(x,20),(y,20),(z,32))), "Invalid detached quantity")
    return head + bytes((1 | a<<1 | 32 | (b>>2)<<6, b&3 | (x>>14)<<2, (x>>6)&255,
                         x&63 | (y>>18)<<6, (y>>10)&255, (y>>2)&255, y&3 | (z>>26)<<2,
                         (z>>18)&255, (z>>10)&255, (z>>2)&255, z&3))


def unpack_target(data, new):
    check(len(data) == 20 and data[-1] < 4, "Framing or nonzero padding")
    outer = new.game_event_types[105][0]
    target, = [child for key,child,_ in new.typeinfos[outer][1][0] if key=="m_target"]
    decoder = BitPackedDecoder(data, new.typeinfos)
    value = decoder.instance(target)
    check(decoder.used_bits() == 154, "Unexpected target width")
    return value


def line(record):
    return json.dumps(record, sort_keys=True, separators=(",",":")).encode()+b"\n"


def prior_fields(directory):
    check(digest((directory/"report.json").read_bytes()) == PRIOR, "Prior receipt")
    data = pinned(directory/"unit-targets.private.bin", *WIRE)
    index = pinned(directory/"unit-targets.private.jsonl", *LEDGER)
    fields = {}
    for j,item in enumerate(map(json.loads,index.splitlines())):
        offset = j*20
        check(item["bits"] == 154 and item["offset"] == offset, "Prior framing")
        fields[item["ordinal"]] = item, data[offset:offset+20]
    check(len(fields) == 2195, "Prior count")
    return fields


def reverse(fields, prior, expected_wire, expected_index):
    wire = (fields/"unit-targets.private.bin").read_bytes()
    index = (fields/"unit-targets.private.jsonl").read_bytes()
    check(wire == expected_wire and index == expected_index, "Different target bytes or ledger")
    restored, ledger = bytearray(), bytearray()
    for entry in map(json.loads,index.splitlines()):
        i = entry["ordinal"]
        if i not in prior:
            continue
        old,raw = prior[i]
        offset = entry["offset"]
        check(raw == wire[offset:offset+20], "Changed earlier target")
        ledger.extend(line(dict(entry,offset=len(restored),
                                parent_has_complete_input=old["parent_has_complete_input"])))
        restored.extend(raw)
    check(digest(restored) == WIRE[1] and digest(ledger) == LEDGER[1], "Different prior fields")


def audit(source,wells,curve,intervals,observations,controls,baseline,previous,fields):
    prior = prior_fields(previous)
    old,new,rows,eligible,complete,evidence,reasons,conflicts = load(
        source,wells,curve,intervals,observations,controls,baseline)
    check(complete.keys() <= prior.keys() <= rows.keys(), "Unexpected parent coverage")
    exceptions = sorted(i for i,(entry,_) in prior.items()
                        if entry["unit"].startswith("Hero") and i not in eligible)
    check(len(exceptions) == 18 and all(i in conflicts and i not in complete for i in exceptions),
          "Unexpected prior hero exception")
    counts,added,peers,solo,sequences = [Counter() for _ in range(5)]
    wire,ledger = bytearray(),bytearray()
    for i in sorted(prior.keys() | eligible.keys()):
        row,before,frame = rows[i]
        t,uid = row["_gameloop"], row["_userid"]["m_userId"]
        check(hero.encode_game_events([dict(row,_gameloop=t-before)],old) == frame, "Physical 105")
        entry = dict(ordinal=i,loop=t,user=uid,source_frame_sha256=digest(frame),
                     offset=len(wire),bits=154,parent_has_complete_input=i in complete)
        if i in prior:
            original,raw = prior[i]
            name = original["unit"]
            entry["unit"] = name
            check(entry == dict(original,offset=len(wire),parent_has_complete_input=i in complete),
                  "Different prior row")
        else:
            name,peer,snap = eligible[i]
            raw = pack_target(snap)
            entry.update(unit=name,peer_confirmed=peer)
            added[name] += 1
            (peers if peer else solo)[name] += 1
            sequences["absent" if row["m_sequence"] is None else "present"] += 1
        decoded = unpack_target(raw,new)
        source_snap = row["m_target"]
        check(decoded == dict(source_snap,m_tag=hero.expanded(source_snap["m_tag"]),
                              m_snapshotUnitLink=decoded["m_snapshotUnitLink"]), "Changed source target")
        if i in eligible:
            check((name,decoded) == (eligible[i][0],eligible[i][2]), "Different hero target")
        if name in evidence:
            check(decoded["m_snapshotUnitLink"] == evidence[name]["link"], "Hero control link")
        if i in complete:
            check(complete[i]["m_target"] == decoded, "Changed complete input")
        counts[name] += 1
        ledger.extend(line(entry))
        wire.extend(raw)
    reverse(fields,prior,wire,ledger)
    held = Counter(reasons[i] for i in reasons.keys()-prior.keys())
    check(counts.total()+held.total() == 10851 and added.total() == peers.total()+solo.total(),
          "Source field partition")
    expected = dict(build=98858,root=hero.ROOT,source=SOURCE,source_updates=len(rows),
                    baseline_wire=BASE[1],prior_receipt=PRIOR,admitted=counts,withheld=held,
                    added=added,peer_confirmed=peers,added_sequences=sequences,controls=evidence,
                    wire_bytes=len(wire),wire_sha256=digest(wire),index_sha256=digest(ledger),
                    prior_position_conflicts=exceptions,target_fields=counts.total(),
                    parent_complete=len(complete),outside_parent=counts.total()-len(complete),
                    complete_inputs_added=0,positions_simulated=False)
    report = json.loads((fields/"report.json").read_bytes())
    check(report == expected, "Detached target receipt differs")
    return dict(expected, baseline=26099, prior_fields=len(prior), prior_wire_sha256=WIRE[1],
                prior_index_sha256=LEDGER[1],issuer_only=solo, additions=added.total(),
                eligible_heroes=len(eligible), index_bytes=len(ledger), synchronization_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","wells","curve","intervals","observations","controls","baseline","previous","fields"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
