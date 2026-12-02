"""Verify the detached Sonya row using other players' target snapshots; exercise the frozen Phoenix criterion."""

import argparse
from collections import Counter
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import CURRENT,check
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from phoenix_issues_98785 import scan as phoenix_scan
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from sonya_selection_98785 import CONTROL


def verify(source,control,candidate):
    p=target_protocol();old=load_protocol(41810)
    check(sha256(source.read_bytes()).hexdigest()==SOURCE and sha256(control.read_bytes()).hexdigest()==CONTROL,
          "Unexpected capture")
    with closing(MPQArchive(control)) as arc:
        tr=list(p.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
        raw=arc.read_file("replay.game.events")
    birth,=[r for r in tr if r.get("m_unitTypeName")==b"HeroBarbarian" and r["_gameloop"]<=82]
    pl=birth["m_controlPlayerId"]
    uid,=[r["m_userId"] for r in tr if r["_eventid"]==9 and r["m_playerId"]==pl]
    tag=(birth["m_unitTagIndex"]<<22)|birth["m_unitTagRecycle"]
    links=Counter()
    for r in p.decode_replay_game_events(raw):
        if r["_userid"]["m_userId"]==uid:continue
        data=r.get("m_data",{}).get("TargetUnit") if r["_eventid"]==27 else (r["m_target"] if r["_eventid"]==105 else None)
        if data and data["m_tag"]==tag and data["m_snapshotControlPlayerId"]==pl and data["m_snapshotUpkeepPlayerId"]==pl:
            links[data["m_snapshotUnitLink"]]+=1
    (link,n),=links.items()
    check(n==284 and link==542,"Independent target snapshots disagree")
    with closing(MPQArchive(source)) as arc:
        game=arc.read_file("replay.game.events")
    row=next(r for i,r in enumerate(old.decode_replay_game_events(game)) if i==421)
    modified=deepcopy(row);delta=modified["m_delta"];g,=delta["m_addSubgroups"];oldtag,=delta["m_addUnitTags"]
    check((row["_eventid"],row["_gameloop"],g["m_unitLink"],oldtag>>18,oldtag&((1<<18)-1))==(28,84,63,180,1),"Original row differs")
    g["m_unitLink"]=link
    delta["m_addUnitTags"]=[(180<<22)|1]
    raw=(candidate/"game-inputs.private.bin").read_bytes()
    index=(candidate/"ordinals.private.json").read_bytes()
    check(json.loads(index)==[[421,84,28]] and encode_game_events([modified],p)==raw,"Detached source coordinate or payload differs")
    sig,_,cases=phoenix_scan(control,CONTROL,1339241,CURRENT)
    check(sig==(388,1048832),"Independent Phoenix holdout has different native ability link")
    return dict(control=CONTROL,projected_sonya_game_sha256=sha256(raw).hexdigest(),
                projected_sonya_ledger_sha256=sha256(index).hexdigest(),other_player_snapshots=n,
                heldout_phoenix=dict(award_loops=cases["heroic_award_loops"],lifetimes=cases["complete_lives"],
                unique_terminal_cell_issues=cases["uniquely_linked_lives"],unresolved_lives=cases["unresolved_lives"],
                link=sig[0],flags=sig[1]))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","control","candidate"):cli.add_argument(n,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
