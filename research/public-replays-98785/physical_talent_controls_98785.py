"""Pair each human player's observed first talent selection and award in pinned 98785 replays."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from initial_talent_tracker import compare, history, stat
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from verify_public_replays_98785 import CASES, ROOT_KEY, check


def verify(path):
    fingerprint=sha256(path.read_bytes()).hexdigest()
    size,_=CASES[fingerprint]
    check(size==path.stat().st_size,"Unexpected archive length")
    p=load_protocol(96477)
    with closing(MPQArchive(path)) as arc:
        hdr=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check((hdr["m_version"]["m_build"],hdr["m_version"]["m_baseBuild"],hdr["m_dataBuildNum"])==(98785,)*3 and
              hdr["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected target identity")
        lobby=p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        game=arc.read_file("replay.game.events")
        raw=arc.read_file("replay.tracker.events")
    tracker=list(p.decode_replay_tracker_events(raw))
    setup,heroes,levels=history(tracker)
    humans={s["m_userId"]:i for i,s in enumerate(lobby["m_slots"],1)
            if s.get("m_userId") is not None and not s["m_observe"] and s["m_control"]==2 and s.get("m_hero")}
    check(all(setup[uid][1]==player and player in heroes for uid,player in humans.items()),
          "Lobby slot and tracker identity differ")
    wanted=len(humans)
    picks=[]
    offset=prior=0
    for i,r in enumerate(p.decode_replay_game_events(game)):
        size,tail=divmod(r["_bits"],8)
        check(size>0 and not tail,"Unexpected unaligned input")
        uid,tick=r["_userid"]["m_userId"],r["_gameloop"]
        if r["_eventid"]==110 and uid in humans:
            player=humans.pop(uid)
            born,hero=heroes[player]
            check(born<tick and any(t<tick and lv==1 for t,lv in levels[player]),"First purchase before starting level")
            check(encode_game_events([{**r,"_gameloop":tick-prior}],p)==game[offset:offset+size],
                  "Selection is not the physical input")
            picks.append(dict(hero=hero,player=player,user=uid,selector=r["m_index"],selection_loop=tick,input_ordinal=i))
        if not humans:break
        prior=tick
        offset+=size
    native={}
    for r in tracker:
        if r.get("m_eventName")==b"TalentChosen":
            player_field,=r["m_intData"]
            award_field,=r["m_stringData"]
            check(player_field["m_key"]==b"PlayerID" and award_field["m_key"]==b"PurchaseName","Unexpected award shape")
            player,award=player_field["m_value"],award_field["m_value"]
            native.setdefault(player,(r["_gameloop"],award.decode("ascii")))
    expected=[]
    for item in picks:
        player=item["player"]
        tick,award=native[player]
        check(tick==item["selection_loop"]+1,"First purchase timing differs")
        item.update(award_loop=tick,award=award)
        expected.append(stat(tick,player,award))
    ordinals=compare(expected,tracker,raw,p)
    for item,idx in zip(picks,ordinals,strict=True):item["tracker_ordinal"]=idx
    return dict(sha256=fingerprint,human_players=wanted,missing_first_inputs=len(humans),purchases=picks)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("replays",nargs="+",type=Path)
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    rows=sorted((verify(f) for f in args.replays),key=lambda r:r["sha256"])
    check(len({r["sha256"] for r in rows})==len(rows),"Duplicate fixture")
    data=json.dumps(dict(fixtures=rows),indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:f.write(data+"\n")
    else:
        print(data)
