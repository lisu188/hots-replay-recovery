"""Audit the ordinary W and E issues against TEN and a direct ordinary-mode control."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import Choice, GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol

REF = "9d03b55bd84716edaf1238230fa9fc55c09ab22ae25e3dc31c3901d1ff35d754"


def read(path,control):
    p = target_protocol() if control else load_protocol(41810)
    pinned(path,864863 if control else 635140,REF if control else SOURCE)
    with closing(MPQArchive(path)) as arc:
        data = read_member(arc,"replay.game.events")
        states = timeline(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    user,owner = next((s["m_userId"],j) for j,s in enumerate(lobby,1) if s["m_hero"]==b"Tyrande" and s["m_control"]==2)
    check(user==(3 if control else 7),"Unexpected hero user")
    selected = set()
    rows,misses = [],Counter()
    early,actors = Counter(),{}
    offset = previous = 0
    links = {672:672,675:675} if control else {242:672,352:675}
    for i,r in enumerate(p.decode_replay_game_events(data)):
        size,tail = divmod(r["_bits"],8)
        check(size and not tail,"Corrupt frame boundary")
        uid,t,k = r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if k==27 and r["m_abil"] and "TargetPoint" in r["m_data"]:
            ability = r["m_abil"]["m_abilLink"]
            actors.setdefault(ability,set()).add(uid)
            if uid==user and t<=2000:
                early[ability]+=1
        if uid==user and k in (28,29):
            check(k==28 and r["m_controlGroupId"]==10,"Changed group")
            d = r["m_delta"]
            selected = set(remove_items(sorted(selected),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k==27 and r["m_abil"] and r["m_abil"]["m_abilLink"] in links:
            key = divmod(next(iter(selected),0),1<<(22 if control else 18))
            state = at(states.get(key,()),t)
            check(uid==user and len(selected)==1 and state and state[0]<t and state[1:]==("HeroTyrande",owner,True),
                  "Missing living caster")
            link = r["m_abil"]["m_abilLink"]
            check(r["m_abil"]==dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None)
                  and all(r.get(field) is None for field in ("m_unitGroup","m_vector","m_otherUnit"))
                  and set(r["m_data"])=={"TargetPoint"} and r["m_sequence"] is not None,
                  "Nonstandard order")
            check(encode_game_events([dict(r,_gameloop=t-previous)],p)==data[offset:offset+size],
                  "Original command bytes differ")
            if r["m_cmdFlags"]!=256:
                misses[link,r["m_cmdFlags"]]+=1
            else:
                xyz = tuple(r["m_data"]["TargetPoint"][axis] for axis in "xyz")
                body = (256,(links[link],0,None),Choice(1,xyz),None,r["m_sequence"],None,None)
                if control:
                    check(native_encode([GameEvent(t-previous,uid,27,body)])==data[offset:offset+size],
                          "Direct control signature differs")
                rows.append((i,t,uid,body))
        previous,offset = t,offset+size
    check(offset==len(data) and misses==({} if control else {(242,65792):3}),"Unaccounted command mode")
    own = {k:n for k,n in early.items() if actors[k]=={user}}
    check(own=={k:4 for k in links},"Early caster-specific point links differ")
    return rows,own


def compare(wire,ledger,events,index):
    check(ledger==json.dumps(index,separators=(",",":")).encode(),"Unexpected source ledger")
    check(wire==native_encode(events) and [r.event for r in iter_game_events(wire)]==events,"Different target frame")


def audit(a):
    from dataclasses import replace
    source,early = read(a.source,False)
    reference,early_ref = read(a.reference,True)
    counts = lambda table: Counter(body[1][0] for _,_,_,body in table)
    check(counts(source)=={672:39,675:41} and counts(reference)=={672:23,675:46},"Coverage mismatch")
    occupied = {i for i,t,k in json.loads(pinned(a.parent/"ordinals.private.json",392563,
                "798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b"))}
    check(len(occupied)==23790 and not any(i in occupied for i,*_ in source),"Order overlap")
    expected = []
    index = []
    prev = 0
    for i,t,uid,body in source:
        expected.append(GameEvent(t-prev,uid,27,body))
        index.append([i,t,27])
        prev = t
    wire = (a.branch/"game-inputs.private.bin").read_bytes()
    ledger = (a.branch/"ordinals.private.json").read_bytes()
    compare(wire,ledger,expected,index)
    mutations = []
    for field in ("ability","flags","sequence","x","y","z","issuer","loop","ordinal"):
        altered = expected.copy()
        ids = deepcopy(index)
        ev = altered[0]
        body = list(ev.payload)
        if field=="ability":
            body[1] = (675 if body[1][0]==672 else 672,0,None)
        elif field=="flags":
            body[0] = 1048832
        elif field=="sequence":
            body[4]+=1
        elif field in ("x","y","z"):
            xyz = list(body[2].value)
            xyz["xyz".index(field)] ^= 1
            body[2] = Choice(1,tuple(xyz))
        elif field=="issuer":
            ev = replace(ev,user_id=ev.user_id-1)
        elif field=="loop":
            ev = replace(ev,delta=ev.delta+1)
        else:
            ids[0][0]+=1
        altered[0] = replace(ev,payload=tuple(body))
        changed = native_encode(altered)
        try:
            compare(changed,json.dumps(ids,separators=(",",":")).encode(),expected,index)
        except ValueError:
            mutations.append(field)
        else:
            raise AssertionError("Mutation accepted: "+field)
    return dict(orders=len(source),source_links={242:counts(source)[672],352:counts(source)[675]},
                control_links=counts(reference),early_unique_issuer_points=early,
                early_unique_control_points=early_ref,
                withheld=3,wire_sha256=digest(wire),index_sha256=digest(ledger),rejected=mutations,
                sync_added=0,execution_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","reference","parent","branch"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    a = cli.parse_args()
    result = audit(a)
    report = (json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    with a.report.open("xb") as f:
        f.write(report)
    print(report.decode())
