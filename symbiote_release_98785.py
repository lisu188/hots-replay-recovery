"""Rebuild TEN's recorded Cancel Symbiote inputs from ownership, lifetime and physical command witnesses."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

CASES={"9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1":971815,
       "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294}
MAP="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
STOCK="757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea"
ABILITY="AbathurAssumingDirectControlCancel"
UNIT="AbathurSymbiote"
BUTTON="AbathurSymbioteCancel"
SET=ABILITY+"Set"
SEARCH="SymbioteCancelSearch"
REMOVE="SymbioteRemoveHostBehavior"
HOST="AbathurSymbioteHostBehavior"


def catalog(historical,current,package):
    history=json.loads(pinned(historical,417280,HISTORICAL))
    hero,=[h for h in history if h["id"]=="Abathur"]
    old,=[a for a in hero["abilities"][UNIT] if a["id"]==ABILITY]
    check((old["name"],old["shortcut"],old["cooldown"])==("Cancel Symbiote","R",1.5),"Historical action differs")
    root=ET.fromstring(pinned(current,309244,STOCK))
    ability=root.find(f"CAbilEffectInstant[@id='{ABILITY}']")
    card=root.find(f"CUnit[@id='{UNIT}']")
    entries={r.get("value") for r in root.findall(f"CEffectSet[@id='{SET}']/EffectArray")}
    area=root.find(f"CEffectEnumArea[@id='{SEARCH}']/AreaArray[@Effect='{REMOVE}']")
    check(ability.find("Effect").get("value")==SET and ability.find("ParentAbil").get("value")==UNIT and
          ability.find("CmdButtonArray[@index='Execute']").get("DefaultButtonFace")==BUTTON and
          ability.find("Cost/Cooldown").get("TimeUse")=="1.5" and
          card.find(f"AbilArray[@Link='{ABILITY}']") is not None and
          any(n.get("AbilCmd")==ABILITY+",Execute" and n.get("Face")==BUTTON for n in card.iter()) and
          entries=={SEARCH,"NeuralParasiteRemoveTargetControl","UltimateEvolutionRemoveControlBehavior"} and
          area.find("Radius").get("value")=="10" and
          root.find(f"CEffectRemoveBehavior[@id='{REMOVE}']/BehaviorLink").get("value")==HOST and
          root.find(f"CEffectSet[@id='SymbioteFinalSet']/EffectArray[@value='{REMOVE}']") is not None,
          "Current direct-control ability, cancel path or alternate finalizer differs")
    ids={ABILITY,UNIT,BUTTON,SET,SEARCH,REMOVE,HOST,"SymbioteFinalSet",*entries}
    pinned(package,2226033,MAP)
    with closing(MPQArchive(package)) as arc:
        for name in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                check(not any(r.get("id") in ids for r in ET.fromstring(read_member(arc,name))),"Map overrides examined route")
        script=read_member(arc,"MapScript.galaxy").decode("utf-8-sig")
        check(not any(s in script for s in (ABILITY,SEARCH,REMOVE)),"Map script names the examined route")
    return dict(historical_id=old["id"],historical_name=old["name"],historical_unit=UNIT,
                stock_ability=ABILITY,stock_target="instant",stock_effect_set=SET,stock_search=SEARCH,stock_removal=REMOVE,
                stock_alternate_finalizer="SymbioteFinalSet",stock_catalog_sha256=STOCK,map_sha256=MAP)


@dataclass(frozen=True)
class Life:
    key:tuple
    born:int
    died:int
    killer_reported:bool


def ending(lives,tick):
    active=[l for l in lives if l.born<tick<l.died]
    return active[0] if len(active)==1 and active[0].died==tick+1 and not active[0].killer_reported else None


def simple(r):
    ability=r["m_abil"]
    return (ability is not None and r["m_data"]=={"None":None} and ability["m_abilCmdIndex"]==0 and
            ability["m_abilCmdData"] is None and r["m_otherUnit"] is None and r["m_unitGroup"] is None and
            r.get("m_vector") is None and r["m_sequence"] is not None)


def tracker_state(p,raw,lobby):
    rows=list(p.decode_replay_tracker_events(raw))
    actors=[r for r in rows if r["_eventid"]==1 and r["_gameloop"]<=82 and r["m_unitTypeName"]==b"HeroAbathur"]
    actor,=actors
    owner=actor["m_controlPlayerId"]
    player,=[r for r in rows if r["_eventid"]==9 and r["m_playerId"]==owner]
    user=player["m_userId"];slot=lobby[player["m_slotId"]]
    check(slot["m_control"]==2 and slot["m_observe"]==0 and slot["m_userId"]==user and slot["m_hero"]==b"Abathur",
          "Ambiguous Abathur owner")
    live={};finished=set();lives=[];offset=previous=0
    for r in rows:
        n,rem=divmod(r["_bits"],8)
        check(n>0 and not rem,"Invalid tracker boundary")
        key=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        tick=r["_gameloop"];k=r["_eventid"]
        birth=k in (1,6) and r["m_controlPlayerId"]==owner and r["m_unitTypeName"]==UNIT.encode()
        death=k==2 and key in live
        if birth or death:
            check(encode_tracker_events([dict(r,_gameloop=tick-previous)],p)==raw[offset:offset+n],"Physical birth or death frame differs")
        if birth:
            check(k==1 and key not in live and key not in finished and r["m_upkeepPlayerId"]==owner,"Ambiguous owner or birth")
            live[key]=tick
        elif death:
            victim=live.pop(key)
            killer=any(r.get(s) is not None for s in ("m_killerPlayerId","m_killerUnitTagIndex","m_killerUnitTagRecycle"))
            check(victim<tick,"Zero-length Symbiote generation")
            lives.append(Life(key,victim,tick,killer))
            finished.add(key)
        elif (key in live or key in finished) and k in (1,2,3,4,6,12):
            raise ValueError("Repeated generation or owner, type or revive transition")
        offset+=n;previous=tick
    check(offset==len(raw) and not live,"Incomplete Symbiote lifecycle")
    return user,owner,lives


def scan(path,fingerprint,size,build):
    pinned(path,size,fingerprint)
    p=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=h["m_version"]
        check((version["m_build"],version["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Build or root differs")
        slots=p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        user,owner,lives=tracker_state(p,arc.read_file("replay.tracker.events"),slots)
        raw=arc.read_file("replay.game.events")
    by_loop=defaultdict(list);other_users=Counter();instant=[];offset=previous=0
    for ordinal,r in enumerate(p.decode_replay_game_events(raw)):
        n,rem=divmod(r["_bits"],8)
        check(n>0 and not rem and offset+n<=len(raw),"Bad game frame")
        tick=r["_gameloop"];uid=r["_userid"]["m_userId"]
        if r["_eventid"] in (27,104,105):
            if uid!=user:other_users[tick]+=1
            else:
                by_loop[tick].append((ordinal,r["_eventid"],next(iter(r["m_data"])) if r["_eventid"]==27 else "update"))
                if r["_eventid"]==27 and r["m_abil"] is not None and "None" in r["m_data"]:
                    check(encode_game_events([dict(r,_gameloop=tick-previous)],p)==raw[offset:offset+n],"Observed command bytes differ")
                    if build==CURRENT:
                        check(native_encode([native_row(r,previous,p)])==raw[offset:offset+n],"Native physical issue differs")
                    instant.append((ordinal,{k:v for k,v in r.items() if k!="_bits"}))
        offset+=n;previous=tick
    check(offset==len(raw),"Incomplete game stream")
    by_sig=defaultdict(list);clean=Counter()
    for i,r in instant:
        sig=r["m_abil"]["m_abilLink"],r["m_cmdFlags"]
        if not simple(r): continue
        t=r["_gameloop"];life=ending(lives,t)
        other=[(event,shape) for index,event,shape in by_loop[t] if index!=i]
        by_sig[sig].append((i,r,life,other,other_users[t]))
        if life and not other:clean[sig]+=1
    return dict(sha256=fingerprint,user=user,player=owner,complete_owned_lifetimes=len(lives)),by_sig,clean,lives


def evidence(base,bucket,anchors,lives,sig):
    rows=bucket[sig];ends=Counter(l.died for l in lives);refs=set()
    counts=Counter();adj=Counter();competitors=Counter()
    for _,r,live,other,other_user in rows:
        tick=r["_gameloop"]
        for dt in (-1,0,1,2):adj[dt]+=int(ends[tick+dt]>0)
        if live:
            check(live.key not in refs,"Repeated command for a single ending generation")
            refs.add(live.key)
            counts["own_command_or_update_on_same_loop"]+=int(bool(other))
            counts["other_player_command_or_update_on_same_loop"]+=int(bool(other_user))
            competitors.update(f"{e}/{kind}" for e,kind in other)
        else:
            counts["without_a_live_generation_before_next_loop"]+=int(not any(l.born<tick<l.died for l in lives))
    alternatives={f"{a}/{b}":{"clean_matches":n,"total_simple_issues":len(bucket[a,b])} for (a,b),n in anchors.items() if (a,b)!=sig}
    return dict(**base,link=sig[0],flags=sig[1],simple_issues=len(rows),different_matching_generations=len(refs),
                uncontested=anchors[sig],other_instant_signatures_with_clean_ends=alternatives,
                death_lag_counts={str(k):v for k,v in sorted(adj.items())},matched_loop_competing_shapes=dict(competitors),
                other_observations=dict(counts),owned_deaths_without_matching_cancel=len(lives)-len(refs))


def generate(source,historical,catalog_path,package,replays,output):
    check(not output.exists(),"Choose a fresh output directory")
    route=catalog(historical,catalog_path,package)
    old,words,anchors,lives=scan(source,SOURCE,635140,41810)
    old_sig,=anchors
    cases={}
    for path in replays:
        h=digest(path.read_bytes())
        check(h in CASES and h not in cases,"Unexpected or repeated native control")
        cases[h]=scan(path,h,CASES[h],CURRENT)
    check(cases.keys()==CASES.keys(),"Supply both native controls")
    new_sig,=set.intersection(*(set(data[2]) for data in cases.values()))
    check(anchors[old_sig]>=2 and all(r[2][new_sig]>=2 for r in cases.values()),"Insufficient repeated owner-lifetime witnesses")
    source_info=evidence(old,words,anchors,lives,old_sig)
    controls=[evidence(*v,new_sig) for _,v in sorted(cases.items())]
    target=target_protocol();rows=[];ledger=[];wires=[]
    for i,r,life,other,_ in words[old_sig]:
        if life is None:continue
        check(all((event,shape)==(27,"TargetPoint") for event,shape in other),"Competing instant or unit-target command")
        value=dict(r,m_cmdFlags=new_sig[1],m_abil={**r["m_abil"],"m_abilLink":new_sig[0]},m_vector=None)
        wires.append(native_row(value,rows[-1]["_gameloop"] if rows else 0,target))
        rows.append(value);ledger.append([i,r["_gameloop"],27])
    data=encode_game_events(rows,target)
    expected=[{k:v for k,v in r.items() if k!="_bits"} for r in target.decode_replay_game_events(data)]
    check(len(rows)==49 and sorted(set(z[0] for z in ledger))==[z[0] for z in ledger] and expected==rows and
          native_encode(wires)==data and [x.event for x in iter_game_events(data)]==wires,"Independent target stream differs")
    index=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"sparse";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(index)
        stage.rename(output)
    return dict(target_build=CURRENT,root_key=ROOT_KEY,route=route,source=source_info,controls=controls,sparse_rows=len(rows),
                game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(index),ledger_sha256=digest(index),
                verified_target_sync_records=0,live_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","historical","catalog_path","package","output"):cli.add_argument(n,type=Path)
    cli.add_argument("--replays",nargs=2,type=Path,required=True)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
