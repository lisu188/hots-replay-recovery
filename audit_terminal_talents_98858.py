"""Check TEN terminal digests against original input ordinals, player results and scoreboard slots."""
import argparse
from collections import defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from clocked_objective_stats import item, stat
from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def source_values(original,talent_report):
    pinned(original,635140,SOURCE)
    names=json.loads(talent_report.read_bytes())["purchases"]
    details_by_index={r["source_ordinal"]:r for r in names}
    check(len(details_by_index)==len(names)==70,"Historical selection manifest differs")
    p=load_protocol(41810)
    with closing(MPQArchive(original)) as archive:
        slots=p.decode_replay_initdata(read_member(archive,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        details=p.decode_replay_details(read_member(archive,"replay.details"))["m_playerList"]
        track=list(p.decode_replay_tracker_events(read_member(archive,"replay.tracker.events")))
        game=read_member(archive,"replay.game.events")
    by_slot={v["m_workingSetSlotId"]:v for v in details}
    setup={r["m_userId"]:(r["m_playerId"],slots[r["m_slotId"]]) for r in track if r["_eventid"]==9}
    score,=[r for r in track if r["_eventid"]==11]
    level,=[v for v in score["m_instanceList"] if v["m_name"]==b"Level"]
    awards={}
    for r in track:
        if r.get("m_eventName")==b"TalentChosen":
            n,=[v["m_value"] for v in r["m_intData"] if v["m_key"]==b"PlayerID"]
            title,=[v["m_value"] for v in r["m_stringData"] if v["m_key"]==b"PurchaseName"]
            check((r["_gameloop"],n) not in awards,"Ambiguous source award")
            awards[r["_gameloop"],n]=title
    output={}
    for player,slot in setup.values():
        idx=slot["m_workingSetSlotId"]
        entry,=level["m_values"][idx]
        result=by_slot[idx]["m_result"]
        check(result in (1,2),"Missing recorded result")
        output[player]=dict(player=player,hero="Hero"+slot["m_hero"].decode(),
                            team_level=entry["m_value"],outcome={1:"Win",2:"Loss"}[result],
                            map="DragonShire",assigned_tiers=[],unresolved_tiers=[])
    observed=0
    for i,r in enumerate(p.decode_replay_game_events(game)):
        if r["_eventid"]!=110:
            continue
        v=details_by_index[i]
        player=setup[r["_userid"]["m_userId"]][0]
        dest=output[player]
        check(awards[r["_gameloop"]+1,player]==v["source_talent"].encode() and dest["hero"]==v["hero"]
              and r["m_index"]==v["source_index"],"Source purchase and receipt disagree")
        if v["result"]=="projected":
            check(not dest["unresolved_tiers"] and len(dest["assigned_tiers"])+1==v["target_tier"],
                  "Purchase followed an unresolved tier")
            dest["assigned_tiers"].append(v["target_talent"])
        else:
            dest["unresolved_tiers"].append(v["source_tier"])
        observed+=1
    check(observed==70 and all(len(r["assigned_tiers"])+len(r["unresolved_tiers"])==7 for r in output.values()),
          "Incomplete source coverage")
    return output


def compare(values,clock,wire,partial):
    p=target_protocol()
    projected=[]
    for n,r in sorted(values.items()):
        if r["unresolved_tiers"]:
            continue
        data=[item(b"Hero",r["hero"].encode()),item(b"Win/Loss",r["outcome"].encode()),item(b"Map",r["map"].encode())]
        data.extend(item(f"Tier {i} Choice".encode(),t.encode()) for i,t in enumerate(r["assigned_tiers"],1))
        projected.append(stat(clock,b"EndOfGameTalentChoices",[item(b"PlayerID",n),item(b"Level",r["team_level"])],None,data))
    check(encode_tracker_events(projected,p)==wire,"Wrong wire or incomplete player emitted")
    check([r for _,r in sorted(values.items()) if r["unresolved_tiers"]]==partial,
          "Incorrect qualification or attribution in partial players")
    return len(projected)


def audit(original,talent_report,projection):
    expected=source_values(original,talent_report)
    wire=(projection/"terminal-talents.private.bin").read_bytes()
    partial=json.loads((projection/"partial.private.json").read_bytes())
    # Independent old source statistic establishes the original end-of-match loop.
    p=load_protocol(41810)
    with closing(MPQArchive(original)) as arc:
        loops={r["_gameloop"] for r in p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events"))
               if r.get("m_eventName")==b"EndOfGameXPBreakdown"}
    clock,=loops
    complete=compare(expected,clock,wire,partial)
    changed=deepcopy(partial)
    changed[0]["assigned_tiers"].append("unverified")
    omitted=deepcopy(partial)
    omitted[0]["unresolved_tiers"]=[]
    mutations=[(clock+16,wire,partial),(clock,wire,changed),(clock,wire,omitted),(clock,wire[:-1],partial)]
    for args in mutations:
        try:
            compare(expected,*args)
        except ValueError:
            continue
        raise ValueError("A changed target projection passed validation")
    return dict(complete_players=complete,partial_players=len(partial),source_purchase_and_award_pairs=70,
                confirmed_tier_fields=sum(len(v["assigned_tiers"]) for v in expected.values()),
                negative_checks=len(mutations),wire_bytes=len(wire),wire_sha256=digest(wire))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","talent_report","projection"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
