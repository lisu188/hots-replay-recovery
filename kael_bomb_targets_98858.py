"""Rebuild Living Bomb attempts on independently identified fixed or living hero targets."""
import argparse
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
from kael_points_98858 import BASELINE, CONTROLS, STOCK, catalog
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_inputs_98858 import SNAPSHOTS, emit
from sonya_spear_98785 import ROOT_98858, WELL_98858
from target_clicks_98858 import CONTROL_RECEIPT, map_binding
from unit_issues_98785 import (allowed, building_geometry, components, hero_geometry, identity,
                               lifetime_ends, pack, parse_objects, source_curve, terrain, town_lifetimes)


def physical(path, old):
    p=load_protocol(41810) if old else target_protocol()
    build=41810 if old else 98858
    own_link=572 if old else 387
    shift=18 if old else 22
    key=digest(path.read_bytes())
    pinned(path,635140 if old else CONTROLS[key],SOURCE if old else key)
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"wrong native build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    who={s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"Kaelthas" and s["m_control"]==2 and not s["m_observe"]}
    check(len(who)==(2 if old else 1) and all(heroes[n][1]=="HeroKaelthas" for n in who.values()),"wrong caster")
    teams={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    teams.update({11:0,12:1})
    states,owner=timeline(tr),OwnerHistory(tr)
    selections=defaultdict(set); links=defaultdict(set); reverse=defaultdict(set); peers=defaultdict(lambda:defaultdict(set))
    signatures=Counter(); bombs=[]; flag_counts=Counter(); rejected=Counter(); all_casts=0
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u,t,k=r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if k==28:
            if u in who:
                check(r["m_controlGroupId"]==10,"ambiguous selection")
                delta=r["m_delta"]
                selections[u]=set(remove_items(sorted(selections[u]),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
        if k==29 and u in who:raise ValueError("unmodeled control group")
        spell=k==27 and r.get("m_abil") and r["m_abil"]["m_abilLink"]==own_link
        if spell:all_casts+=1
        s=get_target(r)
        if not s:continue
        ident=identity(t,s["m_tag"],states,owner,shift)
        if not ident or tuple(s[n] for n in OWNER_FIELDS)!=ident[2]:
            if spell:rejected["target lifetime or owner"]+=1
            continue
        tag,name,pair=ident
        unit_link=s["m_snapshotUnitLink"]
        links[name].add(unit_link);reverse[unit_link].add(name)
        if old:peers[tag,t][u].add(tuple(s["m_snapshotPoint"][n] for n in "xyz"))
        if k!=27:continue
        if r.get("m_abil") and allowed(name) and s["m_targetUnitFlags"]==111 and s["m_timer"]==0:
            signatures[name,unit_link]+=1
        if not r.get("m_abil") or r["m_abil"]["m_abilLink"]!=own_link:continue
        check(u in who and r["m_abil"]==dict(m_abilLink=own_link,m_abilCmdIndex=0,m_abilCmdData=None) and
              r.get("m_unitGroup") is None and r.get("m_otherUnit") is None and r.get("m_vector") is None and
              r["m_sequence"] is not None and "TargetUnit" in r["m_data"] and encode_physical(p,r,prev)==frame and
              (old or native_encode([native_row(strip(r),prev,p)])==frame),"bad physical Living Bomb tuple")
        active=selections[u]
        caster=at(states.get(components(next(iter(active),0),shift),()),t)
        if len(active)!=1 or not caster or caster[0]>=t or caster[1:]!=("HeroKaelthas",who[u],True):
            rejected["caster selection or life"]+=1
            continue
        flag_counts[r["m_cmdFlags"]]+=1
        if old:bombs.append((i,strip(r),tag,name,pair,teams[who[u]],teams.get(pair[0])))
    exact={n:next(iter(ids)) for n,ids in links.items() if len(ids)==1 and reverse[next(iter(ids))]=={n}}
    check(sum(flag_counts.values())+sum(rejected.values())==all_casts,"unclassified Living Bomb issue")
    return p,tr,bombs,peers,exact,signatures,flag_counts, rejected


def generate(source,historical,stock,package,gate,curve,catalogs,clicks,snapshot_receipt,baseline,output,controls):
    check(not output.exists() and digest(baseline.read_bytes())==BASELINE and digest(clicks.read_bytes())==CONTROL_RECEIPT,
          "wrong baseline or click controls")
    catalog(historical,stock,package)
    root=ET.fromstring(pinned(stock,276044,STOCK))
    w=root.find("CAbilEffectTarget[@id='KaelthasLivingBomb']")
    check(w.find("Effect").get("value")=="KaelthasLivingBombInitialSet" and
          w.find("TargetFilters").get("value")=="-;Player,Ally,Missile,Item,Stasis,Dead,Hidden,Invulnerable","wrong filter")
    files=catalog_files(catalogs); m=files[LIBS+"/mapmechanicslib.galaxy"]
    map_binding(gate,package,m,curve,timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"]))
    with closing(MPQArchive(gate)) as g,closing(MPQArchive(package)) as a:
        check(read_member(g,"t3SyncHeightMap")==read_member(a,"t3SyncHeightMap"),"changed terrain")
        known={x.unit_type for x in parse_objects(read_member(a,"Objects")) if allowed(x.unit_type)}
        check(b"KaelthasLivingBomb" not in read_member(a,"MapScript.galaxy"),"adapted script names Living Bomb")
        for path in read_member(a,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                check(all(not item.get("id","").startswith("KaelthasLivingBomb")
                          for item in ET.fromstring(read_member(a,path))),"adapted catalog changes Living Bomb")
    p,tr,source_rows,peers,old_links,_,_,rejected=physical(source,True)
    fixed=building_geometry(source,41810,p,gate,m,tr,known)
    heroes,cutoff=hero_geometry(source,41810,p,gate,m,tr,source_curve(curve))
    ends=lifetime_ends(tr,fixed)
    town_lifetimes(fixed,tr,ends,cutoff)
    plane=terrain(gate)
    good,bad=Counter(),Counter()
    for witness in json.loads(clicks.read_bytes())["controls"]:
        good.update(witness["exact_ordinary_lives"]);bad.update(witness["different_ordinary_lives"])
    current=defaultdict(set); typed=Counter(); modes=Counter(); keys=set()
    for path in controls:
        key=digest(path.read_bytes());keys.add(key)
        _,_,_,_,links,observed,flags,_=physical(path,False)
        for n,v in links.items():current[n].add(v)
        typed.update(observed);modes.update(flags)
    check(keys==set(CONTROLS) and len(controls)==len(keys),"wrong native sample")
    check(digest(snapshot_receipt.read_bytes())==SNAPSHOTS,"wrong additional target snapshot controls")
    for n,item in json.loads(snapshot_receipt.read_bytes())["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):
            current[n].add(item["link"])
            typed[n,item["link"]]+=item["roles"]["explicit_flags111_timer0"]
    prev={x[0] for x in json.loads(baseline.read_bytes())}
    out={"fixed":[],"recorded":[]}; counts=defaultdict(Counter);excluded=Counter()
    for i,r,tag,name,own,from_team,to_team in source_rows:
        tick=r["_gameloop"];s=r["m_data"]["TargetUnit"];u=r["_userid"]["m_userId"]
        if not(0<tick<cutoff) or to_team is None or from_team==to_team or name not in old_links:
            excluded["target outside life/alliance model"]+=1;continue
        if tag in fixed:
            kind="fixed"
            n,xyz,owner=fixed[tag]
            if n!=name or owner!=own or tick>=ends.get(tag,cutoff+1):
                excluded["fixed identity or life"]+=1;continue
        elif tag in heroes:
            kind="recorded"
            n,owner,pred,obs=heroes[tag]
            life=at(pred,tick)
            if n!=name or owner!=own or not life or not life[1] or life[0]>=tick or life!=at(obs,tick) or not good[n] or bad[n]:
                excluded["missing native life witness"]+=1;continue
            xyz=tuple(s["m_snapshotPoint"][k] for k in "xyz")
            other={pos for user,values in peers[tag,tick].items() if user!=u for pos in values}
            if other and other!={xyz} or not(0<=xyz[0]<(plane.width-1)*4096 and 0<=xyz[1]<(plane.height-1)*4096) or plane.sample(*xyz[:2])!=(xyz[2],0):
                excluded["unconfirmed snapshot geometry"]+=1;continue
        else:
            excluded["target instance not reconstructed"]+=1;continue
        ids=current.get(name,set())
        if len(ids)!=1 or typed[name,next(iter(ids))]==0:
            excluded["unwitnessed typed target"]+=1;continue
        old=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=old_links[name],
                 **dict(zip(OWNER_FIELDS,own)),m_snapshotPoint=dict(zip("xyz",xyz)))
        if s!=old:excluded["source snapshot differs from model"]+=1;continue
        link,=ids
        flag={256:256,2097408:1048832}[r["m_cmdFlags"]]
        check(modes[flag]>0 and i not in prev,"ambiguous native flags / duplicate ordinal")
        target={**s,"m_tag":pack(*tag,22),"m_snapshotUnitLink":link}
        out[kind].append((i,{**r,"m_abil":{**r["m_abil"],"m_abilLink":387},"m_cmdFlags":flag,"m_data":{"TargetUnit":target},"m_vector":None}))
        counts[kind][name]+=1
    check(len(source_rows)+sum(rejected.values())==256 and sum(len(b) for b in out.values())+sum(excluded.values())==len(source_rows),
          "incomplete original accounting")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"candidate";stage.mkdir()
        parts={kind:emit(rows,stage/kind) for kind,rows in out.items()}
        stage.rename(output)
    return dict(build=98858,map_sha256=WELL_98858,original_casts=256,rejected_source=dict(rejected),
                eligible_source_casts=len(source_rows),parts=parts,types=dict(counts),
                excluded=dict(excluded),witnessed_living_bomb_flags=dict(modes),sync_records_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for opt in ("source","historical","stock","package","gate","curve","catalogs","clicks","snapshot_receipt","baseline","output"):cli.add_argument(opt,type=Path)
    cli.add_argument("controls",nargs="+",type=Path);cli.add_argument("--report",required=True,type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(generate(**args),indent=2)+"\n").encode())
