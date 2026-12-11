"""Check original lobby and tracker fields for a resolved Brightwing skin identifier."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol


CASES = {
    "e8f167cbb163f178c3f01c0eaf6eba393d9f010c2eec533e3ca82c35e7f4c824": (635140,"Random"),
    "036e05a19255d42930ee561b3bfd07234d8d6e15fb87dd893798ff64d252acce": (725485,"BrightwingRed"),
}
WORDS = ("skin","model","monarch","monkey")


def inspect(path):
    key = sha256(path.read_bytes()).hexdigest()
    size, skin = CASES[key]
    pinned(path,size,key)
    p = load_protocol(41810)
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]] == [41810]*3,"wrong header")
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]
        details = p.decode_replay_details(read_member(arc,"replay.details"))
        raw = read_member(arc,"replay.attributes.events")
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game_types = Counter(r["_event"].split(".")[-1] for r in p.decode_replay_game_events(read_member(arc,"replay.game.events")))
    scope,slot = next((i,s) for i,s in enumerate(lobby["m_lobbyState"]["m_slots"],1) if s.get("m_hero") == b"FaerieDragon")
    user = slot["m_userId"]
    player, = [e["m_playerId"] for e in tr if e["_eventid"] == 9 and e["m_userId"] == user]
    check(slot["m_skin"].decode() == skin and not lobby["m_userInitialData"][user]["m_skin"],"wrong selected skin")
    check(not any("skin" in k.lower() for row in details["m_playerList"] for k in row),"unexpected skin details field")
    attrs = {str(ident):value[::-1].decode().strip("\0") for ns,ident,s,value in iter_unpack("<IIB4s",raw[9:])
             if s == scope and ns == 999 and ident in (4002,4003,4004)}
    birth, = [r for r in tr if r["_eventid"] == 1 and r["m_controlPlayerId"] == player and
              r["m_unitTypeName"] == b"HeroFaerieDragon"]
    unit_fields = sorted(k for k in birth if k.startswith("m_"))
    tag = birth["m_unitTagIndex"],birth["m_unitTagRecycle"]
    models = sorted({r["m_unitTypeName"].decode() for r in tr if r.get("m_unitTypeName") and
                     (r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")) == tag})
    counts = Counter(r["m_eventName"].decode() for r in tr if r.get("m_eventName"))
    statkeys = sorted({x["m_key"].decode() for r in tr if r.get("m_eventName") for x in r.get("m_stringData") or []})
    # Inspect stat key names, public catalog identifiers only, and the upgrade/score classes.
    # Account strings and chat contents are neither copied nor written.
    tags = {s.decode() for r in tr for s in [r.get("m_upgradeTypeName"),r.get("m_unitTypeName")] if s}
    tags.update(x["m_value"].decode() for r in tr if r.get("m_eventName") for x in r.get("m_stringData") or []
                if x["m_key"] in (b"Hero",b"PurchaseName"))
    scores = [x["m_name"].decode() for r in tr for x in r.get("m_instanceList",[])]
    candidates = sorted(n for n in set(scores)|set(statkeys)|set(counts)|set(game_types)|tags|set(unit_fields)
                        if any(w in n.lower() for w in WORDS))
    return dict(build=41810,source_sha256=key,slot_skin=skin,initial_skin="",attributes=attrs,
                hero_birth_fields=unit_fields,hero_generation_types=models,tracker_events=len(tr),
                game_events=sum(game_types.values()),game_event_classes=len(game_types),score_columns=len(scores),
                tracker_stat_string_keys=statkeys,upgrade_events=sum("m_upgradeTypeName" in r for r in tr),
                model_or_skin_tokens=candidates)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("explicit_skin_control",type=Path)
    cli.add_argument("report",type=Path)
    args = cli.parse_args()
    cases = [inspect(args.original),inspect(args.explicit_skin_control)]
    check({x["source_sha256"] for x in cases} == set(CASES) and cases[0]["slot_skin"] == "Random" and
          all(x["hero_generation_types"] == ["HeroFaerieDragon"] for x in cases),"wrong historical pair")
    args.report.write_bytes((json.dumps(cases,indent=2)+"\n").encode())
