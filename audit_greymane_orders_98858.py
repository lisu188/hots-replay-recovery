"""Reproduce the detached Greymane stream from physical 41810 frames and audit its coverage."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source, candidate, baseline):
    p = load_protocol(41810)
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc,"replay.game.events")
        timeline_by_tag = timeline(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    players = {s["m_userId"]:n for n,s in enumerate(lobby,1) if s["m_hero"]==b"Greymane" and
               s["m_control"]==2 and not s["m_observe"]}
    selected = {u:set() for u in players}
    pairs = {548:351, 549:352, 550:353, 552:355}
    counts = Counter()
    skipped, reconstructed, index = [], [], []
    previous = offset = 0
    for i, original in enumerate(p.decode_replay_game_events(raw)):
        length, partial = divmod(original["_bits"],8)
        check(not partial, "Misaligned original event")
        row = {k:v for k,v in original.items() if k != "_bits"}
        kind, tick, user = row["_eventid"], row["_gameloop"], row["_userid"]["m_userId"]
        if kind == 28 and user in players:
            change=row["m_delta"]
            selected[user]=set(remove_items(sorted(selected[user]),change["m_removeMask"]))|set(change["m_addUnitTags"])
        if kind == 27 and row["m_abil"] and row["m_abil"]["m_abilLink"] in pairs:
            link = row["m_abil"]["m_abilLink"]
            check(user in players and row["m_abil"]["m_abilCmdIndex"]==0 and row["m_abil"]["m_abilCmdData"] is None
                  and encode_game_events([{**row,"_gameloop":tick-previous}],p)==raw[offset:offset+length],
                  "Different original physical command")
            tags=selected[user]
            state=at(timeline_by_tag.get(divmod(next(iter(tags),0),1<<18),()),tick)
            if len(tags)!=1 or not state or state[0]>=tick or state[1:]!=("HeroGreymane",players[user],True):
                skipped.append(dict(ordinal=i,loop=tick,source_link=link,selected_count=len(tags),
                                    last_transition=None if state is None else state[0],
                                    active=None if state is None else bool(state[3])))
            else:
                # Check all original fields; these are the only two changed fields and one added field.
                new = {**row, "m_cmdFlags":{256:256,2097408:1048832}[row["m_cmdFlags"]],
                       "m_abil":{**row["m_abil"],"m_abilLink":pairs[link]}, "m_vector":None}
                reconstructed.append(new)
                index.append([i,tick,kind])
                counts[link] += 1
        previous,offset=tick,offset+length
    check(offset==len(raw) and counts=={548:126,549:107,550:55,552:33} and len(skipped)==1,
          "Different source coverage")
    current=target_protocol()
    wire=(candidate/"game-inputs.private.bin").read_bytes()
    idx=(candidate/"ordinals.private.json").read_bytes()
    check(json.dumps(index,separators=(",",":")).encode()==idx and encode_game_events(reconstructed,current)==wire and
          [{k:v for k,v in r.items() if k!="_bits"} for r in current.decode_replay_game_events(wire)]==reconstructed,
          "Target coordinates, flags, sequence or frame changed")
    prior=baseline.read_bytes()
    baseline_set={r[0] for r in json.loads(prior)}
    check(sha256(prior).hexdigest()=="fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb" and
          len(baseline_set)==21338 and not baseline_set&{i for i,_,_ in index}, "Wrong baseline or overlap")
    return dict(included=len(index), source_counts=dict(sorted(counts.items())),excluded=skipped,baseline_rows=21338,
                overlapping_ordinals=0,game_bytes=len(wire),game_sha256=sha256(wire).hexdigest(),
                ledger_sha256=sha256(idx).hexdigest())


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for param in ("source","candidate","baseline"):
        cli.add_argument(param,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_text(json.dumps(audit(**args),indent=2)+"\n",encoding="utf-8")
