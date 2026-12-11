"""Verify the chronology, original frames and standalone bytes of the three corroborated update runs."""
import argparse
from collections import Counter,defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS,FAMILY,delta_rows
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,check,digest,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames


def audit(source,baseline,updates,projection):
    p=target_protocol()
    parent=read_parent(baseline,(201571,"1084ffda12a0fbaa08b80eaa1ddbed4a4da8a31ae87219c00f437f26261524a6"),
        (357885,"e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"),p)
    extra=read_parent(updates,(3059,"a090d4c0643e0f43a0381475945215b728f6f0955debb6f4be73daee2ec3b228"),
        (3232,"b7d96f0a41fa2a324d60574ff3cb1c6e12f9a235583290bb40b5f73ecec63fd9"),p)
    source_ledger=json.loads((projection/"ordinals.private.json").read_bytes())
    proofs=json.loads((projection/"series-links.private.json").read_bytes())
    entries={i:(loop,item) for (i,loop,k),item in zip(source_ledger,proofs,strict=True) if k==104 and i==item["ordinal"]}
    check(len(entries)==len(proofs) and entries.keys().isdisjoint(parent) and entries.keys().isdisjoint(extra),"Ordinal overlap")
    pinned(source,635140,SOURCE)
    old=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    active=defaultdict(list)
    records={}
    loop_counts=Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(old,raw)):
        if r["_eventid"] in FAMILY|BREAKS:
            user=r["_userid"]["m_userId"]
            active[user].append(i)
            loop_counts[user,r["_gameloop"]]+=1
            records[i]=(r,prev,frame)
    rebuilt=[]
    for i,(tick,proof) in entries.items():
        r,prev,frame=records[i]
        user=r["_userid"]["m_userId"]
        order=parent[proof["issuer"]]
        anchor=extra[proof["seed"]]
        check(proof["issuer"]<proof["seed"]<i and tick==r["_gameloop"] and (r["_eventid"],anchor["_eventid"],order["_eventid"])==(104,104,27)
              and order["_userid"]==anchor["_userid"]==r["_userid"] and order["m_sequence"]==anchor["m_sequence"],
              "Incorrect target order or initial anchor")
        pos=active[user].index(i)
        depth=proof["depth"]
        seq=order["m_sequence"]
        check(depth>0 and pos>=depth and active[user][pos-depth]==proof["seed"] and active[user][pos-1]==proof["previous_update"],
              "Nonconsecutive same-user updates")
        for n in active[user][pos-depth+1:pos+1]:
            saved=records[n][0]
            check(n in entries and saved["_eventid"]==104 and loop_counts[user,saved["_gameloop"]]==1
                  and entries[n][1]["seed"]==proof["seed"],"Unbound intermediate frame")
        check(r["m_sequence"] is None and digest(frame)==proof["source_enclosing_sha256"] and
              encode_game_events([{**r,"_gameloop":tick-prev}],old)==frame,"Source frame differs")
        rebuilt.append({**strip(r),"m_sequence":seq})
    wire=(projection/"game-inputs.private.bin").read_bytes()
    native=delta_rows(rebuilt,p)
    check(encode_game_events(rebuilt,p)==wire==native_encode(native) and [f.event for f in iter_game_events(wire)]==native,
          "Different projected bytes")
    return dict(rows=len(rebuilt),bytes=len(wire),sha256=digest(wire))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","updates","projection"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(json.dumps(audit(a.source,a.baseline,a.updates,a.projection)))
