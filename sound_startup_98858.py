"""Verify ordinary startup constructors, catalog choices and independent sound report deadlines."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import md5, sha256
from itertools import combinations
import json
from math import ceil, prod
from pathlib import Path
import re
import struct
from xml.etree import ElementTree
from zipfile import ZipFile

from audit_loadout_98858 import XML
from build_gate_order_map import definition
from dispatch_layout_98858 import TEXT
from dragon_announcer_default_map import CORE, DEFAULT, init_lines, script
from first_sync_state_98858 import NEW_INDEX, galaxy
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from literal_inputs_98785 import SOURCE
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from opening_sound_98858 import role_values
from opening_sound_roles import COMMON
from protocol_loader import load_protocol
from verify_dragon_announcer_producer import AUDIO, ogg_stream, ordered
from well_resources_98785 import WELLS


CASES = "43a05f6a499bf7e12965fe45794af71925f98897e5d7385de8d6d68133d54f76"
CHOICES = "870bd0a2e1bb7ee47486700ec910a7b417913efc730ce2f5bf2111c22d655823"
LIBS = {"ailib":"AIAI","gamedatahelperlib":"GDHL","gamelib":"Game","heroeslib":"Core",
        "mapmechanicslib":"MapM","soundlib":"Sond","startingexperiencelib":"StEx",
        "supportlib":"Sprt","uilib":"UIUI"}
CALL = re.compile(r"\b(PlayerGroupEmpty|TimerCreate|UnitGroupEmpty)\(\)")
LOOP = re.compile(r"for \((\w+) = 0; \1 <= (\w+); \1 \+= 1\) \{")


def original_native(exe, reference):
    pe, raw = Image(pinned(exe,OLD_PE)), pinned(reference,TEXT)
    def at(site,length):
        return raw[site-0xba000:site-0xba000+length]
    def relative(site,opcode,target):
        value = bytes.fromhex(opcode)
        p = site+len(value)
        check(at(site,len(value)) == value and p+4+struct.unpack("<i",at(p,4))[0] == target,
              "Unexpected relative operand")
    for name,literal,bind,desc,ordinal,vm,call,body in (
        ("PlayerGroupEmpty",0x29aa098,0x233be6,0x233bed,1128,0x20026fb,0x20026fb,0x20c6090),
        ("PlayerGroupAll",0x29aa0c0,0x233c22,0x233c29,1130,0x2002751,0x2002751,0x20c5ef0),
        ("PlayerGroupSingle",0x29aa0e8,0x233c5e,0x233c65,1132,0x200279f,0x20027a2,0x20c6830),
        ("UnitGroupEmpty",0x29add50,0x239ab2,0x239ab9,1794,0x2007d42,0x2007d42,0x20c8380),
        ("TimerCreate",0x29ab410,0x235d6f,0x235d76,1361,0x20042b7,0x20042b7,0xc29ca0)):
        check(pe.read(literal,len(name)+1) == name.encode()+b"\0","Wrong VM native literal")
        relative(bind,"488d15",literal)
        relative(desc,"488d0d",0x4120b50+ordinal*24)
        check(struct.unpack("<I",at(0x200accc+4*ordinal,4))[0] == vm,"Different VM slot")
        relative(call,"e8",body)
    for call,target in ((0x20c6094,0x20c5df0),(0x20c5ef4,0x20c5df0),(0x20c6838,0x20c5df0),
                        (0x20c5e41,0x1ff7240),(0x20c83c0,0x1ff7240),(0xc29ca4,0xc29b30),
                        (0xc29b92,0x1ff7240),(0x20d3b34,0x1ff7240),(0x20d62dc,0x1ff7240)):
        relative(call,"e8",target)
    check(at(0x20c5ef9,11)==bytes.fromhex("81 48 10 ff ff 00 00 8b 40 08 48"),"PlayerGroupAll mask")


def count_calls(body, constants):
    nesting, tally = [], Counter()
    for line in map(str.strip,body.splitlines()[1:-1]):
        if line.endswith("{"):
            m = LOOP.fullmatch(line)
            bound = (constants.get(m[2],m[2]) if m else "")
            nesting.append(int(bound)+1 if bound.isdecimal() else None)
        elif line == "}":
            nesting.pop()
        else:
            for name in CALL.findall(line):
                check(None not in nesting,"Constructor inside an unproved branch or loop")
                tally[name] += prod(nesting)
    check(not nesting,"Unbalanced initializer")
    return tally


def startup(folder,index,map_path,xml,choices):
    indexed = galaxy(index,NEW_INDEX)
    libraries,headers = {}, []
    for lib in LIBS:
        for ext in (".galaxy","_h.galaxy"):
            name=lib+ext
            raw=(folder/name).read_bytes()
            check((md5(raw).hexdigest(),len(raw)) == indexed[
                "mods/heroesdata.stormmod/base.stormdata/triggerlibs/"+name],"Current Galaxy member")
            source=raw.decode("utf-8-sig").replace("\r","")
            if ext==".galaxy":
                libraries[lib]=source
            else:
                headers.append(source)
    constants=dict(re.findall(r"const int (\w+) = ([^;]+);","\n".join(headers)))
    check(sha256(map_path.read_bytes()).hexdigest()==WELLS,"Wrong candidate map")
    map_script=script(map_path)
    source=map_script.decode("utf-8-sig").replace("\r","")
    ordered(definition(source,"void","InitMap"),"InitLibs();","InitTriggers();")
    ordered(definition(source,"void","InitLibs"),"libNtve_InitLib();","libCore_InitLib();")
    actions=init_lines(map_script)
    check(actions.count(DEFAULT)==actions.count(CORE)==1 and actions.index(CORE)<actions.index(DEFAULT),"Map setup")
    core,game,sound=(libraries[k] for k in ("heroeslib","gamelib","soundlib"))
    ordered(definition(core,"void","libCore_InitLib"),"libCore_InitLibraries();","libCore_InitVariables();")
    init=definition(core,"void","libCore_InitLibraries")
    tallies={}
    for name,prefix in LIBS.items():
        entry=f"lib{prefix}_InitVariables"
        check(prefix=="Core" or init.count(entry+"();")==1,"Library initialization is unbound")
        body=definition(libraries[name],"void",entry)
        ordered(body,"if ("+entry+"_completed)", "return;", entry+"_completed = true;")
        tallies[name]=count_calls(body,constants)
    total=sum(tallies.values(),Counter())
    check(total=={"PlayerGroupEmpty":305,"UnitGroupEmpty":713,"TimerCreate":713},"Different constructor census")
    check(constants["libCore_gv_bALMaxEnginePlayerCount"]=="15","Maximum player index")
    ordered(definition(core,"bool","libCore_gt_InitializeStormMod_Func"),
            "TriggerExecute(libCore_gt_InitializeData, true, false)")
    ordered(definition(core,"bool","libCore_gt_InitializeData_Func"),
            "autoFE901BA2_ae = libCore_gv_bALMaxEnginePlayerCount","lv_itPlayer = 0;",
            "lv_itPlayer <= autoFE901BA2_ae","libCore_gv_playerGroupFromPlayer[lv_itPlayer] = PlayerGroupSingle(lv_itPlayer)")
    ordered(core,"if (((lp_index <= 0) || (lp_heroLink == null)))","return ;","lv_heroCatalogLink = (lv_heroID)")
    check(core.count("lv_heroCatalogLink = (lv_heroID)")==1,"Ambiguous hero data setter")
    ordered(core,"libCore_gf_DataAnnouncerVOMapDataField(libCore_ge_AnnouncerVOEvents_GetReadyForBattle, \"HeroSelect\", false)")
    loader=definition(core,"void","libCore_gf_DataLootContentLoadAnnouncerPackDataIntoIndex")
    ordered(loader,'"VoiceOver", c_playerAny','if ((lv_announcerVOID == ""))','return ;',
            '"Hero", c_playerAny','lv_announcerIsPlayerAssigned = lp_announcerIsPlayerAssigned',
            "lv_heroData.lv_heroCatalogLink ==",'lv_vOString + "Player"','lv_announcerVOID + "_" + lv_dataFieldMapString')
    ordered(definition(game,"void","libGame_gf_HeroSelectionSetBNetLootContentSelectionsForAllPlayers"),
            "lv_itPlayer = 1;","PlayerAnnouncerPack(lv_itPlayer)",'== "RandomAnnouncerPack"',
            "DataLootContentLoadAnnouncerPackDataIntoIndex(lv_announcerPackLink, lv_itPlayer, true)")
    ordered(definition(sound,"void","libSond_gf_SoundAnnouncerVOPlayAnnouncerVOForPlayer"),
            "SoundPlayForPlayer(SoundLink(lv_soundID, c_soundIndexAny)","libCore_gv_playerGroupFromPlayer[lp_player]")
    check(sha256(xml.read_bytes()).hexdigest()==XML and sha256(choices.read_bytes()).hexdigest()==CHOICES,"Catalog or selected setup")
    with ZipFile(xml) as z:
        def table(path):
            return ElementTree.fromstring(z.read(path))
        prefix="mods/heroesdata.stormmod/base.stormdata/gamedata/"
        main=table(prefix+"announcerpackdata.xml")
        lady=table(prefix+"announcers/ladyofthornsvodata.xml")
        optional=main.find("CAnnouncerPack[@id='NoAnnouncerPack']")
        typ=main.find("CAnnouncerPack[@id='StormAnnouncerPackQuick']")
        pack=lady.find("CAnnouncerPack[@id='LadyofThorns']")
        check(optional.get("parent") is None and optional.find("VoiceOver") is None and
              table("mods/core.stormmod/base.stormdata/gamedata/announcerpackdata.xml").find("CAnnouncerPack[@default='1']/VoiceOver") is None,
              "NoAnnouncerPack voice override")
        check((pack.get("parent"),pack.get("heroid"),typ.find("Hero").get("value"),typ.find("VoiceOver").get("value"))
              ==("StormAnnouncerPackQuick","AI","##heroid##","##id##"),"Announcer inheritance")
        variant=lady.find("CSound[@id='LadyofThorns_HeroSelect']")
        check([a.get("TemplateParam") for a in variant.findall("AssetArray")]==["LadyofThorns_HeroSelect00"],
              "Different selection assets")
    check(sorted((s,n,c) for s,i,n,c,j in json.loads(choices.read_bytes()) if i==4035)
          ==[(s,"NoAnnouncerPack","NoAP") for s in range(1,11)],"Ten target pack assignments")
    return dict(by_library=tallies,constructor_calls=total,selected_initializers=sum(total.values()),
                retained_singleton_constructors=16,default_assignment_group_constructor=1,
                selected_successful_calls_before_sound=sum(total.values())+17)


def observe(path,original=False):
    p=load_protocol(41810) if original else target_protocol()
    build=41810 if original else 98858
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check((h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3,"Replay build")
        check(original or h["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Different target root")
        handles=p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"]
        check(original or (len(handles)==6 and sha256(b"".join(handles)).hexdigest()==
              "8d907c461119dc60ca7287f64c7572ea069d3754ee9d89bd86826b5a61f119f8"),"Different stock Dragon setup")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        rows=p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events"))
        users,gates={},[]
        for row in rows:
            if row["_gameloop"]==0 and row["_eventid"]==9 and row["m_userId"] is not None:
                s=slots[row["m_slotId"]]
                check(s["m_userId"]==row["m_userId"] and s["m_observe"]==0 and s["m_control"]==2,"User binding")
                users[row["m_userId"]]=row["m_playerId"]
            if row.get("m_eventName")==b"GatesOpen":
                gates.append(row["_gameloop"])
        check(len(users)==10 and set(users.values())==set(range(1,11)) and gates==[610],"Starting participants or timer")
        game=read_member(arc,"replay.game.events")
    observers=sum(s["m_control"]==2 and bool(s["m_observe"]) and s["m_userId"] is not None for s in slots)
    packs={users[s["m_userId"]]:s.get("m_announcerPack") for s in slots if s["m_userId"] in users}
    if original:
        check(all(s["m_hero"] and s["m_hero"]!=b"AI" for s in slots if s["m_userId"] in users),"Unexpected original hero")
    streams=defaultdict(list)
    for r in p.decode_replay_game_events(game):
        if r["_gameloop"]>300:
            break
        if r["_eventid"]==46:
            uid=r["_userid"]["m_userId"]
            check(uid in users,"Additional reporting observer")
            streams[users[uid]].append((r["_gameloop"],r["m_sound"]))
    first=min(s[0][0] for s in streams.values())
    roles,strict,_,extended=role_values({i:[w for t,w in rs if t<=first+100] for i,rs in streams.items()},build)
    check(roles and max(strict,extended)==10 and len(set(roles.values()))==11,"Unresolved sound roles")
    earliest={i:min(t for rs in streams.values() for t,w in rs if w==word) for i,word in roles.items()}
    eligible={i for i in packs if packs[i] in (b"NoAnnouncerPack",b"LadyofThorns")}
    peer_lags=[]
    for i in sorted(eligible):
        own=min(t for t,w in streams[i] if w==roles[i])
        peer=min(t for j,rs in streams.items() if j!=i for t,w in rs if w==roles[i])
        peer_lags.append(own-peer)
    pairs=list(combinations(eligible,2))
    return dict(first_loop=first,all_eleven_reported_by=max(earliest.values()),spectators=observers,
                recipient_roles_using_map_pack=len(eligible),same_cue_role_pairs=len(pairs),
                different_words_in_these_pairs=sum(roles[a]!=roles[b] for a,b in pairs),
                own_report_minus_first_peer=peer_lags,common_word=roles[COMMON])


def audit(prior,reference,libraries,index,wells,xml,loadout,audio,original,controls):
    original_native(prior,reference)
    result=startup(libraries,index,wells,xml,loadout)
    key="LadyofThorns_HeroSelect00"
    sound=audio.read_bytes()
    check(len(sound)==47532 and md5(sound).hexdigest()=="0f67570fa91bc4973b466b1931c2462c" and
          sha256(sound).hexdigest()==AUDIO[key][0],"Unexpected 98858 enUS asset")
    ogg=ogg_stream(sound)
    rounded=ceil(ogg["samples"]*16/ogg["sample_rate_hz"])
    check(rounded==46,"Unexpected enUS duration")
    pinned(original,(635140,SOURCE))
    rows={sha256(p.read_bytes()).hexdigest():p for p in controls}
    check(len(rows)==len(controls)==7 and sha256(("\n".join(sorted(rows))+"\n").encode()).hexdigest()==CASES,
          "Different cohort of seven stock Dragon recordings")
    cases={key:observe(path) for key,path in sorted(rows.items())}
    lags=[v for case in cases.values() for v in case["own_report_minus_first_peer"]]
    check(len(lags)==16 and sum(lag>rounded for lag in lags)==15 and
          all(c["all_eleven_reported_by"]<=68 for c in cases.values()),"Different physical results")
    return dict(build=98858,native_constructor_implementation_build=98348,startup=result,
                original=observe(original,True),controls=cases,en_us_audio_loops_ceil=rounded,
                all_report_deadlines=dict(Counter(r["all_eleven_reported_by"] for r in cases.values())),
                same_cue_pairs=sum(c["same_cue_role_pairs"] for c in cases.values()),
                creation_time_contradictions=sum(lag>rounded for lag in lags),eligible_recipients=len(lags),
                recovered_target_sound_handle=None)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("prior","reference","libraries","index","wells","xml","loadout","audio","original"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",type=Path,nargs=7)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
