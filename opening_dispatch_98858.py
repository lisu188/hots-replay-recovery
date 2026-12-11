"""Compare the recovered CRC dispatch model with independent 98858 recordings through loop 64."""
import argparse
from contextlib import closing
import json
from pathlib import Path

from first_sync_dispatch_98785 import TEN_KINDS, participants, summarize_rows, trace
from dispatch_group_source import player_groups, predict
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from opening_birth_wire import target_protocol
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from well_resources_98785 import WELLS

PREFIX = "438cba8bf1d5ab43c2486f7858e300125fc1a2008902976be4bdbef29f2a390a"


def controls(paths, p):
    results = {}
    for path in paths:
        identity = digest(path.read_bytes())
        check(EXPECTED.get(identity) == path.stat().st_size and identity not in results, "Unexpected replay")
        with closing(MPQArchive(path)) as arc:
            header = p.decode_replay_header(arc.header["user_data_header"]["content"])
            version = header["m_version"]
            check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"]) == (BUILD,)*3 and
                  header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong target")
            _, users, observers = participants(arc,p)
            rows, _ = summarize_rows(read_member(arc,"replay.game.events"),p,"target")
            raw = read_member(arc,"replay.sync.events")
        marks = decode_sync(raw)
        check(encode_sync(marks) == raw and marks[0].gameloop == 64, "First native marker differs")
        result = dict(rows=len(rows),observers=len(observers),players=len(users))
        if not observers and len(users) == 10 and all(r[2] == 16 or r[2] in users for r in rows):
            residuals = {}
            for label,kinds in (("all_file_events",None),("ten_six_classes",TEN_KINDS)):
                for end in (63,64):
                    model = trace(rows,users,kinds,end)
                    residuals[f"{label}_through_{end}"] = marks[0].value_u16 ^ model["folded16"]
            result["residuals"] = residuals
        results[identity] = result
    check(results.keys() == EXPECTED.keys(), "Incomplete reference cohort")
    return dict(sorted(results.items()))


def report(source, gate, wells, prefix, paths):
    p = target_protocol()
    old = load_protocol(41810)
    pinned(source,635140,SOURCE)
    pinned(gate,2149576,GATE_MAP)
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(gate)) as a, closing(MPQArchive(wells)) as b:
        check(read_member(a,"MapInfo") == read_member(b,"MapInfo"), "Map group assignments changed")
    with closing(MPQArchive(source)) as arc:
        slots, users, observers = participants(arc,old)
        before, extent = summarize_rows(read_member(arc,"replay.game.events"),old,"source")
        original_sync = read_member(arc,"replay.sync.events")
    marks = decode_sync(original_sync)
    check(len(marks) == 308 and marks[0].gameloop == 64 and encode_sync(marks) == original_sync, "Source markers differ")
    check(not observers and {u:g for u,_,g in predict(player_groups(gate,41810),slots)} == users
          and len(users) == 10, "Group assignments differ")
    rows, target_extent = summarize_rows(pinned(prefix,671,PREFIX),p,"target")
    check([r[:3] for r in rows] == [r[:3] for r in before] and len(rows) == 30 and target_extent == 671,
          "Different source-bound prefix")
    cases = controls(paths,p)
    valid = [case["residuals"] for case in cases.values() if "residuals" in case]
    tests = {}
    for label in (valid[0] if valid else ()):
        values = [v[label] for v in valid]
        tests[label] = dict(samples=len(values),matches=values.count(0),
                            equal_corrections=sum(v==other for i,v in enumerate(values) for other in values[:i]),
                            same_map_pairs=len(values)*(len(values)-1)//2)
    return dict(target_build=BUILD,root=ROOT,source_sha256=SOURCE,map_sha256=WELLS,
                source_opening_bytes=extent,source_markers=len(marks),conditional_opening_sha256=PREFIX,
                model_raw_seed=0xffffffff, model_admission="all physical file rows with loop <= 64",
                model_frame="little-endian uint32 loop, uint8 player group, uint32 standalone payload CRC32",
                conditional_input_rows=len(rows),conditional_ten_through64=trace(rows,users),
                target_markers_verified=0,controls=cases,native_shortcut_tests=tests)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","prefix"):
        cli.add_argument(key,type=Path)
    cli.add_argument("replays",nargs=5,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    a = cli.parse_args()
    result = report(a.source,a.gate,a.wells,a.prefix,a.replays)
    a.report.write_bytes((json.dumps(result,indent=2)+"\n").encode())
