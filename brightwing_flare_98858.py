"""Reconstruct TEN's explicit Brightwing Arcane Flare attempts from the recorded target points."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from encoders import encode_game_events
from initial_talent_tracker import history
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from sonya_spear_98785 import HISTORICAL, ROOT_98858, WELL_98858, normalize, verify_frame

Q="FaerieDragonArcaneFlare"
CONTROLS={
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd":1306615,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c":943736,
}


def catalog(historical, stock, manifest, package):
    roster=json.loads(pinned(historical,417280,HISTORICAL))
    hero,=(r for r in roster if r["id"]=="FaerieDragon")
    abilities={r["id"]:r for r in hero["abilities"]["FaerieDragon"]}
    check(abilities[Q]["shortcut"]=="Q" and "larger area" in abilities[Q]["description"] and
          "allied Hero" in abilities["FaerieDragonPhaseShiftFlight"]["description"],"Different historical card")
    rows=json.loads(manifest.read_bytes())
    paths=[k for k in rows["physical_members"] if k.endswith("/brightwingdata/brightwingdata.xml")]
    path,=paths
    expected=rows["physical_members"][path]
    check(path in rows["identical_ten_inputs"] and rows["roots"][1]["content_md5"]==ROOT_98858,"Different stock receipt")
    root=ET.fromstring(pinned(stock,expected["bytes"],expected["sha256"]))
    actor=root.find("CUnit[@id='HeroFaerieDragon']")
    check(actor.find(f"CardLayouts/LayoutButtons[@Slot='Ability1'][@AbilCmd='{Q},Execute']") is not None,
          "Q card differs")
    linked={e.get("Link") for e in actor.findall("AbilArray")}
    typed={e.get("id"):e for e in root.findall("CAbilEffectTarget")}
    point={name for name,e in typed.items() if e.find("TargetFilters") is None}
    check(point=={Q} and Q in linked and typed[Q].find("Effect").get("value")=="ArcaneFlareLaunchSet"
          and root.find("CEffectSet[@id='ArcaneFlareLaunchSet']/TargetLocationType").get("value")=="Point"
          and root.find("CEffectLaunchMissile[@id='ArcaneFlareLaunchMissile']/ImpactLocation").get("Value")=="TargetPoint"
          and root.find("CEffectLaunchMissile[@id='ArcaneFlareLaunchMissile']/ImpactEffect").get("value")=="ArcaneFlareSearchSet"
          and root.find("CAbilEffectInstant[@id='FaerieDragonEmeraldWind']") is not None, "Different flare route")
    pinned(package,2240899,WELL_98858)
    with closing(MPQArchive(package)) as arc:
        touched=[]
        for n in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if n.lower().startswith("base.stormdata\\gamedata\\") and n.lower().endswith(".xml"):
                for e in ET.fromstring(read_member(arc,n)):
                    ident=e.get("id","")
                    if "ArcaneFlare" in ident or ident=="HeroFaerieDragon":touched.append((e.tag,ident))
        check(touched==[("CEffectSet","BrightwingArcaneFlareInnerHeroImpactSet")] and
              Q.encode() not in read_member(arc,"MapScript.galaxy"), "Map changes the issuing ability")
    return dict(stock_sha256=expected["sha256"],unique_point_target=Q,map_effect_override=touched,
                source_other_target_abilities=sorted(abilities.keys()-{Q}))


def observe(path,size,key,build):
    pinned(path,size,key)
    p=load_protocol(41810) if build==41810 else target_protocol()
    link=128 if build==41810 else 271
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"]); v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"Wrong build/root")
        raw=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup,heroes,_=history(tr)
    uid,=(u for u,(_,pl) in setup.items() if heroes.get(pl,(None,None))[1]=="HeroFaerieDragon")
    player=setup[uid][1]; slot,=(s for s in slots if s.get("m_userId")==uid)
    check((slot["m_hero"],slot["m_control"],slot["m_observe"])==(b"FaerieDragon",2,0),"Non-primary Brightwing")
    changes=timeline(tr); selected=set(); rows=[]; flags=Counter(); alternatives=Counter(); shapes=defaultdict(set)
    other=set(); rejected=Counter(); offset=previous=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        n,rem=divmod(r["_bits"],8); check(n>0 and not rem,"Invalid game frame")
        tick=r["_gameloop"]; user=r["_userid"]["m_userId"]; kind=r["_eventid"]
        physical=raw[offset:offset+n]
        if user==uid and kind==29:
            raise ValueError("Unresolved selection-bank action")
        if user==uid and kind==28:
            d=r["m_delta"]; check(r["m_controlGroupId"]==10,"Different selection bank")
            selected=set(remove_items(sorted(selected),d["m_removeMask"]))|set(d["m_addUnitTags"])
            verify_frame(p,encode_game_events,r,previous,physical)
        if kind==27 and r["m_abil"] is not None:
            code=r["m_abil"]["m_abilLink"]; shape,=r["m_data"]
            if user!=uid:
                other.add(code)
            else:
                shapes[code].add(shape)
                if shape=="TargetPoint" and code!=link: alternatives[code]+=1
            if code==link and user==uid:
                check(r["m_abil"]==dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None) and
                      shape=="TargetPoint" and set(r["m_data"][shape])=={"x","y","z"} and
                      r["m_sequence"] is not None and all(r.get(k) is None for k in ("m_unitGroup","m_vector","m_otherUnit")),
                      "Different explicit point shape")
                state=None
                if len(selected)==1:
                    tag,=selected; state=at(changes.get(divmod(tag,1<<(18 if build==41810 else 22)),[]),tick)
                if state and state[0]<tick and state[1:]==("HeroFaerieDragon",player,True):
                    verify_frame(p,encode_game_events,r,previous,physical)
                    if build!=41810:check(native_encode([native_row(normalize(r),previous,p)])==physical,"Native frame differs")
                    rows.append((i,normalize(r)));flags[r["m_cmdFlags"]]+=1
                else:rejected["selected_live_actor_unproved"]+=1
        previous,offset=tick,offset+n
    check(offset==len(raw) and link not in other and all(k in other or "TargetUnit" in shapes[k] for k in alternatives),
          "Non-exclusive link or unresolved rival point order")
    return rows,dict(sha256=key,build=build,link=link,verified_flags=dict(sorted(flags.items())),
                     other_point_links=dict(sorted(alternatives.items())),withheld=dict(rejected))


def generate(source,historical,stock,manifest,package,output,controls):
    check(not output.exists(),"Use a fresh destination")
    route=catalog(historical,stock,manifest,package)
    rows,src=observe(source,635140,SOURCE,41810)
    witnesses={}
    flags=set()
    for path in controls:
        key=digest(path.read_bytes())
        check(key in CONTROLS and key not in witnesses,"Unexpected or repeated control")
        _,r=observe(path,CONTROLS[key],key,98858); witnesses[key]=r; flags.update(r["verified_flags"])
    check(witnesses.keys()==CONTROLS.keys() and flags=={256,0x100100} and set(src["verified_flags"])=={256},
          "Different source/current command modes")
    p=target_protocol(); out=[]; ledger=[]
    for i,r in rows:
        out.append({**r,"m_abil":{**r["m_abil"],"m_abilLink":271},"m_vector":None})
        ledger.append([i,r["_gameloop"],27])
    wire=encode_game_events(out,p)
    native=[native_row(row,out[i-1]["_gameloop"] if i else 0,p) for i,row in enumerate(out)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [normalize(r) for r in p.decode_replay_game_events(wire)]==out,"Target bytes differ")
    index=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"flare";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire); (stage/"ordinals.private.json").write_bytes(index)
        stage.rename(output)
    return dict(target_build=98858,map_sha256=WELL_98858,route=route,source=src,controls=dict(sorted(witnesses.items())),
                admitted=len(rows),game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(index),
                target_hit_or_healing_proven=False,target_sync_records_derived=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","historical","stock","manifest","package","output"):cli.add_argument(n,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
