"""Rebuild a 98858 sparse game member solely from TEN and its per-ordinal field-change ledger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, check
from opening_birth_wire import target_protocol


def unhex(value):
    if isinstance(value, dict):
        if set(value) == {"hex"}:
            return bytes.fromhex(value["hex"])
        return {k:unhex(v) for k,v in value.items()}
    if isinstance(value, list):
        return [unhex(v) for v in value]
    return value


def edit(row, diff):
    path, operation, *values = diff
    tokens = re.findall(r"[A-Za-z_]\w*|\[\d+\]", path)
    check("".join(("." if i and not t.startswith("[") else "")+t for i,t in enumerate(tokens)) == path
          and tokens and not tokens[0].startswith("_"), "Invalid payload field path")
    keys = [int(t[1:-1]) if t.startswith("[") else t for t in tokens]
    node = row
    for key in keys[:-1]:
        node = node[key]
    key = keys[-1]
    if operation == "added":
        check(isinstance(node,dict) and key not in node and len(values)==1, "Invalid added field")
        node[key] = unhex(values[0])
    elif operation == "removed":
        check(isinstance(node,dict) and len(values)==1 and node[key]==unhex(values[0]), "Invalid removed field")
        del node[key]
    else:
        check(operation=="changed" and len(values)==2 and node[key]==unhex(values[0]), "Invalid source value")
        node[key] = unhex(values[1])


def verify(source, backup):
    old, source_wire = game(source, SOURCE, 41810)
    with ZipFile(backup) as z:
        manifest = json.loads(z.read("manifest.json"))
        declared = manifest["files"]
        check(set(z.namelist()) == set(declared)|{"manifest.json"}, "Unexpected archive member")
        for name, metadata in declared.items():
            data = z.read(name)
            check(len(data)==metadata["bytes"] and sha256(data).hexdigest()==metadata["sha256"],
                  "Invalid checkpoint member")
        lines = z.read("game/all-source-inputs.jsonl").splitlines()
        original_stream = z.read("game/sparse-game-inputs.bin")
        source_ledger = json.loads(z.read("game/source-ordinals.json"))
        public = json.loads(z.read("game/receipt.json"))
    rebuilt, ledger = [], []
    edits = 0
    for i, (row, line) in enumerate(zip(old.decode_replay_game_events(source_wire), lines, strict=True)):
        audit = json.loads(line)
        check(audit[:4] == [i,row["_gameloop"],row["_userid"]["m_userId"],row["_eventid"]], "Source row differs")
        if len(audit)==5 and audit[4] is None:
            continue
        check(len(audit)==6 and audit[4] and set(audit[4])<=public["branches"].keys(), "Unknown source branch")
        row.pop("_bits")
        for diff in audit[5]:
            edit(row, diff)
        edits += len(audit[5])
        rebuilt.append(row)
        ledger.append([i,row["_gameloop"],row["_eventid"]])
    output = encode_game_events(rebuilt,target_protocol())
    check(output==original_stream and ledger==source_ledger and len(lines)==104257 and
          len(rebuilt)==manifest["projected_game_inputs"], "Source change replay differs from checkpoint")
    return dict(source_ordinals=len(lines), inputs_rebuilt=len(rebuilt), individual_field_edits=edits,
                reproduced_bytes=len(output), reproduced_sha256=sha256(output).hexdigest(),
                backup_entries_verified=len(declared)+1)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("backup", type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
