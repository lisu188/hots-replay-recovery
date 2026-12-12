"""Close previously projected ordinary hero orders at the next state-two boundary."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from ordinary_closures_98858 import intervals
from paired_point_starts_98858 import FAMILY, history
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical

BASE = (271064, "8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
INDEX = (431912, "57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")


def direct(window,pos,parent):
    """Apply only after the ordinary-closure scan has established the two key histories."""
    if pos != 1 or [r["_eventid"] for _,r in window] != [27,103,105,103]:
        return False
    (a,order),(c,close),(p,prefix),(b,end) = window
    if set(order["m_data"]) != {"TargetUnit"} or any(i in parent for i in (c,p,b)):
        return False
    source = order["m_data"]["TargetUnit"]
    index,recycle = divmod(source["m_tag"],1 << 18)
    projected = parent[a]["m_data"]["TargetUnit"]
    unit = dict(source,m_tag=(index << 22) | recycle,m_snapshotUnitLink=projected["m_snapshotUnitLink"])
    check(parent[a] == dict(order,m_data={"TargetUnit":unit},m_cmdFlags=0x80108,m_vector=None),
          "Projected issuer changed")
    return True


def project(source,parent_dir,output):
    check(not output.exists(), "Use a fresh output directory")
    protocol = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,protocol)
    tracks = defaultdict(lambda:defaultdict(list))
    for i,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(i)
    old,raw = game(source,SOURCE,41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Unexpected game member")
    users,frames = history(old,raw)
    counts,distances = Counter(),Counter()
    additions = {}
    for u,items in users.items():
        for window,pos in intervals(items,parent,tracks[u],counts):
            if not direct(window,pos,parent):
                continue
            (a,issue),(c,close),_,(b,end) = window
            for n,row in window:
                prior,wire = frames[n]
                check(encode_physical(old,row,prior) == wire, "Different physical frame")
            key = issue["m_sequence"]
            result = dict(close,m_sequence=key)
            check(encode_physical(old,dict(result,m_sequence=None),frames[c][0]) == frames[c][1],
                  "Source reversal failed")
            check(c not in additions, "Duplicate ordinary close")
            additions[c] = result,[c,a,b,key,end["m_sequence"],[]]
            distances[str(end["_gameloop"]-close["_gameloop"])] += 1
    check(len(additions) == 6 and len(parent) == 26099, "Unexpected coverage")
    rows,anchors = zip(*(additions[i] for i in sorted(additions)))
    encoded = encode_game_events(rows,protocol)
    physical = delta_rows(rows,protocol)
    check(native_encode(physical) == encoded and [f.event for f in iter_game_events(encoded)] == physical
          and [strip(r) for r in protocol.decode_replay_game_events(encoded)] == list(rows),
          "Physical close stream mismatch")
    ledger = json.dumps([[a[0],r["_gameloop"],103] for a,r in zip(anchors,rows)],separators=(",",":")).encode()
    links = json.dumps(anchors,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=len(parent),rows=len(rows),counts=counts,
                   boundary_gap_loops=distances,anchors_sha256=digest(links),wire_bytes=len(encoded),
                   wire_sha256=digest(encoded),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                   state_two_translated=False,sync_added=0,playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(encoded)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issue-anchors.private.json").write_bytes(links)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","parent_dir","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args())),sort_keys=True,indent=2))
