"""Assemble the known terminal tracker rows in player order with explicit gaps between them."""
import argparse
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_end_score_98858 import DEAD, TALENTS
from match_objectives_98858 import number
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from terminal_talents_98858 import json_bytes
from verify_signed_tracker import frames


DEATH_REPORT="fb4049163ccc8a6c6a13585b10bfeab8d6b95f645954a8a4fa02e04667858881"
TALENTS_REPORT="7bce309203e9be50661a9a42d32c683756efdd5914c0893ecb9780eecfd0758e"
EXTENDED_TALENTS_REPORT="29bc3c2b0e59aafe79191a8b5ba2458a8e595bb4629c2b8ad46aa95f7e193ac1"
LOCUST_TALENTS_REPORT="36a5279ddabbdc9098ce58695d54f5fe2f91de02019d3bd6d2bf28adabcce31c"


def score_slots(original):
    protocol=load_protocol(41810)
    with closing(MPQArchive(original)) as archive:
        rows=list(protocol.decode_replay_tracker_events(read_member(archive,"replay.tracker.events")))
        lobby=protocol.decode_replay_initdata(read_member(archive,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    result={r["m_playerId"]:lobby[r["m_slotId"]]["m_workingSetSlotId"] for r in rows if r["_eventid"]==9}
    check(set(result)==set(range(1,11)) and len(set(result.values()))==10,"Working-set slots differ")
    return result


def generate(original,death_report,death_stream,talent_directory,output):
    pinned(original,635140,SOURCE)
    d=json.loads(pinned(death_report,11089,DEATH_REPORT))
    raw_talents=(talent_directory/"receipt.json").read_bytes()
    receipt_key=digest(raw_talents)
    check((len(raw_talents),receipt_key) in ((1852,TALENTS_REPORT),(1959,EXTENDED_TALENTS_REPORT),
                                            (2600,LOCUST_TALENTS_REPORT)),
          "Unknown terminal talent receipt")
    t=json.loads(raw_talents)
    check((d["source"],d["target_root"],t["original"],t["root"])==(SOURCE,ROOT,SOURCE,ROOT),"Different match or build")
    protocol=target_protocol()
    clock=t["conditional_loop"]
    measured=d["original"]
    check(measured["conditional_batch_loop"]==clock,"Different end-of-match clock")
    dead=pinned(death_stream,measured["detached_bytes"],measured["detached_sha256"])
    picks=pinned(talent_directory/"terminal-talents.private.bin",t["wire_bytes"],t["wire_sha256"])
    partial=(talent_directory/"partial.private.json").read_bytes()
    check(digest(partial)==t["partial_sha256"],"Partial talents changed")
    by_player={}
    for n,(r,prev,off,size) in enumerate(frames(dead,protocol),1):
        check((r["m_eventName"],number(r,"m_intData",b"PlayerID"),r["_gameloop"],prev)==(DEAD,n,0,0)
              and number(r,"m_fixedData",b"Time")==4096*measured["seconds"][n-1],
              "Wrong clock, player or fixed duration in death frame")
        raw=dead[off:off+size]
        check(encode_tracker_events([r],protocol)==raw,"Death frame changed in isolation")
        by_player[n]=[{**r,"_gameloop":clock}]
    check(set(by_player)==set(range(1,11)),"Missing terminal death frame")
    for r,*_ in frames(picks,protocol):
        n=number(r,"m_intData",b"PlayerID")
        check(r["m_eventName"]==TALENTS and r["_gameloop"]==clock and len(by_player[n])==1,"Unexpected talent digest")
        by_player[n].append(r)
    check([n for n,rs in by_player.items() if len(rs)==2]==t["complete_players"],"Wrong complete talent digests")
    rows=[r for rs in by_player.values() for r in rs]
    wire=encode_tracker_events(rows,protocol)
    reread=frames(wire,protocol)
    check([r for r,*_ in reread]==rows,"Terminal tracker readback failed")
    index=[dict(offset=off,length=size,player=number(r,"m_intData",b"PlayerID"),event=r["m_eventName"].decode())
           for r,_,off,size in reread]
    mapping=score_slots(original)
    values={mapping[n]:measured["seconds"][n-1] for n in by_player}
    files={"terminal.private.bin":wire,"wire-index.private.json":json_bytes(index),
           "partial-talents.private.json":partial,"time-spent-dead-score.private.json":json_bytes(values)}
    info=dict(original=SOURCE,root=ROOT,build=98858,conditional_clock=clock,tracker_records=len(rows),
              complete_talent_digests=t["complete_players"],partial_talent_digests=t["partial_players"],
              death_digests=len(by_player),score_cells=len(values),score_sample_time=None,
              unresolved_xp_digests=10,complete_terminal_batch=False,native_playback_verified=False,
              dependencies=dict(deaths=DEATH_REPORT,talents=receipt_key),
              files={name:dict(bytes=len(raw),sha256=digest(raw)) for name,raw in files.items()})
    check(not output.exists(),"Choose a fresh output directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"terminal"
        stage.mkdir()
        for name,value in files.items():
            (stage/name).write_bytes(value)
        (stage/"receipt.json").write_bytes(json_bytes(info))
        stage.rename(output)
    return info


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","death_report","death_stream","talent_directory","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),sort_keys=True))
