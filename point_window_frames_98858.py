"""Index per-user physical command histories for independent, masked replay tests."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
import argparse
import json
import zlib

from bounded_point_sequences_98858 import BREAKS, FAMILY
from implicit_point_issues import eligible
from literal_inputs_98785 import ROOT_KEY, SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import HISTORICAL


def collect(job):
    key, path, output, expected_size = job
    body = path.read_bytes()
    check(len(body) == expected_size and digest(body) == key, "Wrong recording")
    old = key == SOURCE or key in HISTORICAL
    protocol = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        build = v["m_build"]
        check(v["m_baseBuild"] == head["m_dataBuildNum"] == build and
              (build == 41810 if old else build in (98785, 98858) and
               head["m_ngdpRootKey"]["m_data"].hex() == {98785:ROOT_KEY, 98858:ROOT}[build]),
              "Wrong replay version or root")
        raw = read_member(arc, "replay.game.events")
    histories = defaultdict(list)
    offset = 0
    for ordinal, (event, prior, frame) in enumerate(iter_frames(protocol, raw)):
        kind = event["_eventid"]
        if kind in FAMILY or kind in BREAKS:
            user = event["_userid"]["m_userId"]
            flag = event.get("m_cmdFlags") if eligible(event) else None
            histories[user].append([ordinal, event["_gameloop"], kind, event.get("m_sequence"),
                                    flag, event.get("m_state"), offset, len(frame), prior])
        offset += len(frame)
    check(offset == len(raw), "Incomplete recording")
    meta = dict(build=build, replay=key, size=len(body), game=digest(raw))
    packet = json.dumps([meta, histories], separators=(",", ":")).encode()
    with (output / (key + ".private.z")).open("xb") as f:
        f.write(zlib.compress(packet, 1))
    return meta


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("paths", type=Path, help="Local JSON mapping SHA-256 to private replay path")
    cli.add_argument("output", type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    args.output.mkdir()
    controls = json.loads((Path(__file__).parent /
                           "observations/talent-evidence-29-98858.json").read_bytes())["captures"]
    paths = {k:Path(v) for k,v in json.loads(args.paths.read_bytes()).items()}
    check(controls.keys() <= paths.keys() and SOURCE in paths, "Missing current controls or original")
    jobs = [(k,p,args.output,controls[k]["bytes"] if k in controls else p.stat().st_size)
            for k,p in paths.items()]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for record in pool.map(collect, jobs):
            print(record["build"], record["replay"][:9], flush=True)
