"""Independently replay ground-height arithmetic and compare source changes on the admitted frames."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path
import struct

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,check,digest,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical,iter_frames


def audit(source,well,branch):
    pinned(source,635140,SOURCE)
    pinned(well,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    with closing(MPQArchive(well)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    width, = struct.unpack_from("<I",grid,8)
    old = load_protocol(41810)
    p = target_protocol()
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc,"replay.game.events")
        states = timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    links = {"HeroKaelthas":632,"HeroGreymane":614,"HeroAnubarak":468}
    converted = []
    ledger = []
    differences = 0
    for i,(r,prev,frame) in enumerate(iter_frames(old,game)):
        if r["_eventid"]!=27 or r["m_abil"]!={"m_abilLink":261,"m_abilCmdIndex":0,"m_abilCmdData":None}:
            continue
        t = r["m_data"]["TargetUnit"]
        index,gen = divmod(t["m_tag"],1<<18)
        state = at(states.get((index,gen),()),r["_gameloop"])
        if not state or not state[3] or state[1] not in links or state[0]>=r["_gameloop"]:
            continue
        x,y,z = [t["m_snapshotPoint"][k] for k in "xyz"]
        left,dx = divmod(x,4096)
        top,dy = divmod(y,4096)
        rows = []
        for v in (top,top+1):
            o = 64+(v*width+left)*4
            a,b = struct.unpack_from("<HxxH",grid,o)
            rows.append((4096-dx)*a*16+dx*b*16)
        whole,frac = divmod((4096-dy)*rows[0]+dy*rows[1],4096**2)
        two_stage = ((4096-dy)*(rows[0]>>12)+dy*(rows[1]>>12))>>12
        if not frac or two_stage!=z:
            continue
        check(r["m_cmdFlags"]==0x200100 and encode_physical(old,r,prev)==frame,"Different original order")
        snap = dict(t,m_tag=index*(1<<22)+gen,m_snapshotUnitLink=links[state[1]])
        converted.append(dict(strip(r),m_data={"TargetUnit":snap},m_cmdFlags=0x100100,m_vector=None))
        ledger.append([i,r["_gameloop"],27])
        differences+=int(whole!=z)
    wire = (branch/"game-inputs.private.bin").read_bytes()
    check(json.loads((branch/"ordinals.private.json").read_bytes())==ledger and
          encode_game_events(converted,p)==wire and
          [strip(r) for r in p.decode_replay_game_events(wire)]==converted,"Wrong fractional Slam branch")
    return dict(orders=len(ledger),single_floor_differences=differences,bytes=len(wire),sha256=digest(wire))


if __name__=="__main__":
    cli = ArgumentParser()
    for key in ("source","well","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args()))))
