"""Reopen the original and new map and reconstruct their complete expected two-member difference."""

import argparse
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from encoders import encode_tracker_events
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

OLD = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
NEW = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
UNIT = r"Base.StormData\GameData\UnitData.xml"
SCRIPT = "MapScript.galaxy"


def archive(path):
    with closing(MPQArchive(path)) as arc:
        names = read_member(arc, "(listfile)").decode("ascii").splitlines()
        check(len(names) == len(set(names)) == 73, "Content listing differs")
        return {name: read_member(arc, name) for name in names}


def verify(parent, child, source, cohort):
    pinned(parent, 2226033, OLD)
    pinned(child, 2240899, NEW)
    before, after = archive(parent), archive(child)
    check(
        before.keys() == after.keys() and {k for k in before if before[k] != after[k]} == {UNIT, SCRIPT},
        "Unexpected content member edit",
    )
    old, new = ET.fromstring(before[UNIT]), ET.fromstring(after[UNIT])
    check(
        before[UNIT].endswith(b"</Catalog>\r\n")
        and after[UNIT].startswith(before[UNIT].removesuffix(b"</Catalog>\r\n"))
        and after[UNIT].endswith(b"</Catalog>\r\n"),
        "Changed an existing map unit definition",
    )
    additions = list(new)[len(old) :]
    check(
        [x.attrib for x in additions] == [{"id": "TownMoonwellL2"}, {"id": "TownMoonwellL3"}],
        "Wrong units or new parent",
    )
    for r in additions:
        check(
            [(c.tag, c.attrib) for c in r]
            == [
                ("FlagArray", {"index": "Invulnerable", "value": "0"}),
                ("BehaviorArray", {"index": "3", "removed": "1"}),
                ("BehaviorArray", {"index": "4", "removed": "1"}),
            ],
            "Different well fields or old vitals inserted",
        )
    a, b = before[SCRIPT].splitlines(keepends=True), after[SCRIPT].splitlines(keepends=True)
    (deleted,) = [
        i
        for i, line in enumerate(a)
        if line.strip() == b"libGame_gt_TownTownHallKilledMoonwellSearch_Init();"
    ]
    check(a[:deleted] + a[deleted + 1 :] == b, "Different map startup")
    check(
        sum(line.strip() == b"libGame_gt_TownStructureDies_Init();" for line in b) == 1
        and sum(line.strip() == b"libGame_gt_InitializeTownSystem_Init();" for line in b) == 1,
        "Changed the main town registrations",
    )
    result = json.loads(cohort.read_bytes())
    towns = result["source"]["towns"]
    expected = {(q["hall"]["death"]["loop"], q["town"]) for q in towns if q["hall"]["death"]}
    p = load_protocol(41810)
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.tracker.events")
    actual = set()
    offset = previous = 0
    for r in p.decode_replay_tracker_events(raw):
        length, rest = divmod(r["_bits"], 8)
        t = r["_gameloop"]
        check(length > 0 and not rest, "Invalid tracker boundary")
        if r.get("m_eventName") == b"TownStructureDeath":
            (town,) = [v["m_value"] for v in r["m_intData"] if v["m_key"] == b"TownID"]
            check(
                encode_tracker_events([dict(r, _gameloop=t - previous)], p)
                == raw[offset : offset + length],
                "Physical town-ID death differs",
            )
            actual.add((t, town))
        offset += length
        previous = t
    check(
        actual == expected and len(actual) == 6 and offset == len(raw),
        "Source town death IDs disagree with map regions",
    )
    early = [
        q
        for q in towns
        if q["well"]["death"]
        and (not q["hall"]["death"] or q["well"]["death"]["loop"] < q["hall"]["death"]["loop"])
    ]
    late = [
        q
        for q in towns
        if q["well"]["death"]
        and q["hall"]["death"]
        and q["well"]["death"]["loop"] > q["hall"]["death"]["loop"]
    ]
    check(
        len(early) == 7
        and len(late) == 1
        and late[0]["well"]["death"]["loop"] - late[0]["hall"]["death"]["loop"] == 273,
        "Different well/hall ordering",
    )
    names = ("DocumentHeader", "DocumentInfo", "Objects", "Regions", "MapInfo", "t3SyncHeightMap")
    return dict(
        parent_sha256=OLD,
        candidate_sha256=NEW,
        candidate_bytes=child.stat().st_size,
        byte_identical_content_members=71,
        preserved_members={n: digest(after[n]) for n in names},
        source_town_death_stat_id_and_loop_matches=len(actual),
        wells_killed_before_own_hall=len(early),
        wells_killed_after_own_hall=len(late),
        survival_loops_after_own_keep=273,
        changed_unit_types=[n.get("id") for n in additions],
        exact_script_lines_removed=1,
        default_hall_death_and_town_initialization_present=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for n in ("parent", "child", "source", "cohort"):
        cli.add_argument(n, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
