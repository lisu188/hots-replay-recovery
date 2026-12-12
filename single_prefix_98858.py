"""Recover complete point runs only before the user's command history first becomes ambiguous."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from closed_point_controls_98858 import table
from encoders import encode_game_events
from first_sync_game import game
from first_unit_switch_98858 import INDEX, PARENT
from implicit_point_issues import LEGACY_FLAGS
from isolated_order_controls_98858 import pinned_receipts
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical, iter_frames
from single_prefix_controls_98858 import runs

REPORT = "2d918c95f8eb788a605adfac2cb395064d88a3cc2906d32d5190cf756ed7ad5b"


def project(source, parent, frames, gate, wells, report, output):
    check(not output.exists() and digest(report.read_bytes())==REPORT,"Different controls or existing result")
    summary = json.loads(report.read_bytes())["summary"]
    meta, users, identity = table(frames/(SOURCE+".private.z"))
    check(identity==pinned_receipts()[SOURCE]["index_sha256"] and meta["game"]==SOURCE_GAME_SHA256
          and meta["build"]==41810 and meta["replay"]==SOURCE,"Wrong source history")
    geometry = verify_map(gate,wells)
    target = target_protocol()
    baseline = read_parent(parent,PARENT,INDEX,target)
    p,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source member")
    hits,issuers = {},{}
    for uid,items in users.items():
        for issue,events in runs(items,raw,41810):
            actor = issue[0]
            check(actor in baseline and baseline[actor]["_userid"]["m_userId"]==int(uid)
                  and issue[3]==baseline[actor]["m_sequence"], "Missing or inconsistent order")
            check(events[-1][2:4]==[103,None] and events[-1][5]==0 and
                  all(r[2:4]==[104,None] for r in events[:-1]), "Unexpected run member")
            issuers[actor] = issue
            for record in events:
                name = ("ordinary" if issue[4]==0x100108 else "modified")+"/"+str(record[2])
                for group in ("41810","98785","98858","holdout"):
                    ref = summary[name][group]
                    check(ref["files"]>=2 and not ref["misses"] and ref["max_points"]>=len(events)-1,
                          "Missing evidence for this class or run length")
                i = record[0]
                check(i not in hits and actor<i, "Duplicate or invalid ordinal")
                hits[i] = (actor,issue[3],name,events[-1][0])
    rows,ledger,links = [],[],[]
    overlap,added = Counter(),Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if i not in issuers and i not in hits:
            continue
        check(encode_physical(p,r,prev)==frame,"Different original bytes")
        if i in issuers:
            issue = issuers[i]
            check(r["_gameloop"]==issue[1] and r["m_cmdFlags"]==issue[4] and
                  dict(strip(r),m_cmdFlags=LEGACY_FLAGS[issue[4]],m_vector=None)==baseline[i],
                  "Issuing point order changed")
            continue
        actor,key,name,end = hits[i]
        check(r["_userid"]==baseline[actor]["_userid"] and r["m_sequence"] is None,
              "Issuer mismatch or explicit source update")
        result = dict(strip(r),m_sequence=key)
        if i in baseline:
            check(result==baseline[i],"Conflict with previous input")
            overlap[name]+=1
            continue
        rows.append(result)
        ledger.append([i,r["_gameloop"],r["_eventid"]])
        links.append([i,actor,key,end])
        added[name]+=1
    check(i==104256 and len(hits)==len(rows)+overlap.total(),"Incomplete traversal")
    wire = encode_game_events(rows,target)
    native = delta_rows(rows,target)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in target.decode_replay_game_events(wire)]==rows,"Different physical stream")
    index = json.dumps(ledger,separators=(",",":")).encode()
    anchors = json.dumps(links,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=len(baseline),controls_sha256=REPORT,geometry=geometry,
                   count=len(rows),added=added,overlap=overlap,issuing_orders=len({r[1] for r in links}),
                   wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(index),
                   ledger_sha256=digest(index),anchors_sha256=digest(anchors),sync_added=0)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issue-anchors.private.json").write_bytes(anchors)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("source","parent","frames","gate","wells","report","output"):
        cli.add_argument(n,type=Path)
    print(project(**vars(cli.parse_args()))["added"])
