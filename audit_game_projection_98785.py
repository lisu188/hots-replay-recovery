"""Account for every TEN input and every decoded payload change in a sparse 98785 projection."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import native_row
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE


OPENING = "c50b8e79e9ef5aa20be56dc0abb0df4cfa061b85aeb1c19977e4828b7516380a"
SOURCE_MEMBER = "ea69dd77edd02f3ed2c42a2def1faab6dc4d0eb46da291c44f76bfb49a65eed6"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def changes(old, new, path=()):
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys()):
            where = (*path, key)
            if key not in old:
                yield dict(path=where, action="added", after=new[key])
            elif key not in new:
                yield dict(path=where, action="removed", before=old[key])
            else:
                yield from changes(old[key], new[key], where)
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        for index, (left, right) in enumerate(zip(old, new, strict=True)):
            yield from changes(left, right, (*path, index))
    elif type(old) != type(new) or old != new:
        yield dict(path=path, action="changed", before=old, after=new)


def json_bytes(value):
    if isinstance(value, bytes):
        return {"bytes_hex": value.hex()}
    raise TypeError(type(value).__name__)


def payload(row):
    return {key: value for key, value in row.items() if not key.startswith("_")}


def audit(source, directory, game_hash, ledger_hash, private_delta=None):
    data = (directory / "game-inputs.private.bin").read_bytes()
    ledger_raw = (directory / "ordinals.private.json").read_bytes()
    require(sha256(data).hexdigest() == game_hash and sha256(ledger_raw).hexdigest() == ledger_hash,
            "Projected bytes or ordinal ledger differ from the supplied receipt")
    require(sha256(data[:701]).hexdigest() == OPENING, "Previously validated opening differs")
    ledger = json.loads(ledger_raw)
    require(all(isinstance(row, list) and len(row) == 3 and all(type(n) is int for n in row) for row in ledger),
            "Expected ordinal, absolute loop and event ID in every ledger row")
    ordinals = [r[0] for r in ledger]
    require(ordinals == sorted(set(ordinals)), "Duplicate or unordered source ordinals")
    selected = {i: (tick, kind) for i, tick, kind in ledger}
    old, source_raw = game(source, SOURCE, 41810)
    new = target_protocol()
    require(sha256(source_raw).hexdigest() == SOURCE_MEMBER, "Unexpected original game member")
    named_rows = iter(new.decode_replay_game_events(data))
    native_rows = iter(iter_game_events(data))
    types = {}
    deltas = []
    gaps = []
    prior = source_prior = offset = changed_rows = joined = total = 0
    counts = Counter()
    for ordinal, row in enumerate(old.decode_replay_game_events(source_raw)):
        total += 1
        tick, kind = row["_gameloop"], row["_eventid"]
        width, remainder = divmod(row["_bits"], 8)
        require(not remainder and width > 0 and tick >= source_prior, "Invalid source frame boundary")
        stat = types.setdefault(kind, dict(event=row["_event"].split(".")[-1], admitted=0, missing=0))
        if ordinal not in selected:
            stat["missing"] += 1
            if gaps and gaps[-1][1] == ordinal - 1:
                gaps[-1][1] = ordinal
            else:
                gaps.append([ordinal, ordinal])
        else:
            out = next(named_rows)
            require(selected[ordinal] == (tick, kind) and all(row[k] == out[k] for k in
                    ("_gameloop", "_event", "_eventid", "_userid")), "Original event identity changed")
            source_frame = encode_game_events([{**row, "_gameloop": tick - source_prior}], old)
            require(source_frame == source_raw[offset:offset + width], "Source frame fails exact byte comparison")
            require(native_row(out, prior, new) == next(native_rows).event, "Independent target decoding disagrees")
            diff = list(changes(payload(row), payload(out)))
            if diff:
                changed_rows += 1
                deltas.append({"ordinal": ordinal, "changes": diff})
                for d in diff:
                    field = ".".join("[]" if type(k) is int else k for k in d["path"])
                    counts[f"{kind}/{d['action']}/{field}"] += 1
            stat["admitted"] += 1
            joined += 1
            prior = tick
        offset += width
        source_prior = tick
    require(offset == len(source_raw) and len(ledger) == joined and total == 104257 and source_prior == 19732,
            "Incomplete join or source coverage")
    require(next(named_rows, None) is None and next(native_rows, None) is None, "Unclaimed target frames")
    evidence = dict(omitted_source_ordinal_ranges_inclusive=gaps, changed_source_payloads=deltas)
    private = (json.dumps(evidence, separators=(",", ":"), default=json_bytes) + "\n").encode()
    if private_delta is not None:
        with private_delta.open("xb") as file:
            file.write(private)
    return dict(target_build=98785, source_sha256=SOURCE, source_member_sha256=SOURCE_MEMBER,
                game_sha256=game_hash, ledger_sha256=ledger_hash, game_bytes=len(data), source_inputs=total,
                admitted=joined, omitted=total-joined, admitted_with_changed_payload=changed_rows,
                admitted_with_same_payload=joined-changed_rows, last_projected_loop=prior,
                first_omitted_ordinal=gaps[0][0] if gaps else None, by_event_id=types,
                field_changes=dict(sorted(counts.items())), private_changes_sha256=sha256(private).hexdigest(),
                state_equivalence_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("directory", type=Path)
    cli.add_argument("game_hash")
    cli.add_argument("ledger_hash")
    cli.add_argument("--private-delta", type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2))
