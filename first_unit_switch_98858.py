"""Recover the first actual unit change after an implicit unit order on the 24,111 baseline."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bound_unit_controls_98858 import candidates, first_switch, changes
from bounded_point_sequences_98858 import delta_rows
from closed_point_controls_98858 import table
from encoders import encode_game_events
from first_sync_game import game
from heroprotocol.decoders import BitPackedDecoder
from isolated_order_controls_98858 import GROUPS, pinned_receipts
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from native_game_events import encode_game_events as native_encode, iter_game_events
from point_sessions_98785 import strip
from unit_target_fields_98858 import TargetField

PARENT = (241856,"002192edda96a1e3de2e6451757a01772a4d9a9e221642372f7360fd910ec563")
INDEX = (398039,"185acc7131d909491525974347171f2a8bae4265d495c1dfb2368802232bbc2e")
REPORT = (93173,"8d1e02d97a06c34c98a00a81af875e0932cccf59825c6f18f612427a7847377a")


def project(source, parent, frames, fields, report, output):
    check(not output.exists(),"Use a fresh destination")
    controls = json.loads(pinned(report,*REPORT))["summary"]["first_switch"]
    for group in GROUPS:
        ref = controls[group]
        check(ref["files"]>=2 and not ref["errors"],"Unsupported initial switch")
    field = TargetField()
    p = field.p
    baseline = read_parent(parent,PARENT,INDEX,p)
    meta,users,identity = table(frames/(SOURCE+".private.z"))
    check(identity==pinned_receipts()[SOURCE]["index_sha256"] and meta["game"]==SOURCE_GAME_SHA256,
          "Different source command index")
    proto,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source member")
    data = pinned(fields/"unit-targets.private.bin",43900,"f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f")
    locs = pinned(fields/"unit-targets.private.jsonl",467150,"1c5c0d1324d00411c6dcba0ccd84b895ad8e404a947dc3fd5124813cb815441d")
    locations = {v["ordinal"]:v for v in map(json.loads,locs.splitlines())}
    stats,patterns = Counter(),Counter()
    rows,ledger,links = [],[],[]
    for _,issue,cmd,burst,end,close in candidates(raw,proto,users,True):
        if issue[0] in baseline:
            for r,_ in burst:
                if r[0] in locations and r[0] not in baseline and r[3] is None:
                    patterns[changes(cmd,burst) or "other"]+=1
        if not first_switch(cmd,burst):
            continue
        stats["switches"]+=1
        check(all(r[3] is None for r,_ in burst) and close["m_sequence"] is None,
              "Historical burst already carries a key")
        r,event = burst[0]
        i,t,k,_,_,_,offset,size,prior = r
        if issue[0] not in baseline:
            stats["missing_issue"]+=1
            continue
        if i not in locations:
            stats["missing_target"]+=1
            continue
        check(i not in baseline and all(g["maximum"]>=len(burst) for g in controls.values()),
              "Overlap or unsupported length")
        order = baseline[issue[0]]
        check(order["m_sequence"]==issue[3] and order["m_cmdFlags"]==0x80108 and
              order["_userid"]==event["_userid"] and order["_eventid"]==27 and
              order["_gameloop"]==issue[1] and issue[0]<i and k==105,
              "Projected issue differs")
        loc = locations[i]
        start = loc["offset"]
        wire = data[start:start+(loc["bits"]+7)//8]
        snap = BitPackedDecoder(wire,p.typeinfos).instance(field.target)
        check((wire,loc["bits"])==field.encode(snap)[:2] and
              (loc["user"],loc["loop"],loc["source_frame_sha256"])==
              (event["_userid"]["m_userId"],t,digest(raw[offset:offset+size])) and
              snap==dict(event["m_target"],m_tag=snap["m_tag"],m_snapshotUnitLink=snap["m_snapshotUnitLink"]) and
              snap["m_tag"]!=order["m_data"]["TargetUnit"]["m_tag"],"Inconsistent target field")
        rows.append(dict(strip(event),m_target=snap,m_sequence=issue[3]))
        ledger.append([i,t,k])
        links.append([i,issue[0],issue[3],end[0],loc["source_frame_sha256"]])
    check(len(rows)==1,"Unexpected first-switch count")
    result = encode_game_events(rows,p)
    native = delta_rows(rows,p)
    check(native_encode(native)==result and [f.event for f in iter_game_events(result)]==native and
          [strip(r) for r in p.decode_replay_game_events(result)]==rows,"Codec disagreement")
    index = json.dumps(ledger,separators=(",",":")).encode()
    refs = json.dumps(links,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=len(baseline),controls_sha256=REPORT[1],
                   count=len(rows),patterns=patterns,selection=stats,wire_bytes=len(result),
                   wire_sha256=digest(result),ledger_bytes=len(index),ledger_sha256=digest(index),
                   anchor_sha256=digest(refs),sync_added=0)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(result)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"anchors.private.json").write_bytes(refs)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for n in ("source","parent","frames","fields","report","output"):
        cli.add_argument(n,type=Path)
    print(project(**vars(cli.parse_args())))
