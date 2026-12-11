"""Rebuild TEN's message member from the original and audit its 98858 physical witnesses."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from encoders import encode_message_events
from literal_inputs_98785 import pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED, control, frame_offsets
from opening_birth_wire import target_protocol
from predict_camp_captures import MAP, SOURCE
from project_custom_details_98785 import PROFILES, check, protocol
from project_resource_setup_98785 import render
from rebuild_messages_98785 import GEOMETRY, MEMBER, SLOT_FIELDS, STOCK_DRAGON, read_case, validate_pings
from well_resources_98785 import WELLS

DETAILS = "dd0aeb285d8306d7f28c4630f9563c83a4bc7a9c04406ffd4fd1105debfe87bf"
SETUP = "4e63e4e1ababb24c5d36a052102f2f383f23ba932c7c0d9bbe979afd23a850b7"


def build(source, old_map, candidate, resources, replays):
    p = target_protocol()
    original, rows, counts, details, slots = read_case(source, SOURCE, PROFILES[41810][2], 41810)
    check(counts == {0:15, 1:49, 2:91} and sha256(original).hexdigest() == MEMBER, "Unexpected TEN messages")
    players = details["m_playerList"]
    projected = p.decode_replay_details(pinned(resources/"details.private.bin", 1165, DETAILS))
    parts = json.loads(pinned(resources/"setup-parts.private.json", 8594, SETUP))
    old_handle = b"s2ma\0\0EU" + bytes.fromhex(MAP)
    new_handle = old_handle[:8] + bytes.fromhex(WELLS)
    check(details["m_cacheHandles"][-1] == old_handle and projected["m_cacheHandles"][-1] == new_handle
          and projected["m_playerList"] == players and len(players) == 10, "Details roster or map changed")
    for word in (0, 0xffffffff):
        state = p.decode_replay_initdata(render(parts, word))["m_syncLobbyState"]
        check([tuple(s[k] for k in SLOT_FIELDS) for s in state["m_lobbyState"]["m_slots"]] == slots
              and state["m_gameDescription"]["m_cacheHandles"] == projected["m_cacheHandles"]
              and state["m_gameDescription"]["m_modFileSyncChecksum"] == word, "Projected lobby changed")
    humans = {uid:(team, control_id, observe, working) for uid,team,control_id,observe,working in slots
              if uid is not None}
    check(len(slots) == 16 and len(humans) == 10 and all(s[1:3] == (2,0) for s in humans.values())
          and set(humans.values()) == {tuple(r[k] for k in SLOT_FIELDS[1:]) for r in players}
          and all(r["_userid"]["m_userId"] in humans for r in rows), "Messages have unbound senders")
    check(sha256(old_map.read_bytes()).hexdigest() == MAP, "Wrong original map")
    pinned(candidate, 2240899, WELLS)
    with closing(MPQArchive(old_map)) as a, closing(MPQArchive(candidate)) as b:
        for key,digest in GEOMETRY.items():
            member = read_member(a,key)
            check(sha256(member).hexdigest() == digest and member == read_member(b,key), "Map geometry changed")
            if key == "MapInfo":
                width, height = unpack_from("<II", member, 16)
    check((width, height) == (248,208) and validate_pings(rows,width,height) == 49, "TEN ping coordinates differ")

    controls, witnesses = [], {}
    native_counts = Counter()
    native_pings = 0
    for replay in replays:
        ref, native = control(replay, p)
        controls.append(ref["sha256"])
        native_counts.update(ref["message_kinds"])
        check(ref["handles"][-1] == (old_handle[:8] + bytes.fromhex(STOCK_DRAGON)).hex(),
              "Unexpected Dragon Shire map")
        native_pings += validate_pings(native, width, height)
        start = 0
        for index,row in enumerate(native):
            kind = row["_eventid"]
            end = start + row["_bits"]//8
            if kind in counts and (kind not in witnesses or ref["sha256"] < witnesses[kind]["replay_sha256"]):
                witnesses[kind] = dict(replay_sha256=ref["sha256"], ordinal=index, start_byte=start, end_byte=end)
            start = end
        check(start == ref["message_bytes"], "Incomplete native offsets")
    check(len(controls) == len(EXPECTED) and set(controls) == set(EXPECTED) and counts.keys() <= witnesses.keys(),
          "Insufficient physical reference recordings or message kinds")
    wire = encode_message_events(rows, p)
    rec = list(p.decode_replay_message_events(wire))
    check(rec == rows and wire == original, "Target representation changed")
    ledger = []
    for idx, (row,(begin,end)) in enumerate(zip(rec, list(frame_offsets(wire, rec)), strict=True)):
        ledger.append(dict(ordinal=idx, loop=row["_gameloop"], event=row["_eventid"], start_byte=begin,
                           end_byte=end, frame_sha256=sha256(wire[begin:end]).hexdigest()))
    ledger_bytes = (json.dumps(ledger, separators=(",",":"))+"\n").encode()
    report = dict(source_build=41810, source_sha256=SOURCE, source_schema_sha256=protocol(41810).recovery_schema_sha256,
                  target_build=BUILD, target_root=ROOT, target_decoder_schema=96477,
                  target_schema_sha256=p.recovery_schema_sha256, member="replay.message.events",
                  source_map_sha256=MAP, custom_map_sha256=WELLS, projected_details_sha256=DETAILS,
                  setup_fragments_sha256=SETUP, geometry_sha256=GEOMETRY, map_bounds=[width,height],
                  player_rows=len(players), setup_slots=len(slots), distinct_senders=len({r["_userid"]["m_userId"] for r in rows}),
                  messages=len(rec), bytes=len(wire), sha256=sha256(wire).hexdigest(), counts=dict(sorted(counts.items())),
                  first_loop=rec[0]["_gameloop"], last_loop=rec[-1]["_gameloop"], private_ledger_sha256=sha256(ledger_bytes).hexdigest(),
                  controls=sorted(controls), native_counts=dict(sorted(native_counts.items())),
                  native_physical_witness_by_kind=dict(sorted(witnesses.items())), native_dragon_pings_in_bounds=native_pings,
                  source_equal=True, offline_complete_message_member=True)
    return wire, ledger_bytes, report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "original_map", "candidate", "resources"):
        cli.add_argument(name, type=Path)
    cli.add_argument("replays", type=Path, nargs=5)
    cli.add_argument("--private-output", type=Path, required=True)
    cli.add_argument("--report", type=Path, required=True)
    args = cli.parse_args()
    wire, ledger, report = build(args.source,args.original_map,args.candidate,args.resources,sorted(args.replays))
    args.private_output.mkdir(exist_ok=False)
    (args.private_output/"replay.message.events").write_bytes(wire)
    (args.private_output/"message-offsets.private.json").write_bytes(ledger)
    args.report.write_bytes((json.dumps(report,indent=2)+"\n").encode())
