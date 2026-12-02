"""Translate recorded point-ability issues using ordinary unit births in physical 41810 and 98785 replays."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import ABATHUR, CATALOGS, stripped
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

CASES = {ABATHUR:971815,
         "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294,
         "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":1191738}
MAPS = {"377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1":2220850,
        "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79":2226033}
ROUTES = {"Abathur":("AbathurToxicNest","AbathurToxicNestInitialSet","ToxicNestCreateUnit","AbathurToxicNest"),
          "Nova":("NovaHoloDecoy","NovaHoloDecoyInitialSet","NovaHoloCloneCreateUnit","NovaHoloClone")}


def ability_data(historical, manifest, directory, package):
    heroes = {h["id"]:h for h in json.loads(pinned(historical,417280,HISTORICAL))}
    files = json.loads(pinned(manifest,5119,CATALOGS))
    ids = set()
    result = {}
    for hero,(ability,initial,creation,unit) in ROUTES.items():
        old, = [c for c in heroes[hero]["abilities"][hero] if c["id"]==ability]
        path, = [p for p in files if p.endswith("/"+hero.lower()+"data.xml")]
        spec = files[path][str(CURRENT)]
        root = ET.fromstring(pinned(directory/path,spec["bytes"],spec["sha256"]))
        a = root.find(f"CAbilEffectTarget[@id='{ability}']")
        set_effect = root.find(f"CEffectSet[@id='{initial}']")
        make = root.find(f"CEffectCreateUnit[@id='{creation}']")
        check(a.find("Effect").get("value")==initial and
              set_effect.find(f"EffectArray[@value='{creation}']") is not None and
              make.find("WhichLocation").get("Value")=="TargetPoint" and make.find("SpawnUnit").get("value")==unit,
              "Stock point ability no longer creates the identified unit")
        if hero=="Nova":
            ghost = root.find("CAbilEffectInstant[@id='NovaGhostProtocol']")
            check(ghost.find("Effect").get("value")=="NovaGhostProtocolSet" and
                  root.find(f"CEffectSet[@id='NovaGhostProtocolSet']/EffectArray[@value='{initial}']") is not None,
                  "Unexpected alternate instant route to a Nova clone")
        ids.update((ability,initial,creation,unit,"NovaGhostProtocol","NovaGhostProtocolSet"))
        result[hero] = dict(source_name=old["name"],ability=ability,initial=initial,creation=creation,
                            unit=unit,stock_sha256=spec["sha256"])
    key = digest(package.read_bytes())
    pinned(package,MAPS[key],key)
    with closing(MPQArchive(package)) as arc:
        for path in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                check(not any(n.get("id") in ids for n in ET.fromstring(read_member(arc,path))),
                      "Map changes an examined spawn or cast definition")
    return key,result


def scan(path,fingerprint,size,build):
    pinned(path,size,fingerprint)
    p = load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = head["m_version"]
        check((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or head["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Wrong replay build or data root")
        slots = p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        game,tracker = (arc.read_file(k) for k in ("replay.game.events","replay.tracker.events"))
    events = list(p.decode_replay_tracker_events(tracker))
    setup,heroes,_ = history(events)
    actors = {}
    for player,slot in enumerate(slots,1):
        hero = slot.get("m_hero",b"").decode()
        if slot["m_control"]==2 and not slot["m_observe"] and hero in ROUTES:
            uid = slot["m_userId"]
            check(uid not in actors and setup[uid][1]==player and heroes[player][1]=="Hero"+hero,"Ambiguous caster")
            actors[uid]=(player,hero)
    owners = dict(actors.values())
    births = defaultdict(list)
    offset = previous = 0
    for t in events:
        n,r = divmod(t["_bits"],8)
        check(n>0 and not r,"Invalid tracker boundary")
        player = t.get("m_controlPlayerId")
        if t["_eventid"]==1 and player in owners:
            kind = t["m_unitTypeName"].decode()
            if kind in (ROUTES[owners[player]][3],"NovaHoloCloneCloaked"):
                pos=(player,t["_gameloop"],t["m_x"],t["m_y"])
                check(encode_tracker_events([{**stripped(t),"_gameloop":t["_gameloop"]-previous}],p)
                      ==tracker[offset:offset+n],"Birth differs from physical tracker frame")
                births[pos].append(kind)
        offset += n
        previous = t["_gameloop"]
    check(offset==len(tracker),"Incomplete tracker scan")
    hits,casts = defaultdict(list),{}
    pwords = defaultdict(set)
    offset = previous = 0
    for ordinal,e in enumerate(p.decode_replay_game_events(game)):
        n,r=divmod(e["_bits"],8)
        check(n>0 and not r and offset+n<=len(game),"Invalid game boundary")
        uid=e["_userid"]["m_userId"]
        event,tick=e["_eventid"],e["_gameloop"]
        if uid in actors and event in (27,104):
            player,hero=actors[uid]
            point=e["m_target"] if event==104 else e["m_data"].get("TargetPoint")
            if point:
                pos=(player,tick,point["x"]//4096,point["y"]//4096)
                hits[pos].append(ordinal)
                if event==27 and e["m_abil"] is not None:
                    row=stripped(e)
                    signature=(row["m_abil"]["m_abilLink"],row["m_cmdFlags"])
                    wire=game[offset:offset+n]
                    check(encode_game_events([{**row,"_gameloop":tick-previous}],p)==wire,"Source issue frame differs")
                    if build==CURRENT:
                        check(native_encode([native_row(row,previous,p)])==wire,"Independent native issue frame differs")
                    simple=(e["m_abil"]["m_abilCmdIndex"]==0 and e["m_abil"]["m_abilCmdData"] is None and
                            e["m_otherUnit"] is None and e["m_unitGroup"] is None and e.get("m_vector") is None)
                    casts[ordinal]=(row,hero,pos,signature,simple)
                    if simple:
                        pwords[hero,signature[0]].add(signature[1])
        offset+=n
        previous=tick
    check(offset==len(game),"Incomplete game scan")
    anchors = defaultdict(Counter)
    labels = {}
    for i,(_,hero,pos,sig,simple) in casts.items():
        label = "no_same_cell_birth"
        if len(hits[pos])==1 and births[pos]==[ROUTES[hero][3]]:
            label = "ordinary_birth"
            if simple: anchors[hero][sig]+=1
        elif "NovaHoloCloneCloaked" in births[pos]: label="historical_cloaked_birth"
        elif births[pos]: label="ambiguous_birth"
        labels[i]=label
    return casts,labels,anchors,pwords


def generate(source,replays,historical,manifest,catalog_dir,package,output):
    check(not output.exists() and len(replays)==len(CASES),"Supply three current replays and a fresh output directory")
    map_hash,catalog=ability_data(historical,manifest,catalog_dir,package)
    witnesses=defaultdict(Counter)
    flags=defaultdict(set)
    reported=[]
    seen=set()
    for path in replays:
        h=digest(path.read_bytes())
        check(h not in seen and h in CASES,"Unexpected or repeated control")
        seen.add(h)
        casts,labels,anchors,words=scan(path,h,CASES[h],CURRENT)
        for hero,counts in anchors.items():
            witnesses[hero].update(counts)
        for key,values in words.items(): flags[key].update(values)
        for hero,counts in anchors.items():
            for (link,flag),n in counts.items():
                all_casts=[i for i,(_,name,_,sig,simple) in casts.items() if name==hero and sig==(link,flag) and simple]
                reported.append(dict(replay=h,bytes=CASES[h],hero=hero,link=link,flags=flag,
                                     ordinary_birth_matches=n,same_shape_issues=len(all_casts)))
    check(seen==CASES.keys() and set(witnesses)==ROUTES.keys(),"Incomplete controls")
    source_casts,labels,source_anchors,source_flags=scan(source,SOURCE,635140,41810)
    mappings={}
    for hero in ROUTES:
        (before,count),=source_anchors[hero].items()
        (after,references),=witnesses[hero].items()
        check(count>=2 and references>=2 and source_flags[hero,before[0]]=={before[1]} and
              flags[hero,after[0]]=={after[1]},"Different or ambiguous issue flags")
        mappings[hero]=(before,after)
    rows=[];ledger=[];status=Counter()
    for i,(row,hero,_,sig,simple) in source_casts.items():
        old,new=mappings[hero]
        if sig!=old or not simple: continue
        label=labels[i]
        if hero=="Nova" and label!="ordinary_birth":
            status["withheld_nova_"+label]+=1
            continue
        check(row["m_sequence"] is not None,"Missing source issue sequence")
        if hero=="Abathur" and label!="ordinary_birth":
            check(label=="no_same_cell_birth","Ambiguous source nest")
            status["nest_attempt_without_same_cell_birth"]+=1
        else: status[hero+"_ordinary_birth"]+=1
        rows.append({**row,"m_abil":{**row["m_abil"],"m_abilLink":new[0]},"m_cmdFlags":new[1],"m_vector":None})
        ledger.append([i,row["_gameloop"],27])
    target=target_protocol()
    data=encode_game_events(rows,target)
    native=[native_row(row,rows[j-1]["_gameloop"] if j else 0,target) for j,row in enumerate(rows)]
    check([stripped(r) for r in target.decode_replay_game_events(data)]==rows and native_encode(native)==data and
          [f.event for f in iter_game_events(data)]==native,"Independent target stream differs")
    indexes=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as temp:
        stage=Path(temp)/"casts";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(indexes)
        stage.rename(output)
    return dict(target_build=CURRENT,root_key=ROOT_KEY,source_sha256=SOURCE,map_sha256=map_hash,routes=catalog,
                controls=reported,mappings={h:dict(source_link=a[0],source_flags=a[1],target_link=b[0],target_flags=b[1])
                                            for h,(a,b) in mappings.items()},source_categories=dict(status),
                sparse_rows=len(rows),game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(indexes),ledger_sha256=digest(indexes),
                conditional_on=["same target ability indices and input options on the selected custom map",
                                "event translation does not simulate cast acceptance, cloak or the resulting unit"],
                synthesized_issuers=0,verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","historical","manifest","catalog_dir","package","output"):cli.add_argument(name,type=Path)
    cli.add_argument("--replays",nargs=3,type=Path,required=True)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
