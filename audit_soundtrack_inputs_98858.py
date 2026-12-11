"""Rebuild every 98858 TEN intro acknowledgement and check its source ordinal and reporter."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source, music, baseline, greymane):
    p = load_protocol(41810)
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
        tracker=read_member(arc,"replay.tracker.events")
    participants={r["m_userId"] for r in p.decode_replay_tracker_events(tracker) if r["_eventid"]==9 and
                  r["_gameloop"]==0 and r["m_userId"] is not None}
    expected, frames, ledger = [], [], []
    seen=Counter()
    offset=prev=last=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        tick=r["_gameloop"]
        size, remainder = divmod(r["_bits"],8)
        check(not remainder and size>0 and tick>=prev,"Original alignment")
        if r["_eventid"]==64:
            check(r["m_soundtrack"]==96 and r["_event"]=="NNet.Game.STriggerSoundtrackDoneEvent" and
                  encode_game_events([{**r,"_gameloop":tick-prev}],p)==raw[offset:offset+size],
                  "Source completion fields differ")
            user=r["_userid"]["m_userId"]
            check(user in participants,"Nonparticipant soundtrack reporter")
            seen[user]+=1
            expected.append({**{k:v for k,v in r.items() if k != "_bits"},"m_soundtrack":194})
            frames.append(GameEvent(tick-last,user,64,(194,)))
            ledger.append([i,tick,64])
            last=tick
        offset,prev=offset+size,tick
    check(offset==len(raw) and len(ledger)==46 and (ledger[0][1],last)==(887,1130),"Incomplete source coverage")
    wire=(music/"game-inputs.private.bin").read_bytes()
    idx=(music/"ordinals.private.json").read_bytes()
    current=target_protocol()
    check(idx==json.dumps(ledger,separators=(",",":")).encode() and wire==native_encode(frames)==
          encode_game_events(expected,current) and [fr.event for fr in iter_game_events(wire)]==frames and
          [{k:v for k,v in r.items() if k!="_bits"} for r in current.decode_replay_game_events(wire)]==expected,
          "Different source cadence or target payload")
    existing=set()
    for path,size,sha in ((baseline,21338,"fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb"),
                          (greymane,321,"c7c46482b3788ff6a294df6b55b729ba74805e3478fe3762e837c1a86e8fde8f")):
        data=path.read_bytes()
        group={r[0] for r in json.loads(data)}
        check(len(group)==size and sha256(data).hexdigest()==sha and not existing&group,"Wrong baseline")
        existing.update(group)
    check(not existing & {i for i,_,_ in ledger},"Repeated source index")
    return dict(rows=len(ledger),reporter_multiplicities=sorted(seen.values()),combined_baseline=len(existing),
                overlap=0,game_bytes=len(wire),game_sha256=sha256(wire).hexdigest(),ledger_sha256=sha256(idx).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","music","baseline","greymane"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_text(json.dumps(audit(**args),indent=2)+"\n",encoding="utf-8")
