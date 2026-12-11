"""Reproduce the known parts of TEN's dialog reports from their original frame boundaries."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from literal_inputs_98785 import SOURCE, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames


ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
COHORT = "10501fec572550788bc8c89cd3d5c97de0b327331ea7c295cb2d42ba96f47d13"


def partial(row, previous, protocol, button):
    def candidate(control, modifier):
        test = dict(row, m_controlId=control)
        if button is not None:
            test["m_eventData"] = {"MouseEvent": {"m_button": button, "m_metaKeyFlags": modifier}}
        return encode_physical(protocol, test, previous)

    low = candidate(-(1 << 31), 0)
    high = candidate((1 << 31) - 1, 65535)
    check(len(low) == len(high), "Dialog field changes frame size")
    mask = bytes(255 ^ a ^ b for a, b in zip(low, high))
    check(sum(8 - int(m).bit_count() for m in mask) == (32 if button is None else 48),
          "Unexpected variable bits for this event")
    return mask, bytes(b & m for b, m in zip(low, mask))


def scan(path):
    key = digest(path.read_bytes())
    old = key == SOURCE
    proto = load_protocol(41810) if old else target_protocol()
    target = target_protocol()
    with closing(MPQArchive(path)) as arc:
        hdr = proto.decode_replay_header(arc.header["user_data_header"]["content"])
        build = (41810 if old else 98858)
        v = hdr["m_version"]
        check((v["m_build"], v["m_baseBuild"], hdr["m_dataBuildNum"]) == (build,) * 3 and
              (old or hdr["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Different replay build")
        raw = read_member(arc, "replay.game.events")
    rows = []
    roles = defaultdict(Counter)
    counts = Counter()
    buttons = Counter()
    native, physical = [], bytearray()
    for ordinal, (event, prev, frame) in enumerate(iter_frames(proto, raw)):
        if event["_eventid"] != 55:
            continue
        check(frame == encode_physical(proto, event, prev), "Physical dialog bytes differ")
        kind = event["m_eventType"]
        choice, = event["m_eventData"]
        counts[(kind, choice)] += 1
        if not old:
            native.append(native_row(event, prev, proto))
            physical.extend(frame)
        button = None
        if choice == "None" and kind in (6, 7):
            roles[kind][event["m_controlId"]] += 1
        elif choice in ("MouseButton", "MouseEvent") and kind == 0:
            data = event["m_eventData"][choice]
            button = data if old else data["m_button"]
            check(0 <= button < 65536, "Historical button not representable")
            buttons[(button, None if old else data["m_metaKeyFlags"])] += 1
        else:
            check(not old, "Unaccounted source dialog shape")
            continue
        mask, fixed = partial(event, prev, target, button)
        if old:
            rows.append([ordinal, event["_gameloop"], prev, event["_userid"]["m_userId"], kind,
                         event["m_controlId"], mask.hex(), fixed.hex()])
        else:
            check(len(frame) == len(mask) and bytes(a & m for a, m in zip(frame, mask)) == fixed,
                  "Held-out physical frame disagrees with known fields")
    if not old and native:
        check(native_encode(native) == physical, "Native dialog encoding differs from physical frames")
    return key, dict(bytes=path.stat().st_size, shapes=[[k, c, n] for (k,c),n in sorted(counts.items())],
                     buttons=[[b, f, n] for (b,f),n in sorted(buttons.items())],
                     enter=sorted(roles[6].items()), exit=sorted(roles[7].items())), rows


def generate(source, controls, output, workers):
    check(not output.exists() and digest(source.read_bytes()) == SOURCE and source.stat().st_size == 635140,
          "Use original TEN and a fresh destination")
    check(len(controls) == 17 and digest(("\n".join(sorted(digest(p.read_bytes()) for p in controls))+"\n").encode())
          == COHORT, "Wrong 98858 cohort")
    with ProcessPoolExecutor(workers) as pool:
        original, *refs = list(pool.map(scan, [source, *controls]))
    _, stats, rows = original
    check(len(rows) == 313 and stats["shapes"] == [[0,"MouseButton",1],[6,"None",156],[7,"None",156]],
          "Unexpected original dialog family")
    wire = (json.dumps(rows, separators=(",",":"))+"\n").encode()
    unknown = sum(8 - b.bit_count() for r in rows for b in bytes.fromhex(r[-2]))
    total = sum(len(bytes.fromhex(r[-2])) * 8 for r in rows)
    report = dict(build=98858, root=ROOT, source=SOURCE, source_measurements=stats,
                  target_controls={k:s for k,s,_ in sorted(refs)}, original_dialog_events=len(rows),
                  known_bits=total-unknown, unknown_bits=unknown, full_input_events=0,
                  partial_ledger_sha256=digest(wire), partial_ledger_bytes=len(wire))
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"dialog"
        stage.mkdir()
        (stage/"dialog-fields.private.json").write_bytes(wire)
        # Match the byte format already used in the archived Windows checkpoint on every host.
        receipt_text = json.dumps(report,indent=2)+"\n"
        (stage/"receipt.json").write_bytes(receipt_text.replace("\n","\r\n").encode())
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source","output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("controls", nargs="+", type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    result = generate(args.source, args.controls, args.output, args.workers)
    print(json.dumps({k:result[k] for k in ("original_dialog_events","known_bits","unknown_bits","full_input_events")}))
