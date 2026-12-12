"""Independently verify the 105 first-switch branch in the context of physical source records."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from encoders import encode_game_events
from first_sync_game import game
from first_unit_switch_98858 import INDEX, PARENT
from literal_inputs_98785 import SOURCE, check, digest, pinned
from point_sessions_98785 import strip
from unit_target_fields_98858 import TargetField


def audit(source,parent,fields,branch):
    field = TargetField()
    p = field.p
    baseline = read_parent(parent,PARENT,INDEX,p)
    payload = pinned(fields/"unit-targets.private.bin",43900,"f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f")
    locs = pinned(fields/"unit-targets.private.jsonl",467150,"1c5c0d1324d00411c6dcba0ccd84b895ad8e404a947dc3fd5124813cb815441d")
    locations = {v["ordinal"]:v for v in map(json.loads,locs.splitlines())}
    ledger = json.loads((branch/"ordinals.private.json").read_bytes())
    (i,t,k), = ledger
    wire = (branch/"game-inputs.private.bin").read_bytes()
    row, = map(strip,p.decode_replay_game_events(wire))
    check(k==105 and i not in baseline and i in locations and encode_game_events([row],p)==wire,"Wrong ordinal or payload")
    loc = locations[i]
    user = loc["user"]
    proto,raw = game(source,SOURCE,41810)
    history = []
    pos = 0
    for j,r in enumerate(proto.decode_replay_game_events(raw)):
        size,tail = divmod(r.pop("_bits"),8)
        check(size and not tail,"Invalid frame size")
        if r["_userid"]["m_userId"]==user and r["_eventid"] in (25,27,28,29,101,102,103,104,105):
            history.append((j,r))
        if i==j:
            check(loc["source_frame_sha256"]==digest(raw[pos:pos+size]),"Wrong source frame")
            slot = len(history)-1
        pos+=size
    check(pos==len(raw) and j==104256 and slot>0 and history[slot][0]==i,"Truncated source or wrong user")
    ix,cmd = history[slot-1]
    src = history[slot][1]
    seq = cmd["m_sequence"]
    check(ix in baseline and cmd["_eventid"]==27 and cmd["m_cmdFlags"]==0x100108 and
          cmd["m_abil"] is None and cmd["m_otherUnit"] is None and cmd["m_unitGroup"] is None and
          baseline[ix]["m_sequence"]==seq and
          sum(r["_eventid"]==27 and r["m_sequence"]==seq for _,r in history)==1,"Bad earlier command")
    a,b = cmd["m_data"]["TargetUnit"],src["m_target"]
    check(a["m_tag"]!=b["m_tag"] and a["m_snapshotPoint"]!=b["m_snapshotPoint"] and
          a["m_targetUnitFlags"]==b["m_targetUnitFlags"]==111 and a["m_timer"]==b["m_timer"]==0 and
          src["_gameloop"]==t==loc["loop"] and src["_eventid"]==105,"Different switch")
    for _,r in history[slot:]:
        check(r["m_sequence"] is None,"Explicit reference")
        if r["_eventid"]!=105:
            check(r["_eventid"]==103 and r["m_state"]==0,"Not closed by state zero")
            break
    else:
        raise ValueError("No following close")

    def verify(event):
        check(event==dict(src,m_target=event["m_target"],m_sequence=seq),"Reference mismatch")
        data,bits,_ = field.encode(event["m_target"])
        check(bits==loc["bits"] and data==payload[loc["offset"]:loc["offset"]+20],"Detached target mismatch")
    verify(row)
    rejected=[]
    for name in ("absent","wrong_key","tag","height"):
        bad=deepcopy(row)
        if name=="absent":
            bad["m_sequence"]=None
        elif name=="wrong_key":
            bad["m_sequence"]+=1
        elif name=="tag":
            bad["m_target"]["m_tag"]+=1
        else:
            bad["m_target"]["m_snapshotPoint"]["z"]+=1
        altered,=p.decode_replay_game_events(encode_game_events([bad],p))
        try:
            verify(strip(altered))
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError("Corruption accepted")
    return dict(count=1,checked=104257,rejected=rejected,wire_sha256=digest(wire),sync_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for n in ("source","parent","fields","branch"):
        cli.add_argument(n,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
