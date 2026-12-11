"""Reconstruct selected historical Brightwing W/E/Z issues, including Pixie Dust's empty-target branch."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from click_controls_98858 import LIBS, catalog_files
from command_authored_xy import get_target
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from hero_camera_lifetimes import timers
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_inputs_98858 import emit
from sonya_spear_98785 import HISTORICAL, ROOT_98858, WELL_98858
from target_clicks_98858 import CONTROL_RECEIPT, map_binding
from unit_issues_98785 import hero_geometry, identity, pack, source_curve, terrain


OLD_REF="036e05a19255d42930ee561b3bfd07234d8d6e15fb87dd893798ff64d252acce"
PATCH={
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd":1306615,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c":943736,
}
TYRANDE="d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c"
SONYA="efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892"
EXTRA="3ec592fb06025806317569f85a95c968d3ef5dd93c544746a667c1477e2e8227"
SUPPLEMENT="20c9e6668e8fcb350a925481a43de750065de2fc132354d72948c209d9b340c7"
BASE="9fee20c985682033898b8ac392e7ab98a3460d976093414432988bd592468430"
IDS={41810:{125:"Z",126:"E",410:"W"},98858:{269:"Z",270:"E",186:"W"}}
TO={v:k for k,v in IDS[98858].items()}


def catalog(historical,stock,package):
    old=json.loads(pinned(historical,417280,HISTORICAL))
    hero,=[x for x in old if x["id"]=="FaerieDragon"]
    card={a["shortcut"]:a for a in hero["abilities"]["FaerieDragon"] if a.get("shortcut") in ("E","W","Z")}
    check(card["E"]["id"]=="FaerieDragonPixieDust" and card["W"]["id"]=="FaerieDragonPolymorph" and
          card["Z"]["id"]=="FaerieDragonPhaseShiftFlight" and "teleport to an allied Hero" in card["Z"]["description"],"historical card")
    xml=ET.fromstring(pinned(stock,218336,"0331a785983525abcbd58d95159ce4b12d8652c8a7294967e1231b30f5053064"))
    unit=xml.find("CUnit[@id='HeroFaerieDragon']")
    for role,ability,slot in (("Z","BrightwingPhaseShift","Mount"),("E","FaerieDragonPixieDust","Ability3"),("W","FaerieDragonPolymorph","Ability2")):
        check(unit.find(f"CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{ability},Execute']") is not None,"changed caster card")
        flags=xml.find(f"CAbilEffectTarget[@id='{ability}']/TargetFilters").get("value")
        check((role!="W" or "Player,Ally,Neutral,Structure" in flags) and
              (role!="Z" or flags.startswith("Heroic;Self,Player,Enemy")) and
              (role!="E" or flags.startswith("-;Neutral,Enemy,Structure") and "Self" not in flags),"wrong spell filters")
    abilities=[e.get("id") for e in xml if e.tag.startswith("CAbil")]
    check(abilities[5:8]==["BrightwingPhaseShift","FaerieDragonPixieDust","FaerieDragonArcaneFlare"],"changed catalog ordering")
    pinned(package,2240899,WELL_98858)
    with closing(MPQArchive(package)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                check(not any(any(x in e.get("id","") for x in ("Polymorph","PixieDust","BrightwingPhaseShift","PhaseShiftFlight","HeroFaerieDragon"))
                              for e in ET.fromstring(read_member(arc,path))),"adapted map changes support route")


def analyze(path):
    key=digest(path.read_bytes());old=key in (SOURCE,OLD_REF);build=41810 if old else 98858
    sizes={SOURCE:635140,OLD_REF:725485,TYRANDE:933681,SONYA:1246978,**PATCH};pinned(path,sizes[key],key)
    p=load_protocol(41810) if old else target_protocol(); shift=18 if old else 22
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"wrong native build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    casters={s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"FaerieDragon" and s["m_control"]==2 and not s["m_observe"]}
    check(len(casters)==(0 if key in (TYRANDE,SONYA) else 1) and all(heroes[n][1]=="HeroFaerieDragon" for n in casters.values()),"wrong player")
    team={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_control"]==2}
    tiers={u:[r["_gameloop"] for r in tr if r.get("m_eventName")==b"TalentChosen" and any(v["m_key"]==b"PlayerID" and v["m_value"]==owner for v in r["m_intData"])][3] for u,owner in casters.items()}
    states,ownerhist=timeline(tr),OwnerHistory(tr)
    selected=set();rows=[];counts=Counter();early=Counter();miss=Counter(); ids=defaultdict(set); typed=Counter()
    peer=defaultdict(lambda:defaultdict(set))
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u,t,k=r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if u in casters and k==29:raise ValueError("unmodeled control group")
        if u in casters and k==28:
            check(r["m_controlGroupId"]==10,"ambiguous selection")
            d=r["m_delta"];selected=set(remove_items(sorted(selected),d["m_removeMask"]))|set(d["m_addUnitTags"])
        s=get_target(r)
        obj=identity(t,s["m_tag"],states,ownerhist,shift) if s else None
        if obj and tuple(s[n] for n in OWNER_FIELDS)==obj[2]:
            tag,name,owners=obj
            ids[name].add(s["m_snapshotUnitLink"])
            if key==SOURCE:peer[tag,t][u].add(tuple(s["m_snapshotPoint"][n] for n in "xyz"))
            if k==27 and r.get("m_abil") and (s["m_timer"],s["m_targetUnitFlags"])==(0,111):
                typed[name,s["m_snapshotUnitLink"]]+=1
        else:obj=None
        if u not in casters or k!=27 or not r.get("m_abil") or r["m_abil"]["m_abilLink"] not in IDS[build]:continue
        link=r["m_abil"]["m_abilLink"]; role=IDS[build][link];form,=r["m_data"]
        check(r["m_abil"]==dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None) and
              not any(r.get(n) is not None for n in ("m_unitGroup","m_vector","m_otherUnit")) and r["m_sequence"] is not None and
              encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)])==frame),"unfamiliar command tuple")
        own=casters[u]; life=at(states.get(divmod(next(iter(selected),0),1<<shift),()),t)
        if len(selected)!=1 or not life or life[0]>=t or life[1:]!=("HeroFaerieDragon",own,True):
            miss[role+"/caster"]+=1; continue
        if form=="TargetUnit":
            if not obj:
                miss[role+"/target"]+=1;continue
            tag,name,owners=obj; target=owners[0]
            relation="self" if own==target else "ally" if team.get(target)==team[own] else "enemy"
            target_class="hero" if name.startswith("Hero") else "other"
        else:
            relation=target_class="-"
        counts[role,form,r["m_cmdFlags"]]+=1
        if t<tiers[u]:early[role,form,relation,target_class]+=1
        if key==SOURCE:rows.append((i,role,strip(r),obj,relation))
    return p,tr,rows,peer,ids,typed,counts,early,miss


def run(source,old_ref,stock,historical,package,gate,curve,catalogs,clicks,extra,typed_control,baseline,output,tyrande,sonya,controls):
    catalog(historical,stock,package)
    check(digest(clicks.read_bytes())==CONTROL_RECEIPT and digest(extra.read_bytes())==EXTRA and
          digest(typed_control.read_bytes())==SUPPLEMENT and digest(baseline.read_bytes())==BASE,"wrong prior evidence")
    files=catalog_files(catalogs); m=files[LIBS+"/mapmechanicslib.galaxy"]
    map_binding(gate,package,m,curve,timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"]))
    check(digest(old_ref.read_bytes())==OLD_REF and digest(tyrande.read_bytes())==TYRANDE and digest(sonya.read_bytes())==SONYA and
          {digest(c.read_bytes()) for c in controls}==set(PATCH) and len(controls)==2 and digest(source.read_bytes())==SOURCE,"wrong controls")
    p,tr,rows,peers,old_links,_,_,early,miss=analyze(source)
    prior=analyze(old_ref)
    check(prior[7]["E","TargetUnit","self","hero"]>0 and early["W","TargetUnit","enemy","hero"]>0 and
          early["Z","TargetUnit","ally","hero"]>0 and early["E","TargetUnit","ally","hero"]>0,"historical target behavior")
    current=defaultdict(set);typed=Counter(); forms=Counter();native={}
    for f in [tyrande,sonya,*controls]:
        _,_,_,_,links,shots,counts,start,_=analyze(f)
        for n,v in links.items():current[n].update(v)
        typed.update(shots);forms.update(counts)
        if f in controls:
            check(start["W","TargetUnit","enemy","hero"]>0 and start["Z","TargetUnit","ally","hero"]>0 and
                  start["E","TargetUnit","ally","hero"]>0,"native pre-heroic roles")
            native[digest(f.read_bytes())]={f"{r}/{shape}/{flag}":n for (r,shape,flag),n in sorted(counts.items())}
    for n,item in json.loads(typed_control.read_bytes())["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):
            current[n].add(item["link"]);typed[n,item["link"]]+=item["roles"]["explicit_flags111_timer0"]
    good,bad=Counter(),Counter()
    for item in [*json.loads(clicks.read_bytes())["controls"],json.loads(extra.read_bytes())["control"]]:
        good.update(item["exact_ordinary_lives"]);bad.update(item["different_ordinary_lives"])
    lives,end=hero_geometry(source,41810,p,gate,m,tr,source_curve(curve)); plane=terrain(gate)
    prev={x[0] for x in json.loads(baseline.read_bytes())}
    selected=[];kept=Counter();excluded=Counter(miss)
    for i,role,r,obj,relation in rows:
        t=r["_gameloop"]; form,=r["m_data"]
        flag={256:256,524544:262400}[r["m_cmdFlags"]]
        check(forms[role,form,flag]>0,"missing exact current spell, target and flag")
        payload=r["m_data"]
        if form=="None":
            check(role=="E" and r["m_cmdFlags"]==524544 and obj is None,"different empty target")
        else:
            tag,name,pair=obj;s=payload["TargetUnit"];u=r["_userid"]["m_userId"]
            if tag not in lives or not good[name] or bad[name] or t>=end:
                excluded[role+"/no target-life witness"]+=1;continue
            ty,owners,pred,obs=lives[tag];life=at(pred,t)
            if name!=ty or owners!=pair or not life or not life[1] or life[0]>=t or life!=at(obs,t):
                excluded[role+"/lifetime"]+=1;continue
            check(relation==("enemy" if role=="W" else "ally"),"target fails faction filter")
            xyz=tuple(s["m_snapshotPoint"][n] for n in "xyz")
            other={pos for who,positions in peers[tag,t].items() if who!=u for pos in positions}
            if (other and other!={xyz}) or not (0<=xyz[0]<(plane.width-1)*4096 and 0<=xyz[1]<(plane.height-1)*4096) or plane.sample(*xyz[:2])!=(xyz[2],0):
                excluded[role+"/snapshot geometry"]+=1;continue
            if len(current[name])!=1 or len(old_links[name])!=1 or typed[name,next(iter(current[name]))]==0:
                excluded[role+"/type link"]+=1;continue
            check(s==dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=next(iter(old_links[name])),
                  **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz))),"different underlying source snapshot")
            payload={"TargetUnit":{**s,"m_tag":pack(*tag,22),"m_snapshotUnitLink":next(iter(current[name]))}}
        check(i not in prev,"overlaps existing input")
        selected.append((i,{**r,"m_abil":{**r["m_abil"],"m_abilLink":TO[role]},"m_cmdFlags":flag,"m_data":payload,"m_vector":None}))
        kept[role+"/"+form]+=1
    check(sum(kept.values())+sum(excluded.values())==68 and len(prev)==22238 and not output.exists(),"coverage or destination")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"; result=emit(selected,stage);stage.rename(output)
    return dict(result,kept=dict(kept),excluded=dict(excluded),native_shapes=native,
                historical_preheroic_self_targets_on_E=prior[7]["E","TargetUnit","self","hero"],baseline_rows=len(prev),
                source_timeline_only=True,asserts_empty_target_reached_self=False,added_sync_records=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","old_ref","stock","historical","package","gate","curve","catalogs","clicks","extra","typed_control","baseline","output","report","tyrande","sonya"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(run(**args),indent=2)+"\n").encode())
