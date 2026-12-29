"""Apply a disjoint set of additional recorded inputs to an immutable private projection."""
from collections import Counter
from io import BytesIO
import json
from zipfile import ZipFile

from audit_fire_records_98858 import bare
from audit_offline_checkpoint_98858 import independently_index
from encoders import encode_game_events
from fire_provenance_98858 import COLUMNS, REPRESENTED, compact
from fire_records_98858 import lifecycle, seal
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from native_controls_98858 import ROOT
from offline_checkpoint_98858 import LEDGER, encoded, record
from opening_birth_wire import target_protocol
from role_inputs_98858 import STATUS, TRACE, UNIT

PREVIOUS = "previous.private.zip"
CHANGES = "additional-ordinals.private.json"
RECEIPT = "projection.json"


def baseline(source, path, pin):
    raw = pinned(path, *pin)
    with ZipFile(BytesIO(raw)) as z:
        wire, ledger = z.read(UNIT), json.loads(z.read(LEDGER))
        mapping, fates = json.loads(z.read(TRACE)), json.loads(z.read(STATUS))
    proto, original = game(source, SOURCE, 41810)
    check(digest(original) == SOURCE_GAME_SHA256, "Other source member")
    rows = [bare(r) for r in target_protocol().decode_replay_game_events(wire)]
    events = [bare(r) for r in proto.decode_replay_game_events(original)]
    labels = [fates["names"][idx] for idx in fates["rows"]]
    check(len(mapping) == len(labels) == len(events) == 104257 and ledger["columns"] == COLUMNS and
          {idx for idx in mapping if idx is not None} == set(range(len(rows))), "Invalid earlier mapping")
    return dict(raw=raw, wire=wire, rows=rows, mapping=mapping, labels=labels, names=fates["names"],
                ledger=ledger, source=events)


def interleave(old, records, updates, merged):
    """Retain the first source ordinal for each previous frame and insert only new destinations."""
    first = {}
    for i, index in enumerate(old["mapping"]):
        if index is not None:
            first.setdefault(index, i)
    check(list(first) == list(range(len(old["rows"]))), "Invalid order before extension")
    check(records.keys().isdisjoint(merged) and (records.keys() | merged.keys()) <= updates.keys() and
          all(v in records and v+1 == i for i, v in merged.items()), "Invalid paired destination")
    labels = list(old["labels"])
    for i, new in updates.items():
        check(0 <= i < len(labels) and old["mapping"][i] is None and labels[i] != "no_target_object" and
              new in old["names"] and (new in REPRESENTED) == (i in records or i in merged),
              "Existing input replacement or label without matching destination")
        labels[i] = new
    cells = {i: old["rows"][j] for j, i in first.items()}
    cells.update(records)
    order = sorted(cells)
    destination = {i: k for k, i in enumerate(order)}
    retained = [destination[i] for i in first.values()]
    rows = [cells[i] for i in order]
    mapping = [retained[k] if k is not None else destination.get(merged.get(i, i)) for i, k in enumerate(old["mapping"])]
    for i in records.keys() | merged.keys():
        source, target = old["source"][i], rows[mapping[i]]
        check((source["_gameloop"], source["_userid"]) == (target["_gameloop"], target["_userid"]),
              "Changed loop or user")
    return rows, mapping, retained, labels


def extend(old, records, updates, merged, branch, evidence):
    rows, mapping, retained, labels = interleave(old, records, updates, merged)
    proto = target_protocol()
    check(encode_game_events([rows[j] for j in retained], proto) == old["wire"], "Earlier frames differ")
    wire = encode_game_events(rows, proto)
    check([bare(r) for r in proto.decode_replay_game_events(wire)] == rows, "New stream fails to decode")
    trace, unresolved = independently_index(old["source"], mapping, labels)
    check(len(trace) == len(old["ledger"]["commands"]) == 20993, "Changed command count")
    for new, before in zip(trace, old["ledger"]["commands"], strict=True):
        check(new[:2] == before[:2] and new[3:7] == before[3:7], "Changed recorded operands")
    names = old["names"]
    proof = dict(added_frames=sorted(records), assignments=sorted([i, j] for i, j in merged.items()),
                 changes=[[i, old["labels"][i], updates[i]] for i in sorted(updates)],
                 prior_output_positions=retained)
    reached = len(mapping)-mapping.count(None)
    check(reached+len(unresolved)+labels.count("no_target_object") == 104257 and
          next(i for i, n in enumerate(mapping) if n is None) == 33, "Lost inputs or changed prefix")
    files = {PREVIOUS: old["raw"], UNIT: wire, TRACE: compact(mapping),
             STATUS: compact(dict(names=names, rows=[names.index(v) for v in labels])),
             CHANGES: compact(proof), LEDGER: compact(dict(columns=COLUMNS, commands=trace, unresolved=unresolved))}
    receipt = dict(format="sparse-projection-v1", branch=branch, source=SOURCE, build=98858, root=ROOT,
                   evidence=evidence, added_frames=len(records), added_inputs=len(records)+len(merged),
                   restored_prior_frames=len(retained), frames=len(rows), source_inputs=len(mapping),
                   represented=reached, no_target_object=labels.count("no_target_object"), unresolved=len(unresolved),
                   first_gap=dict(ordinal=33, loop=68, event=46), unresolved_by_cause=Counter(v for _, v in unresolved),
                   fates=Counter(labels), lifecycle=lifecycle(rows), retained_original_sync=308, target_sync_values=0,
                   allocation_verified=False, complete=False, native_playback_verified=False,
                   files={k: record(v) for k, v in files.items()})
    files[RECEIPT] = encoded(receipt)
    return seal(files), receipt
