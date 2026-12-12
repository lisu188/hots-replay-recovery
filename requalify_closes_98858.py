"""Re-check the 88 historical manager closes without relying on their original predictor."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from closed_point_controls_98858 import physical, table
from encoders import encode_game_events
from first_sync_game import game
from isolated_order_controls_98858 import GROUPS, pinned_receipts, proposals
from isolated_orders_98858 import INDEX, PARENT, REPORT
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip

FORMER = (675, "1203338de45c6de5c4a3b7131a8808ad17fe3cc98bea11a1bf0f4f1fbe269026")
ORDINALS = (1509, "4269180f419d365dfe1ec823d7bece2020b3048f62a13982d14b34acb94385a4")
LABELS = {"next_order", "initial_update"}


def project(source, parent, former, frames, report, output):
    check(not output.exists(), "Destination already exists")
    controls = json.loads(pinned(report, 56649, REPORT))
    check(LABELS <= set(controls["accepted"]), "Unsupported close rules")
    meta, groups, identity = table(frames/(SOURCE+".private.z"))
    check(identity == pinned_receipts()[SOURCE]["index_sha256"] and meta["game"] == SOURCE_GAME_SHA256
          and meta["replay"] == SOURCE and meta["build"] == 41810, "Different command index")
    protocol, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Different source game")
    target = target_protocol()
    baseline = read_parent(parent, PARENT, INDEX, target)
    old = read_parent(former, FORMER, ORDINALS, target)
    check(len(old) == 88 and all(x["_eventid"] == 103 and baseline[i] == x for i,x in old.items()),
          "Former closes are not the original subset")

    def check_frame(row, uid, seq):
        i, tick, kind, _, _, _, offset, size, prior = row
        physical(raw, row, uid, True)
        event, = protocol.decode_replay_game_events(raw[offset:offset+size])
        event["_gameloop"] += prior
        check(event["_gameloop"] == tick and event["_eventid"] == kind and
              event["_userid"]["m_userId"] == uid, "Frame identity differs")
        if kind == 27:
            check(event["m_sequence"] == seq, "Unexpected issue key")
            expected = dict(strip(event), m_cmdFlags=0x80108, m_vector=None)
        else:
            check(event["m_sequence"] is None, "Original has a reference")
            expected = dict(strip(event), m_sequence=seq)
        check(expected == baseline[i], "Parent event differs from isolated prediction")

    confirmed = {}
    for user, items in groups.items():
        for rule, issue, events, anchors, gap in proposals(items, True):
            if rule not in LABELS or issue[0] not in baseline or any(a[0] not in baseline for a in anchors):
                continue
            close, = events
            i = close[0]
            if i not in old:
                continue
            check(issue[2] == 27 and anchors and close[2] == 103 and
                  all(a[2] == 104 and issue[0] < a[0] < i for a in anchors), "Unexpected run")
            for group in GROUPS:
                score = controls["summary"][rule][group]
                check(score["files"] >= 2 and score["max_points"] >= len(anchors) and not score["wrong"],
                      "Insufficient evidence for isolated close")
            for row in (issue,*anchors,close):
                check_frame(row, int(user), issue[3])
            proof = [i, issue[0], issue[3], [a[0] for a in anchors], gap]
            previous, labels = confirmed.setdefault(i, (proof,set()))
            check(previous == proof, "Ambiguous issue or backing")
            labels.add(rule)

    check(len(confirmed) == 16, "Unexpected retained set size")
    links = [proof+["+".join(sorted(labels))] for _,(proof,labels) in sorted(confirmed.items())]
    rows = [old[i] for i in sorted(confirmed)]
    ledger = [[i, old[i]["_gameloop"], 103] for i in sorted(confirmed)]
    wire = encode_game_events(rows, target)
    native = delta_rows(rows, target)
    check(native_encode(native) == wire and [frame.event for frame in iter_game_events(wire)] == native
          and [strip(event) for event in target.decode_replay_game_events(wire)] == rows,
          "Re-encoded subset changes an old event")
    index = json.dumps(ledger, separators=(",",":")).encode()
    anchors = json.dumps(links, separators=(",",":")).encode()
    receipt = dict(build=98858, source=SOURCE, baseline=len(baseline), former=len(old), count=len(rows),
                   withdrawn=len(old)-len(rows), rules=Counter(link[-1] for link in links),
                   controls_sha256=REPORT, former_sha256=FORMER[1], anchors_sha256=digest(anchors),
                   wire_bytes=len(wire), wire_sha256=digest(wire), ledger_bytes=len(index),
                   ledger_sha256=digest(index), sync_added=0)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issue-anchors.private.json").write_bytes(anchors)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = ArgumentParser()
    for key in ("source","parent","former","frames","report","output"):
        cli.add_argument(key, type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
