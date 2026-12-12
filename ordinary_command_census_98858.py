"""Audit successful ordinary command lifetimes, keeping unresolved admission explicit."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from closed_point_controls_98858 import physical, table
from key_lifecycle_98858 import OVERLAY, starts
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from order_exposure_98858 import RESET, target
from single_prefix_98858 import REPORT

BASE = (3852247, "b3d40c39f2e3d3c384c2964746a8a3d9c495fae3e794162e936fc74402b10380")


def measure_user(rows):
    """Count ordinary keys, stop tracking a key on a reissue, close or external boundary."""
    live, retired = {}, set()
    counts = Counter()
    seen = set()
    previous = None
    closes = []
    for kind, key, ordinary in rows:
        if kind in RESET:
            previous = None
            closes.clear()
            counts["open_at_boundary"] += len(live)
            live.clear()
            retired.clear()
            seen.clear()
        elif kind == 27:
            if key in live:
                counts["reissued_while_open"] += 1
                del live[key]
            if key in retired:
                counts["reissued_after_close"] += 1
                retired.remove(key)
            if ordinary:
                # The predictor sees two ordinary boundaries and counts closes.
                # Use their keys only to score the single-close result.
                if previous is not None:
                    if len(closes) == 1:
                        counts["single_between"] += 1
                        counts["wrong_single"] += int(closes[0] != previous)
                    elif closes:
                        counts["multiple_between"] += 1
                    else:
                        counts["no_close_between"] += 1
                previous = key
                closes.clear()
                counts["ordinary"] += 1
                if key in seen:
                    counts["returning_ordinary"] += 1
                live[key] = False
                counts["max_open"] = max(counts["max_open"], len(live))
            seen.add(key)
        elif kind in (103,104,105):
            if kind == 103 and previous is not None:
                closes.append(key)
            if key in retired:
                counts["close_after_close" if kind == 103 else "update_after_close"] += 1
            if key not in live:
                continue
            if kind == 103:
                counts["closed"] += 1
                counts["closed_with_updates"] += int(live.pop(key))
                retired.add(key)
            else:
                counts["point" if kind == 104 else "unit"] += 1
                live[key] = True
    counts["open_at_end"] = len(live)
    check(counts["ordinary"] == counts["closed"] + counts["open_at_boundary"] +
          counts["reissued_while_open"] + counts["open_at_end"], "Unbalanced command census")
    return counts


def merge(parts):
    result = Counter()
    for part in parts:
        depth = max(part["max_open"], result["max_open"])
        result.update(part)
        result["max_open"] = depth
    return result


def events(uid, rows, raw):
    for row in rows:
        _, _, kind, key, _, state = row[:6]
        ordinary = False
        if kind == 27:
            ordinary = target(raw, row, uid) is not None
        elif kind == 103:
            check(state == 0, "Other manager state")
            physical(raw, row, uid, False)
        elif kind in (104,105):
            target(raw, row, uid)
        yield kind, key, ordinary


def inspect(job):
    key, path, index, proof = job
    meta, users, fingerprint = table(index)
    build = 98785 if proof["group"] == "98785" else 98858
    check(meta["replay"] == key == digest(path.read_bytes()) and meta["size"] == path.stat().st_size
          and meta["build"] == build and meta["game"] == proof["game"] and
          fingerprint == proof["index"], "Changed recording or frame inventory")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw) == meta["game"], "Changed game data")
    return build, key, merge(measure_user(events(int(u), rows, raw)) for u, rows in users.items())


def sparse(path, overlay):
    with ZipFile(BytesIO(pinned(path, *(OVERLAY if overlay else BASE)))) as archive:
        if overlay:
            raw = archive.read("conditional-game-inputs.bin")
            ordinals = starts(json.loads(archive.read("source-to-output.json")), 41732)
        else:
            raw = archive.read("game/sparse-game-inputs.bin")
            ordinals = [i for i,*_ in json.loads(archive.read("game/source-ordinals.json"))]
    protocol = target_protocol()
    users = defaultdict(list)
    tick = 0
    for _, row, frame in zip(ordinals, protocol.decode_replay_game_events(raw), iter_game_events(raw), strict=True):
        check(native_row(row, tick, protocol) == frame.event, "Wire disagreement")
        tick, kind = row["_gameloop"], row["_eventid"]
        if kind == 103:
            check(row["m_state"] == 0, "Unexpected manager")
        ordinary = (kind == 27 and row["m_cmdFlags"] == 0x80108 and
                    all(row[k] is None for k in ("m_abil","m_otherUnit","m_unitGroup","m_vector")) and
                    next(iter(row["m_data"])) in ("TargetPoint","TargetUnit"))
        users[row["_userid"]["m_userId"]].append((kind, row.get("m_sequence"), ordinary))
    return merge(measure_user(rows) for rows in users.values())


def audit(paths, original, additional, fresh, holdout, previous, baseline, conditional, workers):
    files = json.loads(paths.read_bytes())
    raw = previous.read_bytes()
    check(digest(raw)==REPORT, "Different controls")
    records = json.loads(raw)["controls"]
    check(records.keys()|{SOURCE} == files.keys() and SOURCE not in records, "Recording inventory mismatch")
    jobs = []
    for key, proof in sorted(records.items()):
        group = proof["group"]
        if group != "41810":
            folder = {"holdout":holdout, "final6":fresh, "additional10":additional}.get(group,original)
            jobs.append((key, Path(files[key]), folder/(key+".private.z"), proof))
    by_build = defaultdict(dict)
    with ProcessPoolExecutor(workers) as pool:
        for build, key, result in pool.map(inspect,jobs):
            by_build[build][key] = result
    summary = {str(k):merge(v.values()) for k,v in by_build.items()}
    summary["base25293"] = sparse(baseline,False)
    summary["conditional41732"] = sparse(conditional,True)
    check(len(by_build[98785]) == 14 and len(by_build[98858]) == 57, "Wrong cohort")
    print(json.dumps(summary))
    return dict(summary=summary, recordings=by_build, source=SOURCE,
                runtime_lifetimes_verified=False, promoted_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","baseline","conditional","output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = audit(**args)
    encoded = (json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode()
    with out.open("xb") as f:
        f.write(encoded)
