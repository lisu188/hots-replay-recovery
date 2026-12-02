"""Verify the new unit commands against original frame bytes and the preceding sparse stream."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, native_row
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def digest(data):
    return sha256(data).hexdigest()


def physical(raw, protocol):
    offset = previous = 0
    for row in protocol.decode_replay_game_events(raw):
        size, remainder = divmod(row.pop("_bits"), 8)
        end = offset + size
        tick = row["_gameloop"]
        check(not remainder and offset < end <= len(raw) and tick >= previous, "Frame bounds differ")
        yield row, previous, raw[offset:end]
        previous, offset = tick, end
    check(offset == len(raw), "Trailing data")


def ledger(folder, protocol):
    wire = (folder / "game-inputs.private.bin").read_bytes()
    indices = json.loads((folder / "ordinals.private.json").read_bytes())
    rows = {}
    for (i, t, k), (r, prev, frame), native in zip(
        indices, physical(wire, protocol), iter_game_events(wire), strict=True
    ):
        check(
            i not in rows and (t, k) == (r["_gameloop"], r["_eventid"]), "Duplicate or mismatched ordinal"
        )
        check(native_row(r, prev, protocol) == native.event, "Native target frame differs")
        rows[i] = r, prev, frame
    check(list(rows) == sorted(rows), "Ordinals out of order")
    return wire, rows


def verify(source, parent, target, receipt):
    result = json.loads(receipt.read_bytes())
    report = result["game"]
    for name in ("game-inputs.private.bin", "ordinals.private.json", "additions.private.json"):
        raw = (target / name).read_bytes()
        check(report["files"][name] == {"bytes": len(raw), "sha256": digest(raw)}, "Output receipt differs")
    check(digest(source.read_bytes()) == result["source_sha256"], "Source archive differs")
    target_protocol_instance = target_protocol()
    parent_wire, old = ledger(parent, target_protocol_instance)
    target_wire, new = ledger(target, target_protocol_instance)
    check(digest(parent_wire) == report["parent_sha256"] and old.keys() <= new.keys(), "Parent lost")
    check(all(old[i][0] == new[i][0] for i in old), "Parent event mutated")
    recovered = encode_game_events([new[i][0] for i in old], target_protocol_instance)
    check(recovered == parent_wire, "Could not recover parent's exact wire")
    entries = json.loads((target / "additions.private.json").read_bytes())
    delta = {d["ordinal"]: d for d in entries}
    check(
        len(delta) == len(entries) and set(new) - set(old) == delta.keys(),
        "Delta and parent overlap or differ",
    )
    counts = Counter()
    source_protocol = load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        original_wire = arc.read_file("replay.game.events")
    for i, (src, prev_src, src_frame) in enumerate(physical(original_wire, source_protocol)):
        if i not in delta:
            continue
        record = delta[i]
        out, prev_out, out_frame = new[i]
        check(
            record["event"] == out and record["source_enclosing_sha256"] == digest(src_frame),
            "Source association differs",
        )
        check(
            encode_game_events([{**src, "_gameloop": src["_gameloop"] - prev_src}], source_protocol)
            == src_frame,
            "Source physical frame differs",
        )
        check(
            native_encode([native_row(out, prev_out, target_protocol_instance)]) == out_frame,
            "Target physical frame differs",
        )
        a = src["m_data"]["TargetUnit"]
        b = out["m_data"]["TargetUnit"]
        slot, generation = divmod(a["m_tag"], 1 << 18)
        link = result["references"][record["unit"]]["link"]
        check(
            b == {**a, "m_tag": (slot << 22) | generation, "m_snapshotUnitLink": link},
            "Snapshot or tag differs",
        )
        check(
            (b["m_targetUnitFlags"], b["m_timer"]) == (111, 0)
            and src["_eventid"] == 27
            and src["m_sequence"] > 0,
            "Unexpected command shape",
        )
        if record["kind"] == "explicit":
            ability = {"m_abilLink": 166, "m_abilCmdIndex": 0, "m_abilCmdData": None}
            check(src["m_abil"] == ability and src["m_cmdFlags"] == 0x100, "Unexpected source ability")
            target_ability = {**ability, "m_abilLink": 199}
            flags = 0x2100100
        else:
            check(
                record["kind"] == "implicit" and src["m_abil"] is None and src["m_cmdFlags"] == 0x100108,
                "Unexpected implicit issue",
            )
            target_ability = None
            flags = 0x80108
        check(
            out
            == {
                **src,
                "m_abil": target_ability,
                "m_cmdFlags": flags,
                "m_data": {"TargetUnit": b},
                "m_vector": None,
            },
            "User, loop, numeric sequence, or payload differs",
        )
        counts[record["kind"]] += 1
    check(
        counts.total() == len(delta) == report["new_issues"] and len(new) == report["projected_inputs"],
        "Counts differ",
    )
    return {
        "parent_rows": len(old),
        "implicit": counts["implicit"],
        "explicit": counts["explicit"],
        "output_rows": len(new),
        "bytes": len(target_wire),
        "sha256": digest(target_wire),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "parent", "target", "receipt"):
        cli.add_argument(key, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
