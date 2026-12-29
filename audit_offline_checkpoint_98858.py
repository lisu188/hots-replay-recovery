"""Independently recover the command relationships in a private 98858 checkpoint."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import audit_conditional_lobby_98858 as lobby
import audit_startup_members_98858 as startup
from first_sync_game import game
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_replay_header import decode_header879, encode_header879
from offline_checkpoint_98858 import GAME, LEDGER, MANIFEST, INPUT, OPTION, START

PIN = (5343614, "e2b6c0ab309ba17d45ea1e61ece203ab4743196c343b0e001f288ba2f2dd45f2")


def original_descriptor(row):
    return [row["m_cmdFlags"], row["m_abil"], row["m_otherUnit"], row["m_unitGroup"]]


def independently_index(rows, mapping, fates):
    issues, last_order, last_pick = [], {}, {}
    updates, owners, witnesses = defaultdict(list), defaultdict(list), {}
    out = {}
    pending = {}
    for i, row in enumerate(rows):
        kind, u = row["_eventid"], row["_userid"]["m_userId"]
        if kind == 28:
            last_pick[u] = i
        if kind == 101:
            last_pick.pop(u, None)
        if kind not in (27, 103, 104, 105):
            continue
        if kind == 27:
            last_order[u] = i
            if fates[i] == "parent":
                witnesses.setdefault((u, repr(original_descriptor(row))), i)
        if kind in (104, 105) and row["m_sequence"] is not None:
            check(u not in pending, "Double sequence update")
            pending[u] = i
        elif kind == 27 or (kind == 103 and row["m_state"] != 0):
            owners[u].append(i)
            target = pending.pop(u, None)
            check(target is None or mapping[target] == mapping[i], "Target attached elsewhere")
            why = None if mapping[i] is not None else "original_order" if kind == 27 else fates[i]
            out[i] = [i, last_order[u], None, target, last_pick.get(u), row["m_sequence"], [], why]
            issues.append(i)
        else:
            updates[u].append(i)
    check(not pending, "Dangling target")
    for u, ids in updates.items():
        for i in ids:
            pos = bisect_left(owners[u], i)
            check(pos > 0, "Follower without an earlier order")
            out[owners[u][pos-1]][6].append(i)
    failed = {}
    for i in issues:
        command = out[i]
        last = rows[command[1]]
        command[2] = witnesses.get((last["_userid"]["m_userId"], repr(original_descriptor(last))))
        if command[7] is not None:
            for n in [i, *command[6]] + ([] if command[3] is None else [command[3]]):
                check(mapping[n] is None, "Omitted issue with mapped dependent")
                failed[n] = command[7]
        else:
            for n in command[6]:
                if mapping[n] is None and fates[n] != "no_target_object":
                    check(rows[n]["_eventid"] == 105, "Unexpected detached follower")
                    failed[n] = "follower_target"
    for i, row in enumerate(rows):
        if mapping[i] is None and fates[i] != "no_target_object" and i not in failed:
            check(row["_eventid"] not in (27, 103, 104, 105), "Unexplained command row")
            failed[i] = "event_%d" % row["_eventid"]
    return [out[i] for i in issues], [[k, failed[k]] for k in sorted(failed)]


def compare_trace(raw, predicted, missing):
    data = json.loads(raw)
    check(data["columns"] == ["issue", "last_full_source", "accepted_form_source", "paired_target",
                              "last_selection", "source_sequence", "later_updates_and_release", "omission"],
          "Column names")
    check(data["commands"] == predicted and data["unresolved"] == missing, "Different provenance")


def audit(source, path):
    raw = path.read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        check(len(names) == len(set(names)) == 13 and not z.testzip(), "Member coverage")
        inv = json.loads(z.read(MANIFEST))
        check(set(names) == set(inv["files"]) | {MANIFEST}, "Unexpected file")
        data = {n: z.read(n) for n in inv["files"]}
    check(all({"bytes": len(b), "sha256": digest(b)} == inv["files"][n] for n, b in data.items()),
          "Changed child")
    check(inv["root"] == ROOT and inv["source"] == SOURCE and inv["target"] == 98858 and
          inv["complete_replay"] is False and inv["native_playback_verified"] is False and
          inv["sync"]["target_verified"] == 0, "Invalid compatibility claim")
    for name, pin in ((GAME, INPUT), ("startup/receipt.json", START), ("alternatives/lobby/receipt.json", OPTION)):
        check((len(data[name]), digest(data[name])) == pin, "Unrecognized subproject")
    p, before = game(source, SOURCE, 41810)
    rows = list(p.decode_replay_game_events(before))
    with ZipFile(BytesIO(data[GAME])) as z:
        base = z.read("baseline-28414.zip")
        mapping = json.loads(z.read("source-to-output.json"))
        fate = json.loads(z.read("source-fate.json"))
    predictions, missing = independently_index(rows, mapping, [fate["names"][i] for i in fate["rows"]])
    compare_trace(data[LEDGER], predictions, missing)
    check(len(predictions) == 20993 and Counter(v for _, v in missing) == inv["commands"]["unresolved_by_cause"]
          and len(missing) == 13148 and len(mapping)-mapping.count(None) == 90851, "Counts differ")
    with ZipFile(BytesIO(base)) as z, closing(MPQArchive(source)) as arc:
        check(z.read("original/41810.StormReplay") == source.read_bytes(), "Original")
        for name in ("replay.sync.events", "replay.sync.history"):
            check(z.read("original/"+name) == read_member(arc, name), "Synchronization")
        lobby.verify(*(z.read("lobby/"+stem+".bin") for stem in ("qualified-attributes", "layout-values", "layout-mask")),
                     {n: data["alternatives/lobby/"+n] for n in (lobby.ADDED, lobby.CANDIDATE, lobby.VALUES, lobby.MASK)})
        initial = {n: data["startup/"+n] for n in (startup.LOAD, startup.HEADER, startup.STREAM, startup.UNDO)}
        old = {startup.HEADER: arc.header["user_data_header"]["content"], startup.LOAD: read_member(arc, startup.LOAD),
               startup.STREAM: read_member(arc, startup.STREAM)}
        receipt = json.loads(data["startup/receipt.json"])
        check(all(receipt["files"][n] == dict(bytes=len(v), sha256=digest(v)) for n, v in initial.items()),
              "Startup receipt differs")
        numeric = decode_header879(initial[startup.HEADER])
        check(numeric.value[3] == 19732 and numeric.value[6] == 98858 and not numeric.unknown_paths and
              not numeric.missing_paths, "Duration or data build")
        startup.inspect(old, initial, encode_header879(numeric))
    check((len(raw), digest(raw)) == PIN, "Unrecognized complete archive")
    return dict(archive_bytes=len(raw), archive_sha256=digest(raw), outer_members=len(names), records=len(rows),
                commands=len(predictions), causes=len(missing), restored_sync=True, target_sync_values=0,
                complete_replay=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("path", type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
