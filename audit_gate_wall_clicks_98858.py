"""Reproduce the detached wall and gate inputs from original physical clicks and map object ranks."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from map_startup_identity import parse_objects
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source,package,baseline,stream):
    p=load_protocol(41810);q=target_protocol()
    pinned(source,635140,SOURCE)
    pinned(package,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    base=json.loads(pinned(baseline,368371,"e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"))
    prior={v[0] for v in base}
    with closing(MPQArchive(source)) as arc,closing(MPQArchive(package)) as target:
        raw=read_member(arc,"replay.game.events")
        tracker=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        objects=parse_objects(read_member(target,"Objects"))
    counts=Counter(); ledger=[]; rewritten=[];cursor=previous=0;states=timeline(tracker)
    names={"TownWallRadial18L3","TownGateL3VerticalRightVisionBlocked","TownGateL3BRULTRVisionBlocked","TownWallRadial4L2"}
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        k,t=r["_eventid"],r["_gameloop"]; size,rem=divmod(r["_bits"],8)
        check(not rem,"unaligned")
        if k==39:
            rank,generation=divmod(r["m_unitTag"],262144)
            if generation==1 and rank<len(objects) and objects[rank].unit_type in names:
                state=at(states.get((rank,generation),()),t)
                check(state and state[0]<t and state[3] and state[1]==objects[rank].unit_type and
                      encode_game_events([{**r,"_gameloop":t-previous}],p)==raw[cursor:cursor+size],"historical gate lifetime/bytes")
                ledger.append([i,t,39])
                check(i not in prior,"repeated ordinal")
                rewritten.append({**r,"m_unitTag":(rank<<22)+generation})
                counts[objects[rank].unit_type]+=1
        cursor+=size;previous=t
    expected=encode_game_events(rewritten,q)
    wire=(stream/"game-inputs.private.bin").read_bytes()
    index=(stream/"ordinals.private.json").read_bytes()
    check(cursor==len(raw) and len(ledger)==39 and json.loads(index)==ledger and expected==wire,"whole detached output differs")
    changed=[dict(r) for r in rewritten];changed[0]["m_unitTag"]+=1
    check(encode_game_events(changed,q)!=wire,"changed generation undetected")
    return dict(count=len(ledger),types=counts,prior_rows=len(prior),overlap=0,changed_generation_detected=True,
                game_bytes=len(wire),game_sha256=sha256(wire).hexdigest(),ledger_bytes=len(index),ledger_sha256=sha256(index).hexdigest())

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","package","baseline","stream","report"):cli.add_argument(n,type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(audit(**args),indent=2)+"\n").encode())
