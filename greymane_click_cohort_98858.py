"""Screen the 24 existing 98858 captures for exact click subjects and Greymane heroic command modes."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from literal_inputs_98785 import check
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol

TYPES={"HeroNova","TownCannonTowerL2Standalone","TownWallRadial4L2","TownWallRadial18L3",
       "TownGateL3BRULTRVisionBlocked","TownGateL3VerticalRightVisionBlocked"}
PIN="013b445822fafd3d946469e2d6cfef9bad0d72e375a48cc0d15aaf692632eab0"


def scan(path):
    p=target_protocol();key=sha256(path.read_bytes()).hexdigest()
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]]==[98858]*3 and
              h["m_ngdpRootKey"]["m_data"].hex()=="38e51a5494abb1b49d61d36343cf9ec3","wrong native header")
        raw=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    states=timeline(tr);setup={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    caster={s["m_userId"]:setup[s["m_userId"]] for s in slots if s.get("m_hero")==b"Greymane" and s["m_control"]==2 and not s["m_observe"]}
    picks={}
    for u,v in caster.items():
        picks[u]=[(r["_gameloop"],next(a["m_value"] for a in r["m_stringData"] if a["m_key"]==b"PurchaseName")) for r in tr
                  if r.get("m_eventName")==b"TalentChosen" and any(a["m_key"]==b"PlayerID" and a["m_value"]==v for a in r["m_intData"])][3]
    clicks=Counter();orders=Counter()
    for r in p.decode_replay_game_events(raw):
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if k==39:
            s=at(states.get(divmod(r["m_unitTag"],1<<22),()),t)
            if s and s[0]<t and s[3] and s[1] in TYPES:clicks[s[1]]+=1
        if k!=27 or not r.get("m_abil") or r["m_abil"]["m_abilLink"] not in (356,357) or u not in caster:continue
        link=r["m_abil"]["m_abilLink"];form,=r["m_data"];pick_tick,name=picks[u]
        check(t>pick_tick and (link,form,name) in [(357,"TargetUnit",b"GreymaneHeroicAbilityGoForTheThroat"),
              (356,"TargetPoint",b"GreymaneHeroicAbilityCursedBullet")],"native heroic association differs")
        orders[f"{link}/{form}/{r['m_cmdFlags']}"]+=1
    return key,dict(clicks=dict(clicks),heroics=dict(orders),greymane_players=len(caster))


def screen(controls):
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases=dict(sorted(pool.map(scan,controls)))
    check(len(cases)==len(controls)==24 and sha256(" ".join(cases).encode()).hexdigest()==PIN,"wrong sample")
    total=Counter();orders=Counter()
    for r in cases.values():total.update(r["clicks"]);orders.update(r["heroics"])
    return dict(build=98858,recordings=len(cases),cohort_sha256=PIN,all_prior_live_clicks={n:total[n] for n in sorted(TYPES)},
                greymane_players=sum(r["greymane_players"] for r in cases.values()),all_heroic_modes=dict(orders),controls=cases)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("report",type=Path);cli.add_argument("controls",nargs="+",type=Path)
    a=cli.parse_args();a.report.write_bytes((json.dumps(screen(a.controls),indent=2)+"\n").encode())
