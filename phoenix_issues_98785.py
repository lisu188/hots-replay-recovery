"""Rebuild TEN's Phoenix point issues from the heroic award, owned unit generation and recorded end cell."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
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

CONTROL="1cd9a1f8fc4d0186d7a82329c55e7d45670868fde78c01d6ea6b4b399f47693c"
STOCK="39cf6954288e32edd73dfed13f82e45ab5f944a54f9f3fa9adaf2aacc7ffc13b"
MAP="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
PHOENIX="KaelthasPhoenix"
AWARD=b"KaelthasHeroicAbilityPhoenix"
NEW_BUILD=98858
TARGETS={
    CURRENT:(ROOT_KEY, CONTROL, 934020, MAP, 2226033),
    NEW_BUILD:("38e51a5494abb1b49d61d36343cf9ec3",
               "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892",1246978,
               "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e",2240899),
}


def catalogs(historical,stock,package,target_build=CURRENT):
    roster=json.loads(pinned(historical,417280,HISTORICAL))
    hero,=[h for h in roster if h["id"]=="Kaelthas"]
    a,=[e for e in hero["abilities"]["Kaelthas"] if e["id"]==PHOENIX]
    check((a["name"],a["heroic"],a["cooldown"],a["manaCost"])==("Phoenix",True,60,80),"Different historical heroic")
    root=ET.fromstring(pinned(stock,276044,STOCK))
    initial=PHOENIX+"InitialSet";creation=PHOENIX+"CreateUnit";launch=PHOENIX+"InitialLaunchMissileSet"
    r=root.find(f"CAbilEffectTarget[@id='{PHOENIX}']")
    make=root.find(f"CEffectCreateUnit[@id='{creation}']")
    retarget=PHOENIX+"RetargetPhoenixCastSet"
    check(r.find("Effect").get("value")==initial and r.find("ProducedUnitArray").get("value")==PHOENIX and
          r.find("Cost/Cooldown").get("TimeUse")=="60" and r.find("CastIntroTime").get("value")=="0.1" and
          r.find("Range").get("value")=="10" and r.find("Cost/Vital[@index='Energy']").get("value")=="80" and
          root.find(f"CEffectSet[@id='{initial}']/EffectArray[@value='{creation}']") is not None and
          make.find("WhichLocation").get("Value")=="CasterPoint" and make.find("SpawnUnit").get("value")==PHOENIX and
          make.find("SpawnEffect").get("value")==launch and
          root.find(f"CEffectSet[@id='{launch}']/EffectArray[@value='KaelthasPhoenixInitialLaunchMissile']") is not None and
          root.find("CBehaviorBuff[@id='KaelthasPhoenixTimedLife']/Duration").get("value")=="7" and
          root.find("CAbilEffectTarget[@id='KaelthasPhoenixRetargetPhoenixAbility']/Effect").get("value")==retarget and
          root.find(f"CEffectSet[@id='{retarget}']/EffectArray[@value='KaelthasPhoenixIssueRetargetOrder']") is not None,
          "Current point ability, caster launch, timed life or retarget route differs")
    map_hash, map_size = TARGETS[target_build][-2:]
    pinned(package,map_size,map_hash)
    examined={PHOENIX,initial,creation,launch,retarget,AWARD.decode(),"KaelthasPhoenixInitialLaunchMissile",
              "KaelthasPhoenixRetargetPhoenixAbility","KaelthasPhoenixTimedLife"}
    with closing(MPQArchive(package)) as arc:
        geom={"MapInfo":"ce391782dbafe292da064b6c33963f43e99d479551d14a67bf1a4ade12953d1b",
              "t3SyncHeightMap":"1e40648f6489f131dfac23717ae530fa32ca6858975e401c9f480df28b166c5f"}
        check(all(digest(read_member(arc,n))==value for n,value in geom.items()),"Historical map bounds or height grid differ")
        for name in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                check(not any(n.get("id") in examined for n in ET.fromstring(read_member(arc,name))),"Map overrides examined Phoenix records")
        script=read_member(arc,"MapScript.galaxy").decode("utf-8-sig")
        check(PHOENIX not in script,"Custom map script names Phoenix")
    return dict(ability=PHOENIX,award=AWARD.decode(),spawn_location="CasterPoint",cooldown_seconds=60,
                timed_life_seconds=7,cast_intro_seconds=0.1,current_catalog_sha256=STOCK,map_sha256=map_hash)


def unit_ledger(protocol,raw,slots):
    tr=list(protocol.decode_replay_tracker_events(raw))
    players={r["m_playerId"]:r for r in tr if r["_eventid"]==9 and r["m_userId"] is not None}
    hero={r["m_controlPlayerId"]:r["m_unitTypeName"].decode() for r in tr if r["_eventid"]==1 and
          r["_gameloop"]<=82 and r["m_unitTypeName"].startswith(b"Hero")}
    owners={p for p,name in hero.items() if name=="HeroKaelthas"}
    for own in owners:
        s=slots[players[own]["m_slotId"]]
        check((s["m_hero"],s["m_userId"],s["m_control"],s["m_observe"])==(b"Kaelthas",players[own]["m_userId"],2,0),
              "Kael'thas setup differs")
    awarded={};unit={};finished=set();lives=[];offset=previous=0
    gray_tags=set();gray_changes=0;swarm=0
    for r in tr:
        n,rem=divmod(r["_bits"],8)
        check(n>0 and not rem,"Invalid tracker boundary")
        k=r["_eventid"];tick=r["_gameloop"];key=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        born=k==1 and r["m_unitTypeName"]==PHOENIX.encode()
        death=k==2 and key in unit
        if k==1 and r["m_unitTypeName"]==b"HeroGreymane" and tick<=82:gray_tags.add(key)
        if k==4 and key in gray_tags:gray_changes+=1
        if k==1 and b"AnubarakCarrionSwarm" in r["m_unitTypeName"]:swarm+=1
        acquisition=False
        if r.get("m_eventName")==b"TalentChosen":
            vals={v["m_key"]:v["m_value"] for name in ("m_stringData","m_intData") for v in r[name] or []}
            if vals[b"PurchaseName"]==AWARD:
                own=vals[b"PlayerID"];check(own in owners and own not in awarded,"Unexpected heroic recipient")
                awarded[own]=tick;acquisition=True
        if born or death or acquisition:
            check(encode_tracker_events([dict(r,_gameloop=tick-previous)],protocol)==raw[offset:offset+n],"Physical witness differs")
        if born:
            own=r["m_controlPlayerId"]
            check(own in awarded and awarded[own]<tick and r["m_upkeepPlayerId"]==own and key not in unit and key not in finished,
                  "Birth before award, repeated generation or unexpected owner")
            unit[key]=(own,tick,(r["m_x"],r["m_y"]))
        elif death:
            own,birth,start=unit.pop(key)
            check(r["m_killerPlayerId"]==own and tick>=birth+7*16,"Different Phoenix termination")
            lives.append((own,key,birth,start,tick,(r["m_x"],r["m_y"])))
            finished.add(key)
        elif (key in unit or key in finished) and k in (1,2,3,4,6,12):raise ValueError("Unexpected Phoenix lifecycle transition")
        previous=tick;offset+=n
    check(not unit and offset==len(raw),"Incomplete Phoenix tracker stream")
    return {r["m_userId"]:own for own,r in players.items()},hero,awarded,lives,dict(
        opening_greymanes=len(gray_tags),greymane_type_changes=gray_changes,carrion_swarm_bug_births=swarm)


def point_candidates(points,owner,born,end,after):
    # A timing window selects strong witnesses only; the spell can also wait for range or a command queue.
    return [(i,r) for i,r,cell in points[owner] if r["_gameloop"]>after and 1<=born-r["_gameloop"]<=8 and cell==end]


def scan(path,fingerprint,size,build):
    pinned(path,size,fingerprint)
    p=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"]);v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==TARGETS[build][0]),"Build differs")
        slots=p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        who,heroes,awards,lives,facts=unit_ledger(p,arc.read_file("replay.tracker.events"),slots)
        raw=arc.read_file("replay.game.events")
    pointrows=defaultdict(list);gray348=Counter();offset=previous=0;links=Counter()
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        n,rem=divmod(r["_bits"],8);check(n>0 and not rem,"Bad game row")
        tick=r["_gameloop"];k=r["_eventid"];own=who.get(r["_userid"]["m_userId"])
        if k==27 and r["m_abil"] and r["m_abil"]["m_abilLink"]==348 and own in heroes:gray348[heroes[own]]+=1
        if own in awards and k in (27,104):
            point=r["m_data"].get("TargetPoint") if k==27 else r["m_target"]
            if point:
                value={k:v for k,v in r.items() if k!="_bits"}
                check(encode_game_events([dict(value,_gameloop=tick-previous)],p)==raw[offset:offset+n],"Physical input differs")
                if build in TARGETS:
                    check(native_encode([native_row(value,previous,p)])==raw[offset:offset+n],"Independent physical frame differs")
                if k==27 and r["m_abil"]:links[r["m_abil"]["m_abilLink"],r["m_cmdFlags"]]+=1
                pointrows[own].append((i,value,(point["x"]//4096,point["y"]//4096)))
        previous=tick;offset+=n
    check(offset==len(raw),"Unconsumed game bytes")
    anchors=Counter();clean={};matched=Counter();lags=Counter();updates=0
    for own,key,born,start,end,cell in lives:
        check(start!=cell,"Stationary Phoenix needs separate evidence")
        matches=point_candidates(pointrows,own,born,cell,awards[own])
        issues=[(i,r) for i,r in matches if r["_eventid"]==27]
        if len(issues)!=1:
            matched["multiple_explicit_issues" if issues else "no_matching_explicit_issue"]+=1
            continue
        i,r=issues[0];a=r["m_abil"]
        check(a is not None and a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None and r["m_otherUnit"] is None and
              r["m_unitGroup"] is None and r.get("m_vector") is None and r["m_sequence"] is not None,"Unexpected explicit shape")
        check(i not in clean,"Shared input for multiple generations")
        anchors[a["m_abilLink"],r["m_cmdFlags"]]+=1
        clean[i]=r;lags[born-r["_gameloop"]]+=1
        updates+=sum(e["_eventid"]==104 for _,e in matches)
    sig,=anchors
    return sig,clean,dict(sha256=fingerprint,build=build,heroic_award_loops=sorted(awards.values()),complete_lives=len(lives),
                          simple_link=sig[0],issue_flags=sig[1],all_point_issues_with_link_and_flags=links[sig],
                          uniquely_linked_lives=len(clean),birth_delay_loops=dict(lags),other_matching_point_updates=updates,
                          unresolved_lives=dict(matched),life_loops_min_max=[min(d-b for _,_,b,_,d,_ in lives),max(d-b for _,_,b,_,d,_ in lives)],
                          shared_link_348_by_hero=dict(gray348),**facts)


def generate(source,control,historical,stock,package,output,target_build=CURRENT):
    check(not output.exists(),"Choose a fresh output directory")
    route=catalogs(historical,stock,package,target_build)
    old,source_rows,source_report=scan(source,SOURCE,635140,41810)
    root_key, control_hash, control_size, _, _ = TARGETS[target_build]
    new,_,native_report=scan(control,control_hash,control_size,target_build)
    check(source_report["uniquely_linked_lives"]>=2 and native_report["uniquely_linked_lives"]>=2,"Insufficient independent lifetimes")
    ledger=[];rows=[];frames=[];target=target_protocol()
    for i,r in sorted(source_rows.items()):
        check((r["m_abil"]["m_abilLink"],r["m_cmdFlags"])==old,"Mixed source abilities")
        e=dict(r,m_abil={**r["m_abil"],"m_abilLink":new[0]},m_cmdFlags=new[1],m_vector=None)
        frames.append(native_row(e,rows[-1]["_gameloop"] if rows else 0,target))
        ledger.append([i,r["_gameloop"],27]);rows.append(e)
    raw=encode_game_events(rows,target);index=json.dumps(ledger,separators=(",",":")).encode()
    check(len(rows)==8 and native_encode(frames)==raw and [f.event for f in iter_game_events(raw)]==frames and
          [{k:v for k,v in r.items() if k!="_bits"} for r in target.decode_replay_game_events(raw)]==rows,"Projection wire mismatch")
    with TemporaryDirectory(dir=output.parent) as tmp:
        d=Path(tmp)/"sparse";d.mkdir()
        (d/"game-inputs.private.bin").write_bytes(raw)
        (d/"ordinals.private.json").write_bytes(index)
        d.rename(output)
    return dict(target_build=target_build,root_key=root_key,route=route,source=source_report,control=native_report,
                sparse_rows=len(rows),game_bytes=len(raw),game_sha256=digest(raw),ledger_bytes=len(index),
                ledger_sha256=digest(index),verified_target_sync_records=0,live_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","control","historical","stock","package","output"):cli.add_argument(n,type=Path)
    cli.add_argument("--target-build",type=int,choices=TARGETS,default=CURRENT)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
