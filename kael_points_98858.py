"""Migrate Kael'thas's two basic point orders and check current native controls."""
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
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from sonya_spear_98785 import HISTORICAL, ROOT_98858, WELL_98858

CONTROLS = {
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892":1246978,
    "dfd8454ed84aca3bd176097e0b84a003babf4676d59428762aee87cb2c920d1f":868842,
    "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a":1498480,
}
Q,E,W,R = ("Kaelthas"+n for n in ("Flamestrike","GravityLapse","LivingBomb","Phoenix"))
STOCK = "39cf6954288e32edd73dfed13f82e45ab5f944a54f9f3fa9adaf2aacc7ffc13b"
BASELINE = "e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"


def catalog(historical, stock, adapted):
    roster = json.loads(pinned(historical,417280,HISTORICAL))
    hero, = (r for r in roster if r["id"]=="Kaelthas")
    old = {a["id"]:a for a in hero["abilities"]["Kaelthas"]}
    check([old[x]["shortcut"] for x in (Q,E,W,R)]==list("QEWR") and
          "After 1 second" in old[Q]["description"] and "damage in an area" in old[Q]["description"] and
          "Stun the first enemy hit" in old[E]["description"] and "damage" not in old[E]["description"].lower(),
          "different original card or delayed damage signature")
    file = ET.fromstring(pinned(stock,276044,STOCK))
    abilities=[n for n in file if n.tag.startswith("CAbil")]
    check([n.get("id") for n in abilities[3:7]]==[Q,E,W,R] and all(n.tag=="CAbilEffectTarget" for n in abilities[3:7]),
          "different target catalog order")
    unit=file.find("CUnit[@id='HeroKaelthas']")
    for role,slot in ((Q,"Ability1"),(E,"Ability3"),(W,"Ability2"),(R,"Heroic")):
        check(unit.find(f"CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{role},Execute']") is not None,"changed command card")
    check(abilities[3].find("CastIntroTime").get("value")=="0.25" and
          file.find("CEffectEnumArea[@id='KaelthasFlamestrikeSearchArea']/ImpactLocation").get("Value")=="TargetPoint" and
          abilities[4].find("Flags[@index='TargetVectorLock']").get("value")=="1" and
          abilities[4].find("Range").get("value")=="500","different target effect class")
    pinned(adapted,2240899,WELL_98858)
    with closing(MPQArchive(adapted)) as archive:
        script=read_member(archive,"MapScript.galaxy")
        for path in read_member(archive,"(listfile)").decode().splitlines():
            if not (path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml")):
                continue
            for entry in ET.fromstring(read_member(archive,path)):
                name=entry.get("id","")
                check(not (entry.tag.startswith(("CAbil","CEffect","CUnit","CButton")) and
                           (name.startswith((Q,E)) or name in (W,R,"HeroKaelthas"))),"adapted catalog changes this ability path")
        check(all(x.encode() not in script for x in (Q,E)),"adapted script names this ability")


def analyze(path):
    key=digest(path.read_bytes())
    old=key==SOURCE
    pinned(path,635140 if old else CONTROLS[key],key)
    build=41810 if old else 98858
    p=load_protocol(build) if old else target_protocol()
    base=570 if old else 385
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"wrong native build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        track=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    setup,heroes,_=history(track)
    players={s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"Kaelthas" and
             s["m_control"]==2 and not s["m_observe"]}
    check(len(players)==(2 if old else 1) and all(heroes[pl][1]=="HeroKaelthas" for pl in players.values()),"wrong physical caster")
    tier={}
    for u, pl in players.items():
        choices=[r["_gameloop"] for r in track if r.get("m_eventName")==b"TalentChosen"
                 and any(x["m_key"]==b"PlayerID" and x["m_value"]==pl for x in r["m_intData"])]
        tier[u]=choices[3]
    deaths=defaultdict(list)
    for r in track:
        if r["_eventid"]==2:
            deaths[r["_gameloop"],r["m_killerPlayerId"],r.get("m_killerUnitTagIndex"),
                   r.get("m_killerUnitTagRecycle")].append(r)
    status=timeline(track)
    active=defaultdict(set)
    counted, failures, early, effects = Counter(), Counter(), Counter(), defaultdict(set)
    rows=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u,k,t=r["_userid"]["m_userId"],r["_eventid"],r["_gameloop"]
        if u in players and k==29:raise ValueError("unmodeled control-group event")
        if u in players and k==28:
            check(r["m_controlGroupId"]==10,"unmodeled selection bank")
            delta=r["m_delta"]
            active[u]=set(remove_items(sorted(active[u]),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
        if k!=27 or not r.get("m_abil") or r["m_abil"]["m_abilLink"] not in (base,base+1):continue
        role=(Q,E)[r["m_abil"]["m_abilLink"]-base]
        check(u in players and r["m_abil"]==dict(m_abilLink=r["m_abil"]["m_abilLink"],m_abilCmdIndex=0,m_abilCmdData=None)
              and list(r["m_data"])==["TargetPoint"] and r["m_sequence"] is not None
              and all(r.get(n) is None for n in ("m_unitGroup","m_vector","m_otherUnit")),"non-point issue")
        check(encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)])==frame),
              "native command frame changed")
        tag=divmod(next(iter(active[u]),0),1<<(18 if old else 22))
        st=at(status.get(tag,()),t)
        if len(active[u])!=1 or not st or st[0]>=t or st[1:]!=("HeroKaelthas",players[u],True):
            failures[role]+=1
            continue
        counted[role,r["m_cmdFlags"]]+=1
        if t<tier[u]:early[role]+=1
        # A tracker grid position is integral. Use a fixed common 4.2-world-unit
        # comparison window for both abilities and require simultaneous distinct victims.
        xy=r["m_data"]["TargetPoint"]
        victims={(d["m_unitTagIndex"],d["m_unitTagRecycle"]) for d in deaths[t+21,players[u],*tag]
                 if ((d["m_x"]*4096-xy["x"])**2+(d["m_y"]*4096-xy["y"])**2)*100 <= (42*4096)**2}
        if len(victims)>=2:effects[role].add((u,t+21))
        if old:rows.append((i,role,strip(r)))
    check(set(early)=={Q,E} and len(effects[Q])>=2 and not effects[E],"missing independent delayed area signature")
    return rows,dict(sha256=key,build=build,physical_live_users=len(players),
                     flags={role:{str(flags):n for (ability,flags),n in sorted(counted.items()) if role==ability} for role in (Q,E)},
                     before_heroic=dict(early),excluded_selection=dict(failures),
                     same_owner_caster_delayed_multi_deaths={n:len(effects[n]) for n in (Q,E)})


def generate(source,historical,stock,package,baseline,output,controls):
    catalog(historical,stock,package)
    rows,ten=analyze(source)
    witnesses=[analyze(file)[1] for file in controls]
    check({w["sha256"] for w in witnesses}==set(CONTROLS) and len(witnesses)==len(CONTROLS),"wrong control set")
    parent=json.loads(baseline.read_bytes())
    check(digest(baseline.read_bytes())==BASELINE and len(parent)==21746,"wrong previous ledger")
    out,index=[],[]
    for n,name,r in rows:
        flags={256:256,2097408:1048832}[r["m_cmdFlags"]]
        check(any(str(flags) in w["flags"][name] for w in witnesses),"unwitnessed native flag/ability combination")
        out.append({**r,"m_cmdFlags":flags,"m_abil":{**r["m_abil"],"m_abilLink":385 if name==Q else 386},"m_vector":None})
        index.append([n,r["_gameloop"],27])
    check(not ({r[0] for r in parent}&{r[0] for r in index}),"previously included")
    p=target_protocol()
    wire=encode_game_events(out,p)
    native=[native_row(r,out[i-1]["_gameloop"] if i else 0,p) for i,r in enumerate(out)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==out,"wire differs from two independent formats")
    ledger=json.dumps(index,separators=(",",":")).encode()
    check(not output.exists(),"fresh output required")
    with TemporaryDirectory(dir=output.parent) as temp:
        stage=Path(temp)/"stream";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(build=98858,root=ROOT_98858,adapted_map_sha256=WELL_98858,source=ten,
                controls=sorted(witnesses,key=lambda r:r["sha256"]), rows=len(rows), by_ability=dict(Counter(n for _,n,_ in rows)),
                overlap_rows=0, baseline_rows=len(parent), game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(ledger),
                sync_records_derived=0, individual_outcomes_translated=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for opt in ("source","historical","stock","package","baseline","output"):cli.add_argument(opt,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_bytes((json.dumps(generate(**args),indent=2)+"\n").encode())
