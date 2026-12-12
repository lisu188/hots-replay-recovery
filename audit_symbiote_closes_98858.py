"""Reconstruct the physical TEN Cancel closures independently from the projected issuer ledger."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from first_sync_game import game
from literal_inputs_98785 import SOURCE,check,digest,pinned
from native_game_events import GameEvent,encode_game_events,iter_game_events
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import iter_frames,encode_physical


def audit(source, baseline, branch, output):
    old,raw = game(source,SOURCE,41810)
    p = target_protocol()
    before = pinned(baseline/"game-inputs.private.bin",223569,"755ca8fbb59fe8477a74ccc688e227bb5a4f7739fe78f0d85cbfc55b4249c24b")
    index = json.loads(pinned(baseline/"ordinals.private.json",379079,
                              "6584282cb4d7e598d597360e5ee6001ea605b5a3fa66ae49aba9d8447117b233"))
    parent = {i:r for (i,t,k),r in zip(index,p.decode_replay_game_events(before),strict=True)}
    issuers = {i:r for i,r in parent.items() if r["_eventid"]==27 and r["m_abil"] and r["m_abil"]["m_abilLink"]==188}
    check(len(issuers)==49,"Wrong verified cancel set")
    key_counts = Counter()
    user, = {r["_userid"]["m_userId"] for r in issuers.values()}
    prev = None
    ids,rows,keys = [],[],[]
    last = 0
    withheld = Counter()
    for i,(r,prior,frame) in enumerate(iter_frames(old,raw)):
        if r["_userid"]["m_userId"]!=user or r["_eventid"] not in (25,27,28,29,101,102,103,104,105):
            continue
        if r["_eventid"]==27:
            key_counts[r["m_sequence"]]+=1
        if i in issuers:
            check(r["_eventid"]==27 and r["m_abil"]["m_abilLink"]==165
                  and r["m_sequence"]==issuers[i]["m_sequence"] and r["_gameloop"]==issuers[i]["_gameloop"]
                  and encode_physical(old,r,prior)==frame,"Different original Cancel")
        if prev in issuers:
            issuer = issuers[prev]
            tick = r["_gameloop"]
            if r["_eventid"]!=103:
                withheld["not_manager"]+=1
            elif tick==issuer["_gameloop"]:
                withheld["simultaneous"]+=1
            else:
                check(i not in parent and r["m_state"]==0 and r["m_sequence"] is None
                      and tick-issuer["_gameloop"] in (1,2) and encode_physical(old,r,prior)==frame,"Unexpected TEN close")
                key = issuer["m_sequence"]
                rows.append(GameEvent(tick-last,user,103,(0,key)))
                keys.append(key)
                last=tick
                ids.append([i,tick,103])
        prev=i
    wire = (branch/"game-inputs.private.bin").read_bytes()
    ledger = (branch/"ordinals.private.json").read_bytes()
    check(len(ids)==41 and len(ids)+withheld.total()==len(issuers) and all(key_counts[k]==1 for k in keys),
          "Unexpected closure coverage")
    check(encode_game_events(rows)==wire and [f.event for f in iter_game_events(wire)]==rows
          and json.dumps(ids,separators=(",",":")).encode()==ledger,"Wrong native close data")
    negatives = 0
    for j,row in enumerate(rows):
        bad = rows.copy()
        bad[j] = GameEvent(row.delta,user,103,(0,keys[j-1]))
        check(encode_game_events(bad)!=wire,"Another valid key passed")
        negatives += 1
    result=dict(source=SOURCE,issuers=len(issuers),new_managers=len(ids),withheld=withheld,
                wire_sha256=digest(wire),index_sha256=digest(ledger),rejected_key_substitutions=negatives)
    with output.open("xb") as f:
        f.write((json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","baseline","branch","output"):
        cli.add_argument(key,type=Path)
    audit(**vars(cli.parse_args()))
