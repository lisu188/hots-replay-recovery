"""Check the ordinary command census on independently decoded intermediate recordings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import receipt
from hanamura_transition_67679 import GAME, REPLAY, EXAMPLE
from literal_inputs_98785 import digest, check
from mpq_reader import MPQArchive
from ordinary_command_census_98858 import merge, measure_user
from ordinary_interval_controls_98858 import classify
from protocol_loader import load_protocol
from score_public_command_transition import SCHEMAS


def verify(path, build, expected_replay, game):
    check(digest(path.read_bytes())==expected_replay, "Wrong intermediate replay")
    p = load_protocol(build)
    schema = Path(p.__file__).read_bytes().replace(b"\r\n", b"\n")
    check(digest(schema)==SCHEMAS[68509 if build==67679 else build], "Wrong intermediate schema")
    with closing(MPQArchive(path)) as arc:
        raw = arc.read_file("replay.game.events")
    check(digest(raw)==game, "Wrong game member")
    users = defaultdict(list)
    history = defaultdict(list)
    bits = 0
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        kind = row["_eventid"]
        bits += row["_bits"]
        if kind not in (25,27,28,29,101,102,103,104,105):
            continue
        if kind==103:
            check(row["m_state"]==0 and row["m_sequence"] is not None, "Missing or nonzero manager")
        ordinary = (kind==27 and row["m_cmdFlags"]==0x80108 and
                    all(row.get(k) is None for k in ("m_abil","m_unitGroup","m_vector","m_otherUnit")) and
                    next(iter(row["m_data"])) in ("TargetPoint","TargetUnit"))
        u = row["_userid"]["m_userId"]
        users[u].append((kind,row.get("m_sequence"),ordinary))
        history[u].append((i,row["_gameloop"],kind,row.get("m_sequence")))
    check(bits==8*len(raw), "Partial decode")
    totals = defaultdict(Counter)
    overlaps = []
    for u,marks in users.items():
        rows = history[u]
        for relation, part in classify(rows, marks).items():
            totals[relation].update(part)
        active = {}
        for (kind,key,ordinary),r in zip(marks,rows,strict=True):
            if kind in (25,101,102):
                active.clear()
            elif kind==103:
                active.pop(key,None)
            elif ordinary:
                active[key] = r
                if len(active)>1:
                    overlaps.append(list(active.values()))
    return dict(replay=expected_replay, game=game, immediate=totals, overlaps=overlaps,
                counts=merge(measure_user(rows) for rows in users.values()))


def audit(old, hanamura):
    cases = receipt("public-sequence-transition.json",
                    "f1e5a15ab36c095a6ed4a3c3abf9fb6f8ebec702346a4680b61b828f99627795")
    results = {67679:verify(hanamura/(EXAMPLE[2]+".private.StormReplay"),67679,REPLAY,GAME)}
    for case in cases:
        b = case["physical_build"]
        if b in (68509,75589):
            results[b] = verify(old/(case["git_blob_sha1"]+".private.StormReplay"),
                                b,case["replay_sha256"],case["game_member_sha256"])
    check(set(results)=={67679,68509,75589},"Missing comparison")
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("public", "hanamura", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    results = audit(args.public,args.hanamura)
    with args.output.open("xb") as f:
        f.write((json.dumps(results,sort_keys=True,indent=2)+"\n").encode())
    for k,v in results.items():
        print(k,dict(v["counts"]))
