"""Audit the two reconstructed orders and the physical target fields they share with unit updates."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from command_snapshot_owners import OwnerHistory
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import PROFILE, _profile
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames

UNIT = "TownCannonTowerL3Standalone"


def shared_target_type(p):
    def fields(event):
        return {k:v for k,v,_ in p.typeinfos[p.game_event_types[event][0]][1][0]}
    selector = p.typeinfos[fields(27)["m_data"]]
    check(selector[0]=="_choice" and selector[1][1][2]==("TargetUnit",fields(105)["m_target"]),
          "Different named target types")
    records,roots = _profile(PROFILE)
    order = records[roots[27]]["field_types"][2]
    choices = records[records[order]["element_type"]]
    unit = choices["field_types"][choices["tags"].index(2)]
    update = records[roots[105]]["field_types"][1]
    check(records[unit]["kind"]==records[update]["kind"]=="USER"
          and records[unit]["element_type"]==records[update]["element_type"]==145,"Different native target types")
    return fields(105)["m_target"],145


def audit(source, report, branch):
    pinned(source,635140,SOURCE)
    m = report.read_bytes().replace(b"\r\n",b"\n")
    check(digest(m)=="2be64883bbbb82b0fe52a44ce77b5cd6aab704ed6bd96ec28eb43073a4eca884","Wrong tower evidence")
    info = json.loads(m)
    old = load_protocol(41810)
    p = target_protocol()
    named,native = shared_target_type(p)
    data = pinned(branch/"game-inputs.private.bin",info["standalone_bytes"],info["wire_sha256"])
    ids = json.loads(pinned(branch/"ordinals.private.json",35,info["ledger_sha256"]))
    new = {i:r for (i,t,k),r in zip(ids,p.decode_replay_game_events(data),strict=True)
           if (t,k)==(r["_gameloop"],r["_eventid"])}
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc,"replay.game.events")
        tracker = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,owners = timeline(tracker),OwnerHistory(tracker)
    anchors = {}
    updates = Counter()
    seen = set()
    for i,(r,prev,frame) in enumerate(iter_frames(old,raw)):
        if r["_eventid"] not in (27,105):
            continue
        target = r["m_data"].get("TargetUnit") if r["_eventid"]==27 else r["m_target"]
        if not target:
            continue
        tick = r["_gameloop"]
        key = divmod(target["m_tag"],1<<18)
        state = at(states.get(key,()),tick)
        if not state or state[1]!=UNIT or not state[3] or state[0]>=tick:
            continue
        pair,reason = owners.lookup(target["m_tag"],tick,18)
        check(reason=="alive" and pair==(target["m_snapshotControlPlayerId"],target["m_snapshotUpkeepPlayerId"]),
              "Owner discrepancy")
        check(encode_physical(old,r,prev)==frame and target["m_snapshotUnitLink"]==534,"Physical target differs")
        expected = dict(target,m_tag=(key[0]<<22)+key[1],m_snapshotUnitLink=info["label"])
        if r["_eventid"]==27:
            check(i in new and r["m_cmdFlags"]==0x100108 and r["m_abil"] is None,"Unexpected original issue")
            transformed = dict(strip(r),m_data={"TargetUnit":expected},m_cmdFlags=0x80108,m_vector=None)
            check(transformed==strip(new[i]),"Unexpected change in implicit order")
            anchors[key] = (i,expected)
            seen.add(i)
        elif key in anchors and anchors[key][1]==expected:
            updates[anchors[key][0]]+=1
        else:
            updates["unanchored"]+=1
    check(seen==set(new) and len(seen)==2,"Incomplete branch")
    return dict(named_target=named,native_target=native,orders=len(seen),historical_updates=updates.total(),
                identical_targets_after_order={str(k):n for k,n in updates.items()},complete_updates_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","report","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2))
