"""Verify physical target snapshot links across explicit orders and independent updates."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from click_controls_98858 import BUILD, CONTROLS, ROOT
from command_authored_xy import get_target
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_issues_98785 import identity


NAMES = {"TownTownHallL2", "TownMoonwellL2", "HeroAnubarak", "HeroFaerieDragon",
         "HeroGreymane", "HeroKaelthas", "HeroNova"}


def scan(path, protocol):
    key = digest(path.read_bytes())
    pinned(path, CONTROLS[key], key)
    with closing(MPQArchive(path)) as arc:
        header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (BUILD,) * 3 and
              header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong native input")
        raw = read_member(arc, "replay.game.events")
        tracker = list(protocol.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
    states, owners = timeline(tracker), OwnerHistory(tracker)
    links = defaultdict(set)
    roles = defaultdict(Counter)
    reverse = defaultdict(set)
    for row, previous, frame in iter_frames(protocol, raw):
        snapshot = get_target(row)
        if not snapshot:
            continue
        ident = identity(row["_gameloop"], snapshot["m_tag"], states, owners, 22)
        if not ident or tuple(snapshot[k] for k in OWNER_FIELDS) != ident[2]:
            continue
        name, link = ident[1], snapshot["m_snapshotUnitLink"]
        reverse[link].add(name)
        if name not in NAMES:
            continue
        check(encode_physical(protocol, row, previous) == native_encode([native_row(row, previous, protocol)]) == frame,
              "Independent physical snapshot differs")
        links[name].add(link)
        if row["_eventid"] == 105:
            roles[name]["updates"] += 1
        elif row["_eventid"] == 27:
            role = "explicit" if row["m_abil"] is not None else "implicit"
            roles[name][role] += 1
            if (snapshot["m_targetUnitFlags"], snapshot["m_timer"]) == (111, 0):
                roles[name][role + "_flags111_timer0"] += 1
        else:
            raise ValueError("Unexpected snapshot event kind")
    return key, links, roles, reverse


def collect(paths):
    protocol = target_protocol()
    all_links, all_roles, back = defaultdict(set), defaultdict(Counter), defaultdict(set)
    controls = {}
    for path in paths:
        key, links, roles, reverse = scan(path, protocol)
        check(key not in controls, "Duplicate control")
        controls[key] = {n: dict(sorted(c.items())) for n, c in sorted(roles.items())}
        for name, ids in links.items():
            all_links[name].update(ids)
            all_roles[name].update(roles[name])
        for link, names in reverse.items():
            back[link].update(names)
    check(controls.keys() == CONTROLS.keys(), "Incomplete current controls")
    resolved = {}
    for name, values in sorted(all_links.items()):
        check(len(values) == 1, "Conflicting unit links")
        link, = values
        check(back[link] == {name}, "Ambiguous unit alias")
        resolved[name] = dict(link=link, roles=dict(sorted(all_roles[name].items())))
    return dict(build=BUILD, root=ROOT, references=dict(sorted(controls.items())), targets=resolved)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("controls", nargs="+", type=Path)
    cli.add_argument("--report", required=True, type=Path)
    args = cli.parse_args()
    args.report.write_text(json.dumps(collect(args.controls), indent=2) + "\n", encoding="utf-8")
