"""Independently compare every published column with a new decode of TEN."""
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path
import json

from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames, encode_physical


def reconstruct(source):
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc,"replay.game.events")
    old = load_protocol(41810)
    expected,ledger = [],[]
    for i,(r,prev,frame) in enumerate(iter_frames(old,raw)):
        if r["_eventid"]!=27 or (r["m_abil"] or {}).get("m_abilLink")!=164:
            continue
        check(r["_userid"]["m_userId"]==8 and r["m_cmdFlags"]==256 and encode_physical(old,r,prev)==frame,
              "Old physical order differs")
        row = strip(r)
        row["m_abil"] = dict(row["m_abil"],m_abilLink=155)
        row["m_vector"] = None
        expected.append(row)
        ledger.append([i,r["_gameloop"],27])
    check(len(expected)==11,"All eleven orders required")
    return expected,ledger


def audit(source,output):
    expected,ledger = reconstruct(source)
    raw = (output/"game-inputs.private.bin").read_bytes()
    index = (output/"ordinals.private.json").read_bytes()
    check(json.loads(index)==ledger and digest(index)=="3d00d9371f668b077d3842f60c6441516ffe10f89038fe3c326db04e8f6279a5",
          "Unexpected ledger")
    p = target_protocol()
    def compare(data):
        check([strip(r) for r in p.decode_replay_game_events(data)]==expected,"Target fields differ")
        check(len(list(iter_game_events(data)))==len(expected),"Native count mismatch")
    compare(raw)
    check(digest(raw)=="792aca3eb503e2249bc1e2d53f0725f43cb217392cd6035dbe1ef1df8f953520",
          "Unexpected target wire")
    from copy import deepcopy
    from encoders import encode_game_events
    edits = [("m_abil","m_abilLink"),("m_data","TargetPoint","x"),("m_data","TargetPoint","y"),
             ("m_data","TargetPoint","z"),("m_sequence",),("m_cmdFlags",),("_userid","m_userId"),("_gameloop",)]
    for keys in edits:
        changed = deepcopy(expected)
        row = changed[0]
        for k in keys[:-1]:
            row = row[k]
        row[keys[-1]] ^= 1
        mutated = encode_game_events(changed,p)
        try:
            compare(mutated)
        except ValueError as exc:
            if str(exc)=="Target fields differ":
                continue
            raise
        raise AssertionError("Unexpected mutability of "+str(keys))
    return dict(rows=len(ledger),wire_sha256=digest(raw),index_sha256=digest(index),
                mutation_rejections=len(edits),tested_fields=[".".join(k) for k in edits])


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.source,args.output),indent=2))
