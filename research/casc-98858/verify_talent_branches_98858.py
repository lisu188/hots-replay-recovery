"""Audit both private 98858 talent branches against original event ordinals and award owners."""

import argparse
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import history, stat
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source, current, conditional, prior_receipt):
    p = load_protocol(41810)
    target = target_protocol()
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        setup, _, _ = history(list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events"))))
        events = {i: r for i,r in enumerate(p.decode_replay_game_events(read_member(arc,"replay.game.events")))
                  if r["_eventid"]==110}
    old = json.loads(prior_receipt.read_bytes())
    check(len(events)==70 and old["target_build"]==98785 and old["source_sha256"]==SOURCE,
          "Different source selections or historical receipt")
    prior = {r["source_ordinal"]:r for r in old["purchases"] if r["result"]=="projected"}
    branches=[]
    for folder in (current, conditional):
        ordinals = json.loads((folder/"ordinals.private.json").read_bytes())
        raw = (folder/"game-inputs.private.bin").read_bytes()
        award_wire = (folder/"talent-awards.sparse.private.bin").read_bytes()
        rows = list(target.decode_replay_game_events(raw))
        check(len(rows)==len(ordinals) and sum(r["_bits"] for r in rows)==len(raw)*8,"Bad frame boundaries")
        observed = {}
        awards = []
        expected = []
        for (i,tick,kind), r in zip(ordinals,rows):
            e = events[i]
            old_pick = prior[i]
            check(i not in observed and kind==110 and tick==e["_gameloop"] and old_pick["source_index"]==e["m_index"],
                  "Different source event")
            value = {k:v for k,v in e.items() if k!="_bits"}
            value["m_index"] = old_pick["target_index"]
            check({k:v for k,v in r.items() if k!="_bits"}==value, "Other source fields changed")
            expected.append(value)
            awards.append(stat(tick+1,setup[e["_userid"]["m_userId"]][1],old_pick["target_talent"]))
            observed[i]=value
        check(encode_game_events(expected,target)==raw and encode_tracker_events(awards,target)==award_wire,
              "Private game or award bytes differ")
        branches.append(observed)
    direct, transferred=branches
    check(len(direct)==28 and transferred.keys()==prior.keys() and len(prior)==41 and
          all(transferred[i]==v for i,v in direct.items()), "Branches or historical coverage differ")
    return dict(source=70,current_native_supported=28,prior_cell_supported=41,
                conditional_only=len(transferred)-len(direct),original_ordinals_and_owners_rechecked=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","current","conditional","prior_receipt"):
        cli.add_argument(n,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2))
