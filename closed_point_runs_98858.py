"""Project missing TEN point references supported by isolated, closed runs."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from closed_point_controls_98858 import table, windows
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical, iter_frames

PARENT = (223922, "edf662a8002a393d881663dcc0fda2d521b4f4cd38be80e416471c6dbd39ef8c")
INDEX = (379817, "a1772099ca8ec995d74463a4818d9fa6f4ff2386155edc0b4532200dbbe3d007")
REPORT = "c808b14434ed62560e0ee0d93fb4ceb56573d28eb895fd027070dca5fd894a8e"


ADDITIONAL = "8e0b05b34ad13b873f3ff5873bd1b72476e1e37e39cdcef5732496b995d72b48"


def project(source, parent, frames, gate, wells, report, additional, output):
    check(not output.exists() and digest(report.read_bytes()) == REPORT, "Wrong control receipt or existing result")
    check(digest(additional.read_bytes()) == ADDITIONAL, "Different additional recordings")
    newer = json.loads(additional.read_bytes())
    passed = newer["results"]["104_three"]
    check(newer["base"] == REPORT and passed["matches"] == 10 and passed["wrong"] == 0 and
          passed["rows"] == 60540, "Newer point evidence differs")
    proofs = json.loads(report.read_bytes())
    meta, groups, identity = table(frames/(SOURCE+".private.z"))
    check(identity == proofs["recordings"][SOURCE]["index_sha256"] and meta["game"] == SOURCE_GAME_SHA256,
          "Wrong original index")
    geometry = verify_map(gate, wells)
    target = target_protocol()
    baseline = read_parent(parent, PARENT, INDEX, target)
    protocol, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Wrong original member")
    hits, issues = {}, {}
    longest = Counter()
    for user, items in groups.items():
        for issuer, points, _, gap, _ in windows(items, True):
            if issuer[0] not in baseline or gap < 3:
                continue
            order = baseline[issuer[0]]
            check(order["_eventid"] == 27 and order["m_sequence"] == issuer[3] and
                  order["_userid"]["m_userId"] == int(user) and order["m_cmdFlags"] == 0x80108 and
                  order["_gameloop"] == issuer[1], "Different parent issue")
            issues[issuer[0]] = order
            for event in points:
                label = "104_three"
                check(event[0] not in hits, "Multiple reference sources")
                hits[event[0]] = (issuer[0], issuer[3], label, gap, len(points))
                longest[label] = max(longest[label], len(points))
    check(longest and passed["max_points"] >= max(longest.values()), "Run exceeds independent span")
    for group in ("98785", "development6", "validation23", "41810"):
        for label, length in longest.items():
            score = proofs["summary"][group][label]
            check(score["matches"] >= 2 and score["rows"] > 0 and not score["wrong"],
                  "Insufficient evidence or counterexample")
            if group != "41810":
                check(score["max_points"] >= length, "Unsupported point run length")
    projected, ledger, links = [], [], []
    covered, added = Counter(), Counter()
    for ordinal, (event, prior, physical) in enumerate(iter_frames(protocol, raw)):
        if ordinal in issues:
            check(encode_physical(protocol,event,prior) == physical and
                  dict(strip(event),m_cmdFlags=0x80108,m_vector=None) == issues[ordinal], "Issue changes differ")
        if ordinal not in hits:
            continue
        actor, seq, label, gap, count = hits[ordinal]
        check(event["m_sequence"] is None and event["_userid"] == issues[actor]["_userid"] and
              encode_physical(protocol,event,prior) == physical and actor < ordinal, "Bad source reference")
        result = dict(strip(event),m_sequence=seq)
        if ordinal in baseline:
            check(baseline[ordinal] == result, "Conflict with independently covered input")
            covered[label] += 1
            continue
        projected.append(result)
        ledger.append([ordinal,event["_gameloop"],event["_eventid"]])
        links.append([ordinal,actor,seq,label,gap,count])
        added[label] += 1
    check(ordinal+1 == 104257 and len(hits) == len(projected)+covered.total(), "Incomplete accounting")
    encoded = encode_game_events(projected,target)
    native = delta_rows(projected,target)
    check(native_encode(native) == encoded and [f.event for f in iter_game_events(encoded)] == native
          and [strip(e) for e in target.decode_replay_game_events(encoded)] == projected, "Failed physical check")
    index = json.dumps(ledger,separators=(",",":")).encode()
    anchors = json.dumps(links,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=23049,geometry=geometry,controls_sha256=REPORT,
                   additional_sha256=ADDITIONAL,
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
    for item in ("source","parent","frames","gate","wells","report","additional","output"):
        cli.add_argument(item,type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
