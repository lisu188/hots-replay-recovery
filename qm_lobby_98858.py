"""Verify TEN's queue and compare physical matchmaking controls without exposing player data."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import takewhile
import json
from pathlib import Path

from battlelobby_attribute_layer import crosscheck_attributes, decode_layer
from encoders import encode_tracker_events
from literal_inputs_98785 import check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from public_qm_fixtures import CASES


ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
DATASET = "10501fec572550788bc8c89cd3d5c97de0b327331ea7c295cb2d42ba96f47d13"
FIELDS = (3009, 4010, 4018)


def inspect(path):
    p = target_protocol()
    fingerprint = sha256(path.read_bytes()).hexdigest()
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        build = version["m_build"]
        check((version["m_baseBuild"],header["m_dataBuildNum"]) == (build,build), "Mixed build header")
        if build == 98858:
            check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong current content root")
        else:
            p = load_protocol(build)
        details = p.decode_replay_details(read_member(arc,"replay.details"))
        raw_attrs = read_member(arc,"replay.attributes.events")
        attrs = p.decode_replay_attributes_events(raw_attrs)
        raw_init = read_member(arc,"replay.initData")
        lobby = p.decode_replay_initdata(raw_init)["m_syncLobbyState"]
        raw = read_member(arc,"replay.tracker.events")
        battle = read_member(arc,"replay.server.battlelobby") if fingerprint == SOURCE else None
    fields = {k:attrs["scopes"][16].get(k, []) for k in FIELDS}
    check(all(len(rows) == 1 and rows[0]["namespace"] == 999 for rows in fields.values()), "Missing global mode")
    values = {k:rows[0]["value"].decode("ascii") for k,rows in fields.items()}
    options = lobby["m_gameDescription"]["m_gameOptions"]
    first = list(takewhile(lambda r:r["_gameloop"] == 0,p.decode_replay_tracker_events(raw)))
    bits = sum(r["_bits"] for r in first)
    check(bits > 0 and bits%8 == 0 and encode_tracker_events(first,p) == raw[:bits//8], "Opening bytes differ")
    setups = [r for r in first if r["_eventid"] == 9]
    check(len(setups) == len({r["m_playerId"] for r in setups}) == len(details["m_playerList"]) == 10,
          "Different initial player setup")
    report = dict(sha256=fingerprint, bytes=path.stat().st_size, build=build, map=details["m_title"].decode(),
                  attributes=values, attribute_member_sha256=sha256(raw_attrs).hexdigest(),
                  matchmaking=options["m_amm"], cooperative=options["m_cooperative"],
                  has_amm_id="m_ammId" in options, amm_id=options.get("m_ammId"),
                  physical_prefix_bytes=bits//8, opening_sha256=sha256(raw[:bits//8]).hexdigest(),
                  setup_players=len(setups), draft_events=sum(r["_eventid"] in (13,14,15) for r in first),
                  init_member_sha256=sha256(raw_init).hexdigest())
    if battle is not None:
        layer = decode_layer(battle,"legacy-10")
        cross = crosscheck_attributes(layer,attrs)
        check(cross["values_matched"] == 428, "Original attribute count differs")
        tables = {(a.namespace,a.identifier):a.values for a in layer.attributes}
        selected = {}
        for choice in layer.selections:
            if choice.namespace == 999 and choice.identifier in FIELDS and choice.choice.tag == 0:
                [(index, _)] = choice.choice.values
                selected[choice.identifier] = tables[999,choice.identifier][index].to_bytes(4,"big").strip(b"\0").decode()
        check(selected == values, "Source mode differs in the physical BattleLobby member")
        report.update(battlelobby_selected=selected, battlelobby_member_sha256=sha256(battle).hexdigest(),
                      total_attribute_assignments_cross_checked=428)
    return report


def verify(source, older, controls):
    ten = inspect(source)
    check(ten["sha256"] == SOURCE and (ten["build"],ten["bytes"],ten["map"]) == (41810,635140,"Dragon Shire")
          and ten["attributes"] == {3009:"Amm",4010:"stan",4018:"fcfs"} and ten["matchmaking"] and
          not ten["cooperative"] and not ten["has_amm_id"] and not ten["draft_events"], "Different source mode")
    earlier = [inspect(p) for p in older]
    check({r["sha256"] for r in earlier} == {CASES[0][1], CASES[1][1]} and
          all(r["matchmaking"] and r["amm_id"] == 50001 and r["attributes"][3009] == "Amm"
              and not r["cooperative"] for r in earlier), "Different older queue")
    recent = sorted((inspect(p) for p in controls), key=lambda r:r["sha256"])
    hashes = [r["sha256"] for r in recent]
    check(sha256(("\n".join(hashes)+"\n").encode()).hexdigest()==DATASET and len(set(hashes))==17
          and all(r["build"]==98858 for r in recent), "Different current corpus")
    count = sum(r["matchmaking"] and r["attributes"][3009]=="Amm" and r["amm_id"]==50001 for r in recent)
    return dict(target_build=98858, root=ROOT, source=ten, older_quick_match=earlier, current=recent,
                current_matching_50001=count, current_queue_attributes=dict(Counter(r["attributes"][3009]
                for r in recent)), target_mode_id_confirmed_by_current_recording=bool(count))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("older",type=Path,nargs=2)
    cli.add_argument("controls",type=Path,nargs="+")
    cli.add_argument("--report",type=Path,required=True)
    args = vars(cli.parse_args())
    report = args.pop("report")
    report.write_text(json.dumps(verify(**args),indent=2)+"\n",encoding="utf-8")
