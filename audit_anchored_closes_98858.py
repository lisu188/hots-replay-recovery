"""Reproduce the original closing frames and the additive stream from verified parent keys."""
import argparse
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames


def audit(source, baseline, unit_updates, result):
    p=target_protocol()
    before=read_parent(baseline,(193580,"ad45d47b9a974a11621ba894ff0f3195414f574df4c6be1caa0e21899bde67fc"),
                       (351228,"fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb"),p)
    units=read_parent(unit_updates,(696,"6c0164cac7601f2e894d5695c32b4e95d2121a786044e171e95d3ef18a0a173a"),
                      (467,"5d7ffe94f9dbce53b5afc11f565e28cb8aa7c37998a2312f47da54feaf3ca8bd"),p)
    parents={**before,**units}
    old=load_protocol(41810)
    pinned(source,635140,SOURCE)
    index=json.loads((result/"ordinals.private.json").read_bytes())
    proofs=json.loads((result/"issuer-links.private.json").read_bytes())
    claims={i:(tick,proof) for (i,tick,k),proof in zip(index,proofs,strict=True) if k==103 and i==proof["ordinal"]}
    check(len(claims)==len(index) and set(parents).isdisjoint(claims),"Duplicate or existing closing ordinal")
    expected=[]
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    for i,(r,prev,physical) in enumerate(iter_frames(old,raw)):
        if i not in claims:
            continue
        tick,proof=claims[i]
        cmd,upd=parents[proof["issuer"]],parents[proof["anchor"]]
        check(proof["issuer"]<proof["anchor"]<i and cmd["_eventid"]==27 and upd["_eventid"] in (104,105)
              and (r["_eventid"],r["m_state"],r["_gameloop"])==(103,0,tick) and
              cmd["_userid"]==upd["_userid"]==r["_userid"] and cmd["m_sequence"]==upd["m_sequence"],
              "Incorrect typed order or update anchor")
        check(digest(physical)==proof["source_enclosing_sha256"] and r["m_sequence"] in (None,cmd["m_sequence"])
              and encode_game_events([{**r,"_gameloop":tick-prev}],old)==physical,"Incorrect physical source close")
        expected.append({**strip(r),"m_sequence":upd["m_sequence"]})
    actual=(result/"game-inputs.private.bin").read_bytes()
    native=delta_rows(expected,p)
    check(len(expected)==len(index) and encode_game_events(expected,p)==actual==native_encode(native)
          and [f.event for f in iter_game_events(actual)]==native and
          [strip(r) for r in p.decode_replay_game_events(actual)]==expected,"Additive close stream differs")
    return dict(verified_rows=len(expected),verified_source_frames=len(expected),bytes=len(actual),sha256=digest(actual))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","unit_updates","result"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(json.dumps(audit(a.source,a.baseline,a.unit_updates,a.result)))
