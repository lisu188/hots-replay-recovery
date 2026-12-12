"""Project TEN point and state-zero close references supported by isolated, closed runs."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from closed_point_controls_98858 import table
from isolated_order_controls_98858 import proposals, GROUPS, pinned_receipts
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical, iter_frames

PARENT = (235883,"f855832b5cffcb2ab10528b80af48738c32f49b130a5ad6a4dbc1fab70f65c66")
INDEX = (392563,"798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b")
PARENTS = {
    23790:(PARENT,INDEX),
    25087:((255381,"7dcc422e4944f214750c7571a958d8564910e0ffc08f157d4d12c1cd2ab7c50b"),
           (414686,"016bb3ddfb4312aa139b42e1a95c507f7320006efc33bb249e53e2daeb3a2068")),
}
REPORT = "6f9c5ad948bd1b03584cda9658f62d9ab12a9afba3610b2c9c560bfdb5f75fa1"


def project(source, parent, frames, gate, wells, report, output, parent_rows=23790):
    check(not output.exists() and digest(report.read_bytes()) == REPORT, "Different controls or existing result")
    proofs = json.loads(report.read_bytes())
    accepted = set(proofs["accepted"])
    check(accepted == {"one_per_tick","preceding_order","next_order","initial_update","no_points_next"},
          "Unexpected rule selection")
    meta, groups, identity = table(frames/(SOURCE+".private.z"))
    check(identity == pinned_receipts()[SOURCE]["index_sha256"] and meta["game"] == SOURCE_GAME_SHA256,
          "Different source command index")
    geometry = verify_map(gate, wells)
    target = target_protocol()
    baseline = read_parent(parent, *PARENTS[parent_rows], target)
    protocol, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Wrong original member")
    hits, issues, backing = {}, {}, {}
    longest = Counter()
    for user, items in groups.items():
        for label, issuer, events, anchors, gap in proposals(items, True):
            if label not in accepted or issuer[0] not in baseline:
                continue
            order = baseline[issuer[0]]
            seq = issuer[3]
            check(order["_eventid"] == 27 and order["m_sequence"] == seq and
                  order["_userid"]["m_userId"] == int(user) and order["m_cmdFlags"] == 0x80108 and
                  order["_gameloop"] == issuer[1], "Different parent issue")
            if any(r[0] not in baseline for r in anchors):
                continue
            for r in anchors:
                update = baseline[r[0]]
                check(issuer[0] < r[0] < events[0][0] and update["_eventid"] == 104 and
                      update["_userid"] == order["_userid"] and update["m_sequence"] == seq and
                      update["_gameloop"] == r[1], "Parent update differs")
                backing[r[0]] = update
            issues[issuer[0]] = order
            for event in events:
                rec = (issuer[0],seq,gap,tuple(x[0] for x in anchors))
                previous, labels = hits.setdefault(event[0],(rec,set()))
                check(previous == rec, "Ambiguous predictions")
                labels.add(label)
                if event[0] not in baseline:
                    longest[label] = max(longest[label],len(anchors) or len(events))
    for label, length in longest.items():
        for group in GROUPS:
            score = proofs["summary"][label][group]
            check(score["files"] >= 2 and score["rows"] > 0 and not score["wrong"],
                  "Insufficient evidence or counterexample")
            check(score["max_points"] >= length, "Unsupported projected run length")
    projected, ledger, links = [], [], []
    covered, added = Counter(), Counter()
    for ordinal, (event, prior, physical) in enumerate(iter_frames(protocol, raw)):
        if ordinal in issues:
            check(encode_physical(protocol,event,prior) == physical and
                  dict(strip(event),m_cmdFlags=0x80108,m_vector=None) == issues[ordinal], "Issue changes differ")
        if ordinal in backing:
            check(dict(strip(event),m_sequence=backing[ordinal]["m_sequence"]) == backing[ordinal] and
                  encode_physical(protocol,event,prior) == physical, "Wrong supporting update")
        if ordinal not in hits:
            continue
        (actor, seq, gap, anchors), labels = hits[ordinal]
        label = "+".join(sorted(labels))
        check(event["m_sequence"] is None and event["_userid"] == issues[actor]["_userid"] and
              encode_physical(protocol,event,prior) == physical and actor < ordinal, "Bad source reference")
        result = dict(strip(event),m_sequence=seq)
        if ordinal in baseline:
            check(baseline[ordinal] == result, "Conflict with independently covered input")
            covered[label] += 1
            continue
        projected.append(result)
        ledger.append([ordinal,event["_gameloop"],event["_eventid"]])
        links.append([ordinal,actor,seq,label,gap,anchors])
        added[label] += 1
    check(ordinal+1 == 104257 and len(hits) == len(projected)+covered.total(), "Incomplete accounting")
    encoded = encode_game_events(projected,target)
    native = delta_rows(projected,target)
    check(native_encode(native) == encoded and [f.event for f in iter_game_events(encoded)] == native
          and [strip(e) for e in target.decode_replay_game_events(encoded)] == projected, "Failed physical check")
    index = json.dumps(ledger,separators=(",",":")).encode()
    anchors = json.dumps(links,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=parent_rows,geometry=geometry,controls_sha256=REPORT,
                   supporting_parent_updates=len(backing),
                   added=added, count=len(projected), overlap=covered, maximum_points=longest,
                   distinct_issues=len({r[1] for r in links}), anchors_sha256=digest(anchors),
                   wire_bytes=len(encoded),wire_sha256=digest(encoded),ledger_bytes=len(index),
                   ledger_sha256=digest(index),sync_added=0)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(encoded)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issue-anchors.private.json").write_bytes(anchors)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = ArgumentParser()
    for item in ("source","parent","frames","gate","wells","report","output"):
        cli.add_argument(item,type=Path)
    cli.add_argument("--parent-rows",type=int,choices=sorted(PARENTS),default=23790)
    print(json.dumps(project(**vars(cli.parse_args()))))
