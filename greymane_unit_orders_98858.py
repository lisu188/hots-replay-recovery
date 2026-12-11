"""Rebuild Darkflight and Go for the Throat command attempts with identified targets."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from brightwing_support_98858 import EXTRA,SONYA,SUPPLEMENT,TYRANDE
from click_controls_98858 import LIBS,catalog_files
from command_authored_xy import get_target
from command_snapshot_owners import OWNER_FIELDS,OwnerHistory
from greymane_orders_98858 import catalog
from hero_camera_lifetimes import timers
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE,check,digest,native_row,pinned
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical,iter_frames
from slam_inputs_98858 import emit
from sonya_spear_98785 import ROOT_98858,WELL_98858
from target_clicks_98858 import CONTROL_RECEIPT,map_binding
from unit_issues_98785 import (allowed,building_geometry,hero_geometry,identity,lifetime_ends,pack,
                              parse_objects,source_curve,terrain,town_lifetimes)

BASE="e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"
CONTROLS={
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a":1510004,
    "ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36":907876,
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e":1273855,
    TYRANDE:933681,SONYA:1246978,
}
LABELS={551:"Darkflight",555:"GoForTheThroat",354:"Darkflight",357:"GoForTheThroat"}
TARGET={551:354,555:357}


def physical(path):
    key=digest(path.read_bytes());old=key==SOURCE;w=18 if old else 22
    pinned(path,635140 if old else CONTROLS[key],key)
    p=load_protocol(41810) if old else target_protocol();build=41810 if old else 98858
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"wrong native build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    players={s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"Greymane" and s["m_control"]==2 and not s["m_observe"]}
    check(len(players)==(2 if old else 0 if key in (TYRANDE,SONYA) else 1) and all(heroes[v][1]=="HeroGreymane" for v in players.values()),"caster roster")
    teams={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    teams.update({11:0,12:1})
    picks={}
    for u,v in players.items():
        picks[u]=[(r["_gameloop"],next(a["m_value"] for a in r["m_stringData"] if a["m_key"]==b"PurchaseName"))
            for r in tr if r.get("m_eventName")==b"TalentChosen" and any(a["m_key"]==b"PlayerID" and a["m_value"]==v for a in r["m_intData"])][3]
    states=timeline(tr);own=OwnerHistory(tr);selection=defaultdict(set)
    peer=defaultdict(lambda:defaultdict(set));links=defaultdict(set);typed=Counter()
    modes=Counter();early=Counter();skip=Counter();rows=[]
    spell_ids=TARGET.keys() if old else TARGET.values()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        t,u,k=r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        if u in players and k==29:raise ValueError("unmodeled control group")
        if u in players and k==28:
            d=r["m_delta"];check(r["m_controlGroupId"]==10,"ambiguous selection")
            selection[u]=set(remove_items(sorted(selection[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        s=get_target(r); obj=identity(t,s["m_tag"],states,own,w) if s else None
        if obj and tuple(s[f] for f in OWNER_FIELDS)==obj[2]:
            tag,name,owners=obj;lid=s["m_snapshotUnitLink"];links[name].add(lid)
            if old:peer[tag,t][u].add(tuple(s["m_snapshotPoint"][n] for n in "xyz"))
            if k==27 and r.get("m_abil") and (s["m_targetUnitFlags"],s["m_timer"])==(111,0):typed[name,lid]+=1
        else:obj=None
        if k!=27 or not r.get("m_abil") or r["m_abil"]["m_abilLink"] not in spell_ids:continue
        n=r["m_abil"]["m_abilLink"];role=LABELS[n]
        check(u in players and list(r["m_data"])==["TargetUnit"] and r["m_abil"]==dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)
              and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")) and r["m_sequence"] is not None
              and encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)])==frame),"unfamiliar ability tuple")
        pick_time,pick=picks[u]
        if role=="GoForTheThroat":
            check(pick==b"GreymaneHeroicAbilityGoForTheThroat" and t>pick_time,"wrong heroic selection")
        caster=at(states.get(divmod(next(iter(selection[u]),0),1<<w),()),t)
        if len(selection[u])!=1 or not caster or caster[0]>=t or caster[1:]!=("HeroGreymane",players[u],True):
            skip[role+"/issuer life"]+=1;continue
        if not obj:
            skip[role+"/target life"]+=1;continue
        tag,name,pair=obj
        if teams.get(pair[0]) is None or teams[pair[0]]==teams[players[u]] or role=="GoForTheThroat" and not name.startswith("Hero"):
            skip[role+"/target faction or type"]+=1;continue
        if (s["m_targetUnitFlags"],s["m_timer"])!=(111,0):
            skip[role+"/snapshot flags"]+=1;continue
        if t<pick_time:early[role]+=1
        modes[role,r["m_cmdFlags"]]+=1
        if old:rows.append((i,strip(r),obj))
    return p,tr,peer,links,typed,modes,early,skip,rows


def run(source,historical,stock,package,gate,curve,catalogs,clicks,extra,typed_control,baseline,output,controls):
    catalog(historical,stock,package)
    old_hero=next(h for h in json.loads(historical.read_bytes()) if h["id"]=="Greymane")
    old_card={a["id"]:a for a in old_hero["abilities"]["Greymane"]}
    check(old_card["GreymaneGoForTheThroat"]["shortcut"]=="R" and old_card["GreymaneDarkflight"]["shortcut"]=="E","historical card")
    xml=ET.fromstring(stock.read_bytes())
    abils=[e for e in xml if e.tag.startswith("CAbil")]
    check([e.get("id") for e in abils[5:8]]==["GreymaneCursedBullet","GreymaneGoForTheThroat","GreymaneGoForTheThroatCDHolder"]
          and abils[6].find("CmdButtonArray[@index='Execute']").get("Requirements")=="Ultimate1Unlocked"
          and abils[7].find("CmdButtonArray[@index='Execute']") is None
          and xml.find("CUnit[@id='HeroGreymane']/CardLayouts/LayoutButtons[@Slot='Heroic'][@AbilCmd='GreymaneGoForTheThroat,Execute']") is not None,
          "heroic command declaration")
    check(abils[3].find("TargetFilters").get("value")=="-;Player,Ally,Neutral,Missile,Item,Stasis,Dead,Hidden,Invulnerable"
          and abils[6].find("TargetFilters").get("value")=="Heroic;Self,Player,Ally,Neutral,Structure,Missile,Stasis,Dead,Hidden,Invulnerable","wrong filters")
    with closing(MPQArchive(gate)) as g,closing(MPQArchive(package)) as a:
        check(read_member(g,"t3SyncHeightMap")==read_member(a,"t3SyncHeightMap"),"terrain differs")
        names={v.unit_type for v in parse_objects(read_member(a,"Objects")) if allowed(v.unit_type)}
        local=[]
        for path in read_member(a,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                local.extend(e for e in ET.fromstring(read_member(a,path)) if e.tag.startswith("CAbil") and e.get("id") in
                             ("GreymaneGoForTheThroat","GreymaneFreeGoForTheThroat","GreymaneGoForTheThroatCDHolder"))
        check(all(all(n.tag=="Cost" for n in e) for e in local),"map changes heroic targeting")
        check(b"GreymaneGoForTheThroat" not in read_member(a,"MapScript.galaxy"),"script changes heroic")
    files=catalog_files(catalogs); m=files[LIBS+"/mapmechanicslib.galaxy"]
    map_binding(gate,package,m,curve,timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"]))
    check(digest(clicks.read_bytes())==CONTROL_RECEIPT and digest(extra.read_bytes())==EXTRA and digest(typed_control.read_bytes())==SUPPLEMENT,
          "wrong target-life receipts")
    good,bad=Counter(),Counter()
    for item in [*json.loads(clicks.read_bytes())["controls"],json.loads(extra.read_bytes())["control"]]:
        good.update(item["exact_ordinary_lives"]);bad.update(item["different_ordinary_lives"])
    p,tr,peers,old_links,_,_,early,miss,rows=physical(source)
    fixed=building_geometry(source,41810,p,gate,m,tr,names);heroes,cutoff=hero_geometry(source,41810,p,gate,m,tr,source_curve(curve))
    ends=lifetime_ends(tr,fixed);town_lifetimes(fixed,tr,ends,cutoff);plane=terrain(gate)
    typed=Counter();modes=Counter();links=defaultdict(set);evidence={}
    check({digest(f.read_bytes()) for f in controls}==set(CONTROLS) and len(controls)==len(CONTROLS),"wrong controls")
    for f in controls:
        _,_,_,ids,seen,forms,before,_,_=physical(f)
        for name,val in ids.items():links[name].update(val)
        typed.update(seen);modes.update(forms)
        evidence[digest(f.read_bytes())]=dict(forms={f"{role}/{flag}":v for (role,flag),v in forms.items()},preheroic=dict(before))
    for name,item in json.loads(typed_control.read_bytes())["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):
            links[name].add(item["link"]);typed[name,item["link"]]+=item["roles"]["explicit_flags111_timer0"]
    check(early["Darkflight"]>0 and sum(x["preheroic"].get("Darkflight",0)>0 for x in evidence.values())==3,"missing pre-heroic physical witness")
    prev={x[0] for x in json.loads(pinned(baseline,368371,BASE))};selected=[];kept=Counter();excluded=Counter(miss)
    for i,r,(tag,name,pair) in rows:
        t,u=r["_gameloop"],r["_userid"]["m_userId"];n=r["m_abil"]["m_abilLink"];role=LABELS[n]
        flag={256:256,2097408:1048832}[r["m_cmdFlags"]];s=r["m_data"]["TargetUnit"]
        if not modes[role,flag]:excluded[role+"/unwitnessed flag combination"]+=1;continue
        if t>=cutoff:excluded[role+"/target horizon"]+=1;continue
        if tag in fixed:
            ty,xyz,owner=fixed[tag]
            if ty!=name or owner!=pair or t>=ends.get(tag,cutoff+1):
                excluded[role+"/fixed target lifetime"]+=1;continue
            kind="fixed"
        elif tag in heroes:
            ty,owner,pred,obs=heroes[tag]; life=at(pred,t)
            if ty!=name or owner!=pair or not good[name] or bad[name] or not life or not life[1] or life[0]>=t or life!=at(obs,t):
                excluded[role+"/hero lifetime witness"]+=1;continue
            xyz=tuple(s["m_snapshotPoint"][j] for j in "xyz")
            other={pos for who,positions in peers[tag,t].items() if who!=u for pos in positions}
            if (other and other!={xyz}) or not (0<=xyz[0]<(plane.width-1)*4096 and 0<=xyz[1]<(plane.height-1)*4096) or plane.sample(*xyz[:2])!=(xyz[2],0):
                excluded[role+"/snapshot geometry"]+=1;continue
            kind="recorded"
        else:excluded[role+"/unmodeled target instance"]+=1;continue
        if len(old_links[name])!=1 or len(links[name])!=1 or not typed[name,next(iter(links[name]))]:
            excluded[role+"/target type link"]+=1;continue
        expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=next(iter(old_links[name])),
                      **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz)))
        if s!=expected:excluded[role+"/source snapshot"]+=1;continue
        check(i not in prev,"overlap with earlier rows")
        selected.append((i,{**r,"m_abil":{**r["m_abil"],"m_abilLink":TARGET[n]},"m_cmdFlags":flag,"m_vector":None,
                            "m_data":{"TargetUnit":{**s,"m_snapshotUnitLink":next(iter(links[name])),"m_tag":pack(*tag,22)}}}))
        kept[role+"/"+kind+"/"+name]+=1
    check(sum(kept.values())+sum(excluded.values())==80 and len(prev)==22368 and not output.exists(),"coverage or destination")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs";result=emit(selected,stage);stage.rename(output)
    return dict(result,build=98858,map_sha256=WELL_98858,original=80,kept=dict(kept),excluded=dict(excluded),
                native=evidence,baseline_sha256=BASE,source_only_mobile_coordinates=True,sync_added=0)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","historical","stock","package","gate","curve","catalogs","clicks","extra","typed_control","baseline","output","report"):cli.add_argument(k,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(run(**args),indent=2)+"\n").encode())
