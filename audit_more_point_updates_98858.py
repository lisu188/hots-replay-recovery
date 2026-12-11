"""Reproduce the projected point coordinates and command references from the original enclosing frames."""
import argparse
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,check,digest,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames


def audit(source,baseline,d):
    p=target_protocol()
    parent=read_parent(baseline,(201571,"1084ffda12a0fbaa08b80eaa1ddbed4a4da8a31ae87219c00f437f26261524a6"),
        (357885,"e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"),p)
    pinned(source,635140,SOURCE)
    ledger=json.loads((d/"ordinals.private.json").read_bytes())
    proofs=json.loads((d/"issuer-links.private.json").read_bytes())
    index={i:(loop,item) for (i,loop,k),item in zip(ledger,proofs,strict=True) if k==104 and item["ordinal"]==i}
    check(len(index)==len(ledger)==len(proofs) and not index.keys()&parent.keys(),"Wrong new ordinals")
    old=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    rows=[]
    for i,(r,prev,frame) in enumerate(iter_frames(old,raw)):
        if i not in index:
            continue
        loop,pf=index[i]
        issue=parent[pf["issuer"]]
        check(pf["issuer"]<i and issue["_eventid"]==27 and r["_eventid"]==104 and
              r["_gameloop"]==loop and issue["_userid"]==r["_userid"],"Wrong original order")
        seq=issue["m_sequence"]
        refs={j for js in pf["anchors"].values() for j in js}
        check(refs and i not in refs and all(j>pf["issuer"] and parent[j]["_eventid"] in (103,104) and
              parent[j]["_userid"]==r["_userid"] and parent[j]["m_sequence"]==seq for j in refs),
              "Incorrect update/close anchor")
        check(encode_game_events([{**r,"_gameloop":loop-prev}],old)==frame and digest(frame)==pf["source_enclosing_sha256"]
              and r["m_sequence"] in (None,seq),"Wrong historical update")
        rows.append({**strip(r),"m_sequence":seq})
    actual=(d/"game-inputs.private.bin").read_bytes()
    native=delta_rows(rows,p)
    check(len(rows)==len(index) and encode_game_events(rows,p)==actual==native_encode(native) and
          [f.event for f in iter_game_events(actual)]==native and [strip(r) for r in p.decode_replay_game_events(actual)]==rows,
          "Whole reconstructed stream differs")
    return dict(rebuilt=len(rows),wire_bytes=len(actual),wire_sha256=digest(actual))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","projection"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(json.dumps(audit(a.source,a.baseline,a.projection)))
