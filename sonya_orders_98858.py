"""Reconstruct selected Sonya's Ancient Spear, Whirlwind and Whirlwind Cancel game inputs."""

import argparse
from collections import Counter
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
from sonya_spear_98785 import CATALOG, HISTORICAL, ROOT_98858, WELL_98858, catalog, normalize, scan, verify_frame

NATIVE = "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892"
W = "BarbarianWhirlwind"


def whirlwind_catalog(historical, stock, package):
    roster=json.loads(pinned(historical,417280,HISTORICAL))
    hero,=(r for r in roster if r["id"]=="Barbarian")
    e,=(r for r in hero["abilities"]["Barbarian"] if r["id"]==W)
    check(e["shortcut"]=="E" and "over 3 seconds" in e["description"] and e["cooldown"]==4,
          "Different source Whirlwind")
    root=ET.fromstring(pinned(stock,157999,CATALOG))
    unit=root.find("CUnit[@id='HeroBarbarian']")
    cards=unit.findall("CardLayouts/LayoutButtons[@Slot='Ability3']")
    check({n.get("AbilCmd") for n in cards}=={W+",Execute",W+"Cancel,Execute"}, "Different slot E")
    start=root.find(f"CAbilEffectInstant[@id='{W}']")
    cancel=root.find(f"CAbilEffectInstant[@id='{W}Cancel']")
    persistent=root.find(f"CEffectCreatePersistent[@id='{W}CreatePersistent']")
    remove=root.find(f"CEffectDestroyPersistent[@id='{W}DestroyPersistent']")
    check(start.find("Effect").get("value")==persistent.get("id") and
          start.find("CmdButtonArray[@index='Execute']").get("Requirements") is None and
          start.find("Cost/Cooldown").get("TimeUse")=="5" and
          cancel.find("Effect").get("value")==remove.get("id") and
          cancel.find("CmdButtonArray[@index='Execute']").get("Requirements")==W+"Active" and
          cancel.find("ParentAbil").get("value")==W and remove.find("Effect").get("value")==persistent.get("id")
          and remove.find("Count").get("value")=="1" and persistent.find("PeriodCount").get("value")=="6" and
          persistent.find("PeriodicPeriodArray").get("value")=="0.5", "Different start/cancel or duration")
    check(root.find(f"CRequirement[@id='{W}Active']/NodeArray[@index='Show']").get("Link")==
          "CountBehaviorBarbarianWhirlwindChannelCompleteOnlyTechTreeCheat", "Cancel lacks its active-channel gate")
    for name in ("BarbarianFuriousBlow","BarbarianShatteredGround"):
        talent=root.find(f"CTalent[@id='{name}']")
        check(talent is not None and talent.find("Active") is None,"Different opening current talent")
    protected={"HeroBarbarian",W,W+"Cancel",W+"CreatePersistent",W+"DestroyPersistent",W+"Active"}
    with closing(MPQArchive(package)) as arc:
        for n in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if n.lower().startswith("base.stormdata\\gamedata\\") and n.lower().endswith(".xml"):
                check(not any(e.get("id") in protected for e in ET.fromstring(read_member(arc,n))),
                      "Candidate overrides Whirlwind binding")
        check(W.encode() not in read_member(arc,"MapScript.galaxy"),"Candidate script names Whirlwind")


def spin_case(path, build):
    p=load_protocol(41810) if build==41810 else target_protocol()
    start,cancel,flags=(183,182,0x100100) if build==41810 else (260,259,0x80100)
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup,heroes,_=history(tr)
    uid,=(u for u,(_,pl) in setup.items() if heroes.get(pl,(None,None))[1]=="HeroBarbarian")
    player=setup[uid][1]
    slot,=(s for s in slots if s.get("m_userId")==uid)
    check((slot["m_hero"],slot["m_control"],slot["m_observe"])==(b"Barbarian",2,0),"Non-primary Sonya")
    gains=[]
    for r in tr:
        if r.get("m_eventName")==b"TalentChosen" and any(v["m_key"]==b"PlayerID" and v["m_value"]==player for v in r["m_intData"]):
            name,=(s["m_value"].decode() for s in r["m_stringData"] if s["m_key"]==b"PurchaseName")
            gains.append((r["_gameloop"],name))
    check(len(gains)==7 and [n for _,n in gains[:2]]==(["BarbarianMasteryWarPaint","GenericTalentMercenaryLord"]
          if build==41810 else ["BarbarianFuriousBlow","BarbarianShatteredGround"]),"Opening talents differ")
    changes=timeline(tr)
    rows=[]; active=set(); delta=Counter(); before_tier_two=Counter()
    offsets=[]; first=None; last=None; previous=offset=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        tick=r["_gameloop"]; kind=r["_eventid"]; user=r["_userid"]["m_userId"]
        n,rem=divmod(r["_bits"],8)
        check(n>0 and not rem,"Invalid game boundary")
        frame=raw[offset:offset+n]
        if user==uid and kind==29:
            raise ValueError("Unresolved selection-bank action")
        if user==uid and kind==28:
            d=r["m_delta"]
            check(r["m_controlGroupId"]==10,"Different selection bank")
            active=set(remove_items(sorted(active),d["m_removeMask"]))|set(d["m_addUnitTags"])
            verify_frame(p,encode_game_events,r,previous,frame)
        if kind==27 and r["m_abil"] and r["m_abil"]["m_abilLink"] in (start,cancel):
            code=r["m_abil"]["m_abilLink"]
            check(user==uid and len(active)==1 and r["m_cmdFlags"]==flags and
                  r["m_abil"]==dict(m_abilLink=code,m_abilCmdIndex=0,m_abilCmdData=None) and
                  r["m_data"]=={"None":None} and r["m_sequence"] is not None and
                  all(r.get(k) is None for k in ("m_unitGroup","m_vector","m_otherUnit")),
                  "Unexpected owner, selection, ability signature or sidecar")
            tag,=active
            state=at(changes[divmod(tag,1<<(18 if build==41810 else 22))],tick)
            check(state and state[0]<tick and state[1:]==("HeroBarbarian",player,True),"Caster is not live selected Sonya")
            verify_frame(p,encode_game_events,r,previous,frame)
            if build==98858:
                check(native_encode([native_row(normalize(r),previous,p)])==frame,"Independent current frame differs")
            if code==start:
                last=tick
                first=tick if first is None else first
            else:
                check(last is not None and 0<tick-last<=48,"Cancel lies outside the three-second window")
                offsets.append(tick-last)
            delta[code]+=1
            if tick < gains[1][0]:
                before_tier_two[code]+=1
            if build==41810:
                rows.append((i,normalize(r)))
        previous,offset=tick,offset+n
    check(offset==len(raw) and before_tier_two[start]>0 and (build!=41810 or before_tier_two[cancel]>0),
          "Opening ability evidence or stream boundary differs")
    return rows,dict(issues=dict(sorted(delta.items())), opening_before_tier_two=dict(before_tier_two),
                     first_start=first, cancel_delays_loops=offsets)


def generate(source, control, historical, stock, package, output):
    check(not output.exists(),"Use a fresh destination")
    catalog(historical,stock,package,98858)
    whirlwind_catalog(historical,stock,package)
    s, spear=scan((source,41810,635140,SOURCE))
    c,_=scan((control,98858,1246978,NATIVE))
    check(s["primary_point_issues"]=={"spear_pre":16,"spear_post":42} and c["primary_point_issues"]==
          {"spear_pre":21,"spear_post":39,"leap_post":7} and c["different_users_with_common_point_order"]>=2,
          "Different Spear/heroic gates")
    spin,src=spin_case(source,41810)
    _,dst=spin_case(control,98858)
    check(src["issues"]=={182:8,183:51} and dst["issues"]=={259:10,260:72},"Different Whirlwind cohort")
    p=target_protocol(); ledger=[]; projected=[]
    mapping={148:(258,0x100100),182:(259,0x80100),183:(260,0x80100)}
    for ordinal,row in sorted(spear+spin):
        code,flags=mapping[row["m_abil"]["m_abilLink"]]
        projected.append({**row,"m_abil":{**row["m_abil"],"m_abilLink":code},"m_cmdFlags":flags,"m_vector":None})
        ledger.append([ordinal,row["_gameloop"],27])
    check(len(set(i for i,_,_ in ledger))==len(ledger)==117,"Duplicate ordinals")
    wire=encode_game_events(projected,p)
    frames=[native_row(row,projected[i-1]["_gameloop"] if i else 0,p) for i,row in enumerate(projected)]
    check(native_encode(frames)==wire and [f.event for f in iter_game_events(wire)]==frames
          and [normalize(r) for r in p.decode_replay_game_events(wire)]==projected,"Target stream differs")
    index=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"orders";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        stage.rename(output)
    return dict(build=98858,root=ROOT_98858,map_sha256=WELL_98858,source=SOURCE,control=NATIVE,
                spear_source=s,spear_control=c,spin_source=src,spin_control=dst,admitted=len(ledger),
                overlaps_within_branch=0,game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(index),
                whirlwinds_or_hits_succeeded_verified=False,target_sync_records_derived=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","control","historical","stock","package","output"):cli.add_argument(n,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
