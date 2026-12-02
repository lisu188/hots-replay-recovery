"""Compare common point and unit orders, exact credited kills, and per-user command flag words."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import ABATHUR, stripped
from literal_inputs_98785 import CONTROLS, ROOT_KEY, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


EXTRA=MORE|{
    ABATHUR:971815,
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":1191738,
    "23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb":1574655,
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294,
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093":1235078,
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734":1081143,
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa":1351155}
BLAST="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
CORE="661d172b19bb5e26fa1dae9aa10cc6697722ce77469ed83dd67f6a34c9cc628d"
ABIL="d46f3eb576f9672c4c7722e95d136b5327ea4745941299a54507f1a2175dc049"
UNIT="e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"
AI="242adcfd949f3862582a09ae397fb1019458051269180014cdd06c2abcf47de9"


def catalog(directory, lib, package):
    root=directory/"mods"
    def xml(mod,name,size,h):
        return ET.fromstring(pinned(root/mod/"base.stormdata/gamedata"/name,size,h))
    core=xml("core.stormmod","abildata.xml",15260,CORE)
    shared=xml("heroesdata.stormmod","abildata.xml",55071,ABIL)
    units=xml("heroesdata.stormmod","unitdata.xml",188555,UNIT)
    ai=pinned(lib,163461,AI).decode("utf-8-sig")
    for role,ability,index in [("Move","move",0),("AcquireMove","move",3),("Turn","move",4),("Attack","attack",0)]:
        check(f'libAIAI_gv_aI{role}Abil = AbilityCommand("{ability}", {index});' in ai,"AI order index differs")
    for parent,cmd,face in [("CAbilMove","Move","Move"),("CAbilMove","Patrol","MovePatrol"),
                            ("CAbilMove","AcquireMove","AcquireMove"),("CAbilAttack","Execute","Attack")]:
        check(core.find(f"{parent}[@default='1']/CmdButtonArray[@index='{cmd}'][@DefaultButtonFace='{face}']") is not None,
              "Core button changed")
    check(shared.find("CAbilAttack[@id='attack']/SupportedFilters").get("value")=="-;Player,Ally" and
          shared.find("CAbilMove[@id='move']/MoveFilters").get("value")=="-;Player,Ally,Dead","Changed target filters")
    paired=[]
    for u in units:
        buttons={r.get("AbilCmd") for r in u.findall("CardLayouts/LayoutButtons[@Slot='Attack']")}
        if {"attack,Execute","move,AcquireMove"}<=buttons:
            paired.append(u.get("id"))
    check(paired,"Missing dual attack hotkey slots")
    pinned(package,2226033,BLAST)
    with closing(MPQArchive(package)) as arc:
        abi=ET.fromstring(read_member(arc,r"Base.StormData\GameData\AbilData.xml"))
        check(not any(n.get("id") in ("attack","move") for n in abi),"Custom overrides global orders")
    return dict(core_abilities=CORE,shared_abilities=ABIL,shared_units=UNIT,ai_script=AI,
                map_sha256=BLAST,units_with_attack_and_acquire_move_on_same_slot=paired)


def case(path,key,size,build):
    pinned(path,size,key)
    p=load_protocol(41810) if build==41810 else target_protocol()
    link,bits=(31,18) if build==41810 else (26,22)
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(h["m_version"]["m_build"]==h["m_version"]["m_baseBuild"]==h["m_dataBuildNum"]==build and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Different native identity")
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        game,track=(read_member(arc,k) for k in ("replay.game.events","replay.tracker.events"))
    people={s["m_userId"]:(i,s["m_teamId"],s["m_hero"]) for i,s in enumerate(lobby,1) if s["m_control"]==2 and not s["m_observe"]}
    primary_types={owner:b"Hero"+hero for owner,side,hero in people.values()}
    sides={i:side for i,side,hero in people.values()}|{11:0,12:1}
    hero_tags=defaultdict(set)
    deaths=defaultdict(list)
    prev=off=0
    for r in p.decode_replay_tracker_events(track):
        eid,tick=r["_eventid"],r["_gameloop"]
        n,rest=divmod(r["_bits"],8)
        check(n>0 and not rest,"Invalid tracker boundary")
        tag=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        if eid==1 and tick<=82 and r.get("m_unitTypeName")==primary_types.get(r["m_controlPlayerId"]):
            hero_tags[r["m_controlPlayerId"]].add(tag)
        if eid==2 and r["m_killerUnitTagIndex"] is not None:
            killer=r["m_killerUnitTagIndex"],r["m_killerUnitTagRecycle"]
            if killer in hero_tags[r["m_killerPlayerId"]]:
                check(encode_tracker_events([{**stripped(r),"_gameloop":tick-prev}],p)==track[off:off+n],"Physical kill differs")
                deaths[tag].append((tick,r["m_killerPlayerId"],killer))
        prev,off=tick,off+n
    check(off==len(track),"Incomplete tracker")
    check(all(len(tags)<=1 for tags in hero_tags.values()),"Multiple initial primary hero generations")
    flags=Counter()
    relationships=Counter()
    target_units=[]
    point_words=defaultdict(set)
    options={}
    later=defaultdict(list)
    heroes=set()
    indices=Counter()
    unusual_low=Counter()
    prev=off=0
    for i,r in enumerate(p.decode_replay_game_events(game)):
        eid,tick,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        n,rest=divmod(r["_bits"],8)
        check(n>0 and not rest,"Invalid game boundary")
        if u in people:
            owner,side,hero=people[u]
            if eid==7 and tick==0:
                options[u]=tuple(sorted((k,v) for k,v in r.items() if not k.startswith("_") and k not in ("m_buildNum","m_baseBuildNum")))
            if eid in (27,28,29,104,105):
                later[u].append((tick,i))
            if eid==27 and r["m_abil"] and r["m_abil"]["m_abilLink"]<100 and r["m_abil"]["m_abilCmdIndex"]>=2:
                ability=r["m_abil"]
                shape,=r["m_data"]
                unusual_low[ability["m_abilLink"],ability["m_abilCmdIndex"],shape]+=1
            if eid==27 and r["m_abil"] and r["m_abil"]["m_abilLink"]==link:
                mode,=r["m_data"]
                word=r["m_cmdFlags"]
                index=r["m_abil"]["m_abilCmdIndex"]
                indices[index]+=1
                heroes.add(hero.decode())
                flags[(mode,word)]+=1
                check(encode_game_events([{**stripped(r),"_gameloop":tick-prev}],p)==game[off:off+n],"Physical global issue differs")
                if build==98785:
                    check(native_encode([native_row(stripped(r),prev,p)])==game[off:off+n],"Native global issue differs")
                if mode=="TargetUnit":
                    su=r["m_data"][mode]
                    who=su["m_snapshotControlPlayerId"]
                    rel="own" if who==owner else "ally" if sides.get(who)==side else "opponent" if who in sides else "other"
                    relationships[rel]+=1
                    t=su["m_tag"]
                    target_units.append((i,tick,u,(t>>bits,t&((1<<bits)-1))))
                if mode=="TargetPoint":
                    point_words[u].add(word)
        prev,off=tick,off+n
    check(off==len(game),"Incomplete game")
    matched=set()
    for i,tick,u,target in target_units:
        own=people[u][0]
        for death,player,killer in deaths.get(target,[]):
            if player!=own or killer not in hero_tags[own] or not tick<=death<=tick+16:
                continue
            follow=bisect_left(later[u],(tick,i+1))
            if follow<len(later[u]) and later[u][follow][0]<=death:
                continue
            matched.add((i,tick,death))
    classes=defaultdict(set)
    for u,words in point_words.items():
        classes[(people[u][2],options[u])].update(words)
    rec=dict(replay_sha256=key,build=build,link=link,command_indices=dict(sorted(indices.items())),heroes=sorted(heroes),
             issue_flags_by_shape={k:{str(w):n for (shape,w),n in sorted(flags.items()) if shape==k} for k in sorted({s for s,w in flags})},
             unit_snapshot_ownership=dict(sorted(relationships.items())),exact_target_primary_hero_kills=len(matched),
             exploratory_other_sub100_commands_index_two_or_above=[
                 dict(link=k,index=idx,target=shape,rows=n) for (k,idx,shape),n in sorted(unusual_low.items())],
             players_with_multiple_point_flag_words=sum(len(v)>1 for v in point_words.values()))
    return rec,classes


def run(source,controls,directory,ai,package):
    maps=catalog(directory,ai,package)
    source_rec,source_classes=case(source,SOURCE,635140,41810)
    paths={digest(path.read_bytes()):path for path in controls}
    check(len(controls)==len(paths)==14 and paths.keys()==(CONTROLS|EXTRA).keys(),"Different controls")
    refs=[]
    all_classes=defaultdict(set)
    for group, partition in [("discovery",CONTROLS),("held_out",EXTRA)]:
        for key,size in sorted(partition.items()):
            row,classes=case(paths[key],key,size,98785)
            row["partition"]=group
            refs.append(row)
            for k,words in classes.items():
                all_classes[k].update(words)
    match_source=[sorted(all_classes[k]) for k in source_classes if k in all_classes]
    same_opt=Counter(len(words) for words in all_classes.values())
    flag_pairs=Counter(tuple(sorted(words)) for words in all_classes.values() if len(words)>1)
    return dict(map_inputs=maps,source=source_rec,controls=refs,
                source_hero_and_exact_options_with_current_player=len(match_source),
                supported_current_point_words_for_these_source_classes=match_source,
                current_distinct_hero_and_complete_user_option_groups_by_point_word_count=dict(sorted(same_opt.items())),
                current_flag_combinations_in_colliding_groups={",".join(hex(w) for w in combo):n for combo,n in sorted(flag_pairs.items())},
                disclosure="Private hotkey profile names enter exact equality checks and are omitted from this output",
                actual_symbolic_ability_resolved=False,actual_ten_target_flags_resolved=False,emitted_game_rows=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","directory","ai","package"):cli.add_argument(n,type=Path)
    cli.add_argument("--controls",required=True,nargs=14,type=Path)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
