"""Apply the fractional hero snapshot checks to physically recorded implicit orders."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_target_fields_98858 import TargetField, fractional_field
from unit_updates_98858 import geometry, json_report, reconstruct

BASE = (253782, "4dd68fe53b4506f888c8665d8f338d0d169e1b04240ab207fae2ca8f1e33bcf0")
LEDGER = (413894, "2360c82142780c7a98da909238d696342c42c6787c0e42487c56a318458dc793")
INDEX = (467150, "1c5c0d1324d00411c6dcba0ccd84b895ad8e404a947dc3fd5124813cb815441d")
FIELDS = (43900, "f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f")
ISSUES = (10382, "171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
UPDATES = (11466, "c39c4c36b3f5bd52471eb6376a22699659919f2fd4245a64efdacdeb3fd5ce68")


def project(args):
    p, old = target_protocol(), load_protocol(41810)
    parent = read_parent(args.parent, BASE, LEDGER, p)
    evidence = json_report(args.issues, *ISSUES)["confirmed_source_snapshot_types"]
    links = {name:v["type_link"] for name,v in evidence.items()}
    updates = json_report(args.updates, *UPDATES)
    binding, geo = geometry(args.source,args.gate,args.wells,args.curve,args.catalogs)
    check(binding == updates["map"], "Different map binding")
    witnesses = updates["snapshot_witnesses"]
    field = TargetField()
    index = {x["ordinal"]:x for x in map(json.loads,pinned(args.fields/"unit-targets.private.jsonl",*INDEX).splitlines())}
    payload = pinned(args.fields/"unit-targets.private.bin", *FIELDS)
    with closing(MPQArchive(args.source)) as arc:
        raw = read_member(arc,"replay.game.events")
    snapshots = defaultdict(list)
    candidates = []
    ordinary = overlap = terrain_cases = 0
    for i, (row, before, frame) in enumerate(iter_frames(old,raw)):
        kind = row["_eventid"]
        if kind == 105:
            target = row["m_target"]
            snapshots[row["_gameloop"],target["m_tag"]].append((i,row,before,frame))
        if kind != 27 or row["m_abil"] is not None or "TargetUnit" not in row["m_data"]:
            continue
        ordinary += 1
        if i in parent:
            overlap += 1
            continue
        view = dict(row,m_target=row["m_data"]["TargetUnit"])
        reason,_ = reconstruct(view,geo,links,witnesses)
        if reason != "hero_terrain":
            continue
        terrain_cases += 1
        resolved = fractional_field(view,geo,links,witnesses)
        if resolved is None:
            continue
        name, snap = resolved
        check(evidence[name]["matched_implicit_issues"] > 0 and evidence[name]["distinct_issue_replays"] > 0,
              "Missing current implicit issue")
        check(row["m_cmdFlags"] == 0x100108 and row["m_unitGroup"] is None and row["m_otherUnit"] is None
              and type(row["m_sequence"]) is int and 1 <= row["m_sequence"] <= 2**32
              and encode_physical(old,row,before) == frame, "Unexpected physical order")
        flags, = {delete_zero_bit(row["m_cmdFlags"],b) for b in range(9,15)}
        check(flags == 0x80108, "Command flag mismatch")
        translated = dict(strip(row),m_cmdFlags=flags,m_vector=None,m_data={"TargetUnit":snap})
        candidates.append((i,name,view,translated))
    check((ordinary,overlap,terrain_cases)==(740,77,16), "Unexpected implicit population")
    rows, ledger = [], []
    counts = Counter()
    matched = peer_records = later_own = 0
    for i,name,view,command in candidates:
        tick, uid, src = view["_gameloop"],view["_userid"]["m_userId"],view["m_target"]
        items = snapshots[tick,src["m_tag"]]
        peers = [(j,r,prev,frame) for j,r,prev,frame in items if r["_userid"]["m_userId"] != uid]
        check(peers and all(r["m_target"]==src and encode_physical(old,r,prev)==frame
                            for j,r,prev,frame in peers), "Different physical peer update")
        encoded, bits, _ = field.encode(command["m_data"]["TargetUnit"])
        peer_records += len(peers)
        found = False
        for j,r,prev,frame in peers:
            if j not in index:
                continue
            entry = index[j]
            offset = entry["offset"]
            check(entry["source_frame_sha256"]==digest(frame) and entry["unit"]==name and entry["bits"]==bits
                  and encoded == payload[offset:offset+len(encoded)], "Existing detached field differs")
            found = True
        matched += int(found)
        later_own += int(any(j>i and r["_userid"]["m_userId"]==uid and r["m_target"]!=src
                             for j,r,prev,frame in items))
        rows.append(command)
        ledger.append([i,tick,27])
        counts[name] += 1
    check((len(rows),matched,peer_records,later_own)==(6,5,7,1), "Peer evidence changed")
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    wire = encode_game_events(rows,p)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows, "Detached order mismatch")
    idx = json.dumps(ledger,separators=(",",":")).encode()
    report = dict(source=SOURCE,baseline=len(parent),ordinary=ordinary,already_included=overlap,
                  terrain_candidates=terrain_cases,added=len(rows),targets=counts,physical_peer_updates=peer_records,
                  matching_detached_orders=matched,later_distinct_own_update=later_own,
                  wire_bytes=len(wire),wire_sha256=digest(wire),index_bytes=len(idx),index_sha256=digest(idx),
                  cast_outcomes_verified=False,synchronization_verified=False,playback_verified=False)
    args.output.mkdir()
    (args.output/"game-inputs.private.bin").write_bytes(wire)
    (args.output/"ordinals.private.json").write_bytes(idx)
    (args.output/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("source","gate","wells","curve","catalogs","issues","updates","fields","parent","output"):
        parser.add_argument(arg,type=Path)
    project(parser.parse_args())
