"""Audit one sparse projection, including the complete inverse to its immutable parent."""
from collections import Counter
from io import BytesIO
import json
from zipfile import ZipFile

from audit_fire_records_98858 import bare
from audit_offline_checkpoint_98858 import compare_trace, independently_index
from fire_records_98858 import lifecycle
from literal_inputs_98785 import SOURCE, check, native_row
from native_controls_98858 import ROOT
from native_game_events import encode_game_events, iter_game_events
from offline_checkpoint_98858 import LEDGER, record
from opening_birth_wire import target_protocol
from sparse_extension_98858 import CHANGES, PREVIOUS, RECEIPT, STATUS, TRACE, UNIT


def read_checked(payload, old, branch):
    with ZipFile(BytesIO(payload)) as z:
        names = z.namelist()
        check(len(names) == 7 and set(names) == {CHANGES, PREVIOUS, RECEIPT, STATUS, TRACE, UNIT, LEDGER}
              and not z.testzip(), "Corrupt or unexpected member")
        check(z.read(PREVIOUS) == old["raw"], "Parent changed")
        report = json.loads(z.read(RECEIPT))
        check(report["files"] == {n: record(z.read(n)) for n in names if n != RECEIPT}, "Member digest")
        wire, ledger = z.read(UNIT), z.read(LEDGER)
        status, mapping = json.loads(z.read(STATUS)), json.loads(z.read(TRACE))
        changes = json.loads(z.read(CHANGES))
    codec = target_protocol()
    rows = [bare(r) for r in codec.decode_replay_game_events(wire)]
    native = [native_row(r, rows[i-1]["_gameloop"] if i else 0, codec) for i, r in enumerate(rows)]
    check(encode_game_events(native) == wire and all(frame.event == target for frame, target in
          zip(iter_game_events(wire), native, strict=True)), "Physical stream mismatch")
    check(status["names"] == old["names"] and all(type(n) is int and 0 <= n < len(old["names"])
          for n in status["rows"]), "Status table")
    labels = [status["names"][n] for n in status["rows"]]
    check(len(labels) == len(mapping) == len(old["source"]) == 104257, "Input count")
    prior = {}
    extra, pairs, changes_seen, destinations = {}, [], [], set()
    for i, (src, before, now, first, last) in enumerate(zip(
            old["source"], old["mapping"], mapping, old["labels"], labels, strict=True)):
        if first != last:
            changes_seen.append([i, first, last])
        if now is not None:
            check(type(now) is int and 0 <= now < len(rows) and last in ("parent", "order", "merged", "follower"),
                  "Missing or illegal destination")
            check(src["_gameloop"] == rows[now]["_gameloop"] and src["_userid"] == rows[now]["_userid"],
                  "Order moved to another user or loop")
            if now not in destinations:
                check(now == len(destinations), "Destination order")
                destinations.add(now)
        else:
            check(last not in ("parent", "order", "merged", "follower"), "Missing output")
        if before is not None:
            check(now is not None and prior.setdefault(before, now) == now and first == last and
                  rows[now] == old["rows"][before], "Moved or changed earlier row")
        elif first == "no_target_object":
            check(first == last, "Reassigned objectless release")
        elif now is not None:
            if last == "merged":
                check(i > 0 and labels[i-1] == "order" and i-1 in extra and now == mapping[i-1] and
                      src["_eventid"] == 103 and src["m_state"] in (1, 2), "New merge mismatch")
                pairs.append([i, i-1])
            else:
                extra[i] = rows[now]
    restored = list(prior.values())
    check(list(prior) == list(range(len(old["rows"]))) and len(destinations) == len(rows) ==
          len(restored)+len(extra), "Lost or overlapping outputs")
    before = [rows[j] for j in restored]
    check(encode_game_events([native_row(row, before[j-1]["_gameloop"] if j else 0, codec)
          for j, row in enumerate(before)]) == old["wire"], "Inverse was not byte exact")
    check(changes == dict(added_frames=list(extra), assignments=pairs, changes=changes_seen,
          prior_output_positions=restored), "False change ledger")
    trace, missing = independently_index(old["source"], mapping, labels)
    compare_trace(ledger, trace, missing)
    reached = len(mapping)-mapping.count(None)
    check(next(i for i, idx in enumerate(mapping) if idx is None) == 33 and
          (old["source"][33]["_gameloop"], old["source"][33]["_eventid"]) == (68, 46) and
          reached+len(missing)+labels.count("no_target_object") == len(mapping), "Unexplained ordinal")
    expected = dict(format="sparse-projection-v1", branch=branch, source=SOURCE, build=98858, root=ROOT,
                    evidence=report["evidence"], added_frames=len(extra), added_inputs=len(extra)+len(pairs),
                    restored_prior_frames=len(restored), frames=len(rows), source_inputs=len(mapping),
                    represented=reached, no_target_object=labels.count("no_target_object"), unresolved=len(missing),
                    first_gap=dict(ordinal=33, loop=68, event=46), unresolved_by_cause=Counter(v for _, v in missing),
                    fates=Counter(labels), lifecycle=lifecycle(rows), retained_original_sync=308, target_sync_values=0,
                    allocation_verified=False, complete=False, native_playback_verified=False, files=report["files"])
    check(report == expected, "Inconsistent coverage report")
    return dict(rows=rows, extra=extra, pairs=pairs, labels=labels, mapping=mapping, trace=trace, changes=changes_seen,
                report=report, native_frames=len(native), restored_bytes=len(old["wire"]))
