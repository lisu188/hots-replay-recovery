"""Project recorded point issues with an explicitly selected living Abathur Symbiote."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from build_gate_order_map import definition
from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import ABATHUR, stripped
from initial_talent_tracker import history
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row, pinned
from match_selections import remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

CONTROLS={ABATHUR:971815,"4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294}
BLAST="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
XML="757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea"
GALAXY="947590b406ae9e2b6af956976c444455d081964c79b6d49dff57ad034acdc6d0"
SYM="AbathurSymbiote"
STAB=SYM+"Stab"
MONSTER="AbathurEvolvedMonstrosity"
TUNNEL="AbathurMonstrosityDeepTunnel"
SUPPRESS=SYM+"SuppressAttack"


def catalog(historical, xml, galaxy, package):
    hero,=[h for h in json.loads(pinned(historical,417280,HISTORICAL)) if h["id"]=="Abathur"]
    card=hero["abilities"][SYM]
    check([(a["id"],a["shortcut"]) for a in card]==[(STAB,"Q"),(SYM+"SpikeBurst","W"),(SYM+"Carapace","E"),
          ("AbathurAssumingDirectControlCancel","R")] and [a["id"] for a in card if a.get("aimType")=="Skillshot"]==[STAB]
          and card[0]["cooldown"]==3,"Unexpected historical Q card")
    root=ET.fromstring(pinned(xml,309244,XML))
    unit,=root.findall(f"CUnit[@id='{SYM}']")
    ability,=root.findall(f"CAbilEffectTarget[@id='{STAB}']")
    def has(node,query):
        check(node.find(query) is not None,query)
    for query in [f"AbilArray[@Link='{STAB}']",f"CardLayouts/LayoutButtons[@Slot='Ability1'][@AbilCmd='{STAB},Execute']",
                  f"BehaviorArray[@Link='{SUPPRESS}']","AbilArray[@Link='move']",f"AbilArray[@Link='{TUNNEL}']"]:
        has(unit,query)
    for query in [f"CmdButtonArray[@index='Execute'][@DefaultButtonFace='{STAB}']","Effect[@value='StabCreateSet']",
                  "Cost/Charge/CountMax[@value='2']","Cost/Charge/TimeUse[@value='3']",
                  "Cost/Cooldown[@TimeStart='0.5'][@TimeUse='1']"]:
        has(ability,query)
    for id_ in (SYM+"SpikeBurst",SYM+"Carapace","AbathurAssumingDirectControlCancel"):
        has(root,f"CAbilEffectInstant[@id='{id_}']")
    for query in [f"CBehaviorBuff[@id='{SUPPRESS}']/Modification/AbilLinkDisableArray[@value='attack']",
                  "CEffectSet[@id='StabCreateSet']/EffectArray[@value='StabCreatePersistent']",
                  f"CEffectCreatePersistent[@id='StabCreatePersistent']/PeriodicEffectArray[@value='{STAB}LaunchMissile']",
                  f"CAbilEffectTarget[@id='{TUNNEL}']/Cost/Cooldown[@TimeUse='80']"]:
        has(root,query)
    lib=pinned(galaxy,1381072,GALAXY).decode("utf-8-sig").replace("\r\n","\n")
    host=definition(lib,"bool","libGDHL_gt_HeroAbathurSymbiotedMonstrositySymbioted_Func")
    follow=definition(lib,"bool","libGDHL_gt_HeroAbathurSymbiote_Func")
    check(f'UnitGetType(libGDHL_gf_AbathurSymbioteTarget()) == "{MONSTER}"' in host and
          f'UnitBehaviorRemove(libGDHL_gf_AbathurSymbioteUnit(), "{SUPPRESS}", 1);' in host and
          '"AbathurMonstrosityDeepTunnelCarry"' in host and
          follow.count("UnitSetPosition(libGDHL_gv_heroAbathurSymbioteUnit[lv_abathurPlayer], UnitGetPosition(lv_symbioteHost)")==2 and
          'OrderTargetingPoint(AbilityCommand("AbathurSymbioteStab", 0), EventUnitTargetPoint())' in lib,
          "Host suppression, control or named point order differs")
    pinned(package,2226033,BLAST)
    relevant={SYM,STAB,MONSTER,TUNNEL,SUPPRESS,"AbathurMonstrosityDeepTunnelCarry","StabCreateSet","StabCreatePersistent",
              STAB+"LaunchMissile",SYM+"SpikeBurst",SYM+"Carapace","AbathurAssumingDirectControlCancel","move","attack"}
    with closing(MPQArchive(package)) as arc:
        for key in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if key.lower().startswith("base.stormdata\\gamedata\\") and key.lower().endswith(".xml"):
                check(not any(n.get("id") in relevant for n in ET.fromstring(read_member(arc,key))),
                      "Map overrides a checked catalog ID")


def eligible(row,active,held):
    if len(active)!=1 or active[0] not in held:
        return False
    abi=row["m_abil"]
    return (set(row["m_data"])=={"TargetPoint"} and abi is not None and
            abi["m_abilCmdIndex"]==0 and abi["m_abilCmdData"] is None and
            row["m_otherUnit"] is None and row["m_unitGroup"] is None and row.get("m_vector") is None
            and type(row["m_sequence"]) is int)


def read_case(path, fingerprint, size, build):
    pinned(path,size,fingerprint)
    p=load_protocol(41810) if build==41810 else target_protocol()
    bits=18 if build==41810 else 22
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check((h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Wrong build/root")
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        game,track=(read_member(arc,k) for k in ("replay.game.events","replay.tracker.events"))
    events=list(p.decode_replay_tracker_events(track))
    setup,heroes,_=history(events)
    (uid,pl),=[(s["m_userId"],i) for i,s in enumerate(lobby,1) if s["m_hero"]==b"Abathur" and
               s["m_control"]==2 and not s["m_observe"]]
    check(setup[uid][1]==pl and heroes[pl][1]=="HeroAbathur","Different issuer")
    def tag(r):
        return (r["m_unitTagIndex"]<<bits)|r["m_unitTagRecycle"]
    births={}
    deaths={}
    rewards=[]
    prev=off=0
    for e in events:
        n,rest=divmod(e["_bits"],8)
        check(n>0 and not rest,"Invalid tracker boundary")
        eid,tick=e["_eventid"],e["_gameloop"]
        checked=False
        if eid==1 and e["m_unitTypeName"] in (SYM.encode(),MONSTER.encode()) and e["m_controlPlayerId"]==pl:
            k=tag(e)
            check(k not in births,"Reused tag")
            births[k]=(e["m_unitTypeName"],tick)
            checked=True
        elif eid==2 and tag(e) in births:
            check(tag(e) not in deaths,"Duplicate death")
            deaths[tag(e)]=tick
            checked=True
        elif eid in (3,4,12) and tag(e) in births:
            raise ValueError("Unexpected control/type/revival change within measured unit")
        elif e.get("m_eventName")==b"TalentChosen" and any(v["m_key"]==b"PlayerID" and v["m_value"]==pl for v in e["m_intData"]):
            rewards.extend(v["m_value"] for v in e["m_stringData"] if v["m_key"]==b"PurchaseName")
        if checked:
            check(encode_tracker_events([{**stripped(e),"_gameloop":tick-prev}],p)==track[off:off+n],
                  "Physical birth or death differs")
        off+=n
        prev=tick
    check(off==len(track),"Incomplete tracker")
    sym={k:(start,deaths.get(k)) for k,(kind,start) in births.items() if kind==SYM.encode()}
    monsters={k:(start,deaths.get(k)) for k,(kind,start) in births.items() if kind==MONSTER.encode()}
    held=set()
    selected=set()
    inside=[]
    outside=Counter()
    all_users=defaultdict(set)
    target_shapes=defaultdict(set)
    gaps=[]
    last={}
    normal_points=0
    prev=off=0
    for i,e in enumerate(p.decode_replay_game_events(game)):
        n,rest=divmod(e["_bits"],8)
        check(n>0 and not rest,"Invalid game boundary")
        eid,tick,user=e["_eventid"],e["_gameloop"],e["_userid"]["m_userId"]
        wire=game[off:off+n]
        if eid==27 and e["m_abil"]:
            link=e["m_abil"]["m_abilLink"]
            all_users[link].add(user)
            target_shapes[link].add(tuple(e["m_data"]))
        if user==uid:
            if eid==29:
                raise ValueError("Unmodeled control-group action")
            if eid==28:
                check(e["m_controlGroupId"]==10,"Different selection bank")
                delta=e["m_delta"]
                adds=delta["m_addUnitTags"]
                held=set(remove_items(sorted(held),delta["m_removeMask"]))|set(adds)
                selected.update(k for k in adds if k in sym)
                check(encode_game_events([{**stripped(e),"_gameloop":tick-prev}],p)==wire,"Selection frame differs")
            if eid==27 and "TargetPoint" in e["m_data"]:
                active=[k for k,(a,b) in sym.items() if a<tick and (b is None or tick<b)]
                if e["m_abil"] is None:
                    normal_points+=bool(active)
                else:
                    row=stripped(e)
                    signature=(row["m_abil"]["m_abilLink"],row["m_cmdFlags"])
                    if active:
                        check(eligible(row,active,held) and active[0] in selected,"Ambiguous selected point issue")
                        tag_=active[0]
                        if tag_ in last:
                            gaps.append(tick-last[tag_])
                        last[tag_]=tick
                        mon=any(start<=tick and (end is None or tick<end) for start,end in monsters.values())
                        inside.append((i,row,signature,mon))
                    else:
                        outside[signature]+=1
                    check(encode_game_events([{**row,"_gameloop":tick-prev}],p)==wire,"Named physical issue differs")
                    if build!=41810:
                        check(native_encode([native_row(row,prev,p)])==wire,"Native physical issue differs")
        off+=n
        prev=tick
    check(off==len(game),"Incomplete game")
    signature,={s for _,_,s,_ in inside}
    check(not any(link==signature[0] for link,flag in outside) and all_users[signature[0]]=={uid} and
          target_shapes[signature[0]]=={("TargetPoint",)},
          "Link leaks to another issuer or outside attachment")
    if build==98785:
        check(not monsters and b"AbathurHeroicAbilityUltimateEvolution" in rewards,"Monstrosity could have supplied control link")
    return inside,signature,dict(replay=fingerprint,symbiote_births=len(sym),explicitly_selected_symbiotes=len(selected),
        monstrosity_births=len(monsters),typed_selected_point_issues=len(inside),
        issues_without_live_monstrosity=sum(not m for _,_,_,m in inside),
        outside_typed_point_issues=sum(outside.values()),other_links_outside=sorted({link for link,flag in outside}),
        implicit_point_issues_during_attachment=normal_points,
        minimum_same_symbiote_reissue_gap=min(gaps),same_symbiote_reissue_gaps_below_16=sum(g<16 for g in gaps))


def run(source,controls,historical,xml,galaxy,package,output):
    check(not output.exists() and len(controls)==2,"Supply two controls and a fresh output directory")
    catalog(historical,xml,galaxy,package)
    paths={digest(path.read_bytes()):path for path in controls}
    check(paths.keys()==CONTROLS.keys(),"Wrong pair of current replays")
    refs=[]
    signatures=set()
    for key,path in sorted(paths.items()):
        _,signature,receipt=read_case(path,key,CONTROLS[key],98785)
        signatures.add(signature)
        refs.append(receipt)
    modern,=signatures
    admitted,original,old=read_case(source,SOURCE,635140,41810)
    check(len(admitted)==102 and sum(r["typed_selected_point_issues"] for r in refs)==317 and
          original==(172,256) and modern==(202,34603264),"Unexpected link, flags or reference counts")
    target=target_protocol()
    rows=[{**r,"m_abil":{**r["m_abil"],"m_abilLink":modern[0]},"m_cmdFlags":modern[1],"m_vector":None}
          for i,r,s,m in admitted]
    ledger=json.dumps([[i,r["_gameloop"],27] for i,r,s,m in admitted],separators=(",",":")).encode()
    data=encode_game_events(rows,target)
    native=[native_row(row,rows[i-1]["_gameloop"] if i else 0,target) for i,row in enumerate(rows)]
    check(native_encode(native)==data and [frame.event for frame in iter_game_events(data)]==native and
          [stripped(r) for r in target.decode_replay_game_events(data)]==rows,"Detached current stream differs")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"casts"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(target_build=98785,target_root=ROOT_KEY,map_sha256=BLAST,stock_xml_sha256=XML,
                stock_galaxy_sha256=GALAXY,historical_card_sha256=HISTORICAL,source=old,current_controls=refs,
                source_link_and_flags=original,target_link_and_flags=modern,sparse_rows=len(rows),
                game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                numeric_link_directly_named_by_replay=False,actual_cast_acceptance_or_hit_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","historical","xml","galaxy","package","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--controls",nargs=2,type=Path,required=True)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
