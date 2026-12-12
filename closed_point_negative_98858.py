"""Reproduce the command-close counterexample directly from the independent game member."""
import argparse
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import iter_frames

KEY = "e5fcc429652760a536ec4e1721ce0bb4b4bae37f0e66bb21426dac7ff1c235e1"


def measure(source):
    pinned(source, 1332971, KEY)
    protocol = target_protocol()
    with closing(MPQArchive(source)) as arc:
        head = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check(v["m_build"] == v["m_baseBuild"] == head["m_dataBuildNum"] == 98858 and
              head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong build")
        game = read_member(arc,"replay.game.events")
    by_user = {}
    for i, (e, previous, frame) in enumerate(iter_frames(protocol,game)):
        if not 8785 <= i <= 8854 or e["_eventid"] not in (25,27,28,29,101,102,103,104,105):
            continue
        check(encode_game_events([dict(e, _gameloop=e["_gameloop"]-previous)],protocol) == frame,
              "Wrong enclosing bytes")
        by_user.setdefault(e["_userid"]["m_userId"],[]).append(
            [i,e["_gameloop"],e["_eventid"],e.get("m_sequence"),e.get("m_state"),digest(frame)])
    rows, = [a for a in by_user.values() if a[0][0] == 8785]
    check([r[2] for r in rows] == [27,27,104,104,104,104,103,27,103] and
          [r[3] for r in rows] == [121,120,120,120,120,120,121,122,120] and
          rows[6][4] == rows[-1][4] == 0, "Different counterexample")
    check(rows[1][1]-rows[0][1] == rows[7][1]-rows[6][1] == 2, "Different gap")
    return dict(build=98858,sheet=27895,source=KEY,game=digest(game),
                fields=["ordinal","loop","event","sequence","state","frame_sha256"],rows=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    result = measure(args.source)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,indent=2)+"\n").encode())
    print([x[:5] for x in result["rows"]])
