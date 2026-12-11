"""Rebuild Anub'arak's basic Q, W, E and E-reactivation inputs from the two native flag witnesses."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from initial_talent_tracker import history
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
from slam_inputs_98858 import emit
from sonya_spear_98785 import HISTORICAL, ROOT_98858, WELL_98858


CASES = {SOURCE:635140,
         "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a":1510004,
         "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172":1195277}
BASE = "dc55f8c180d9f71541e34771bb5030a541c6458f2249fe5b52f03c0398a0e4ad"
CATALOG = "dc93090a22364084ffdbdfe1186af51efa5bca6fa0bec9ee6b98705a753acd9f"
ACT = ("BurrowCharge","BurrowChargeCancel","LocustSwarm","HardenCarapace","Impale")


def catalog(historical, stock, adapted):
    roster = json.loads(pinned(historical,417280,HISTORICAL))
    hero, = (r for r in roster if r["id"]=="Anubarak")
    old = {a["id"]:a for a in hero["abilities"]["Anubarak"]}
    check([old["Anubarak"+n]["shortcut"] for n in ("BurrowCharge","HardenCarapace","Impale")] == list("EWQ") and
          "reactivate the Ability to surface early" in old["AnubarakBurrowCharge"]["description"] and
          "Shield" in old["AnubarakHardenCarapace"]["description"] and "Stun" in old["AnubarakImpale"]["description"],
          "different original card")
    xml = ET.fromstring(pinned(stock,232462,CATALOG))
    abilities = [e for e in xml if e.tag.startswith("CAbil")][2:7]
    check([e.get("id") for e in abilities] == ["Anubarak"+n for n in ACT] and
          [e.tag.removeprefix("CAbilEffect") for e in abilities] == ["Target","Instant","Instant","Instant","Target"],
          "changed basic ability ordering")
    unit = xml.find("CUnit[@id='HeroAnubarak']")
    for role,slot in zip(ACT,("Ability3","Ability3","Heroic","Ability2","Ability1")):
        check(unit.find(f"CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='Anubarak{role},Execute']") is not None,
              "changed card slot")
    cancel = abilities[1]
    check(cancel.find("ParentAbil").get("value") == "AnubarakBurrowCharge" and
          cancel.find("CmdButtonArray").get("Requirements") == "AnubarakBurrowChargeActive","changed E-reactivation gate")
    pinned(adapted,2240899,WELL_98858)
    with closing(MPQArchive(adapted)) as archive:
        names = read_member(archive,"(listfile)").decode().splitlines()
        for path in names:
            if not (path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml")):
                continue
            for entry in ET.fromstring(read_member(archive,path)):
                if entry.tag.startswith("CAbil") and entry.get("id") in ["Anubarak"+n for n in ACT]:
                    check(entry.get("id") == "AnubarakLocustSwarm" and [c.tag for c in entry] == ["Cost"],
                          "map changes projected command")
                check(not (entry.tag.startswith("CUnit") and entry.get("id") == "HeroAnubarak"),"map overrides unit command card")


def observe(path):
    key = digest(path.read_bytes())
    old = key == SOURCE
    pinned(path,CASES[key],key)
    p = load_protocol(41810) if old else target_protocol()
    build = 41810 if old else 98858
    base = 490 if old else 212
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]] == [build]*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex() == ROOT_98858),"wrong native build")
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
    user, = [s["m_userId"] for s in lobby["m_slots"] if s.get("m_hero") == b"Anubarak" and s["m_control"]==2 and not s["m_observe"]]
    setup,heroes,_ = history(tr)
    who = setup[user][1]
    check(heroes[who][1] == "HeroAnubarak","wrong caster")
    heroic = [r["_gameloop"] for r in tr if r.get("m_eventName")==b"TalentChosen" and any(
        v["m_key"]==b"PlayerID" and v["m_value"]==who for v in r["m_intData"])][3]
    states,sel = timeline(tr),set()
    rows,miss,profiles,early,times = [], Counter(), Counter(), Counter(), defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_userid"]["m_userId"] != user:
            continue
        typ,t = r["_eventid"],r["_gameloop"]
        if typ == 29:
            raise ValueError("unmodeled control-group event")
        if typ == 28:
            check(r["m_controlGroupId"] == 10,"different selection bank")
            delta = r["m_delta"]
            sel = set(remove_items(sorted(sel),delta["m_removeMask"])) | set(delta["m_addUnitTags"])
        if typ != 27 or not r.get("m_abil") or r["m_abil"]["m_abilLink"] not in range(base,base+5):
            continue
        role = r["m_abil"]["m_abilLink"]-base
        check(r["m_abil"] == dict(m_abilLink=base+role,m_abilCmdIndex=0,m_abilCmdData=None) and
              r["m_sequence"] is not None and all(r.get(k) is None for k in ("m_unitGroup","m_vector","m_otherUnit")) and
              set(r["m_data"]) == ({"TargetPoint"} if role in (0,4) else {"None"}) and
              encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)]) == frame),
              "different ability, target, flag or physical framing")
        tag = divmod(next(iter(sel),0),1 << (18 if old else 22))
        st = at(states.get(tag,()),t)
        if not (len(sel)==1 and st and st[0]<t and st[1:]==("HeroAnubarak",who,True)):
            miss[ACT[role]]+=1
            continue
        times[role].append(t)
        profiles[role,r["m_cmdFlags"]]+=1
        if t<heroic:
            early[ACT[role]]+=1
        if old and role != 2:
            rows.append((i,role,strip(r)))
    def after(role):
        primary=times[role]
        return sum(0 <= t-primary[j-1] <= 20 for t in times[1] if (j:=bisect_right(primary,t)))
    n, e, q = len(times[1]),after(0),after(4)
    check(n>=20 and e*10>=9*n and q*10<=n and all(early[ACT[i]]>0 for i in (0,1,3,4)),
          "missing independent reactivation timing or early basic command")
    if old:
        arrivals = Counter(r["_gameloop"] for r in tr if r.get("m_unitTypeName")==b"AnubarakCarrionSwarmBug"
                           and r["m_controlPlayerId"]==who)
        check(len(times[2])==6 and arrivals==Counter(t+d for t in times[2] for d in range(2,7)),
              "unexpected omitted Locust Swarm signature")
    return rows,profiles,dict(build=build,replay_sha256=key,physical_selected={f"{ACT[r]}/{f}":n for (r,f),n in sorted(profiles.items())},
                             excluded_selection=dict(miss),before_heroic=dict(early),cancel_count=n,
                             within_20_loops_after_burrow=e,within_20_loops_after_impale=q)


def run(source,historical,stock,adapted,baseline,output,controls):
    catalog(historical,stock,adapted)
    prior = baseline.read_bytes()
    check(digest(prior)==BASE and len(json.loads(prior))==22092,"wrong original ledger")
    rows,_,ten = observe(source)
    controls_seen = [observe(path) for path in controls]
    check({w["replay_sha256"] for _,_,w in controls_seen}==set(CASES)-{SOURCE} and len(controls)==2,
          "wrong native sample")
    target=[]
    prev={x[0] for x in json.loads(prior)}
    for i,role,r in rows:
        flag = {256:256,1048832:524544}[r["m_cmdFlags"]]
        check(all(p[role,flag]>0 for _,p,_ in controls_seen) and i not in prev,"missing direct flag witness or duplicate")
        target.append((i,{**r,"m_abil":{**r["m_abil"],"m_abilLink":212+role},"m_cmdFlags":flag,"m_vector":None}))
    check(not output.exists(),"fresh output required")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        result = emit(target,stage)
        stage.rename(output)
    return dict(result,source=ten,controls=[w for _,_,w in controls_seen],baseline_rows=len(prev),
                original_swarm_orders_omitted=6,source_swarm_bugs=30,sync_records_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for v in ("source","historical","stock","adapted","baseline","output","report"):
        cli.add_argument(v,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=vars(cli.parse_args())
    out=args.pop("report")
    out.write_bytes((json.dumps(run(**args),indent=2)+"\n").encode())
