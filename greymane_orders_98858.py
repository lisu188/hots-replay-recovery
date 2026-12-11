"""Rebuild Greymane's point and instant ability attempts on the 98858 TEN map."""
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
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e":1273855,
    "23094c5a9e42b543758cef251aa732b3d718852c8c3270af1502bd891f162447":974659,
    "ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36":907876,
    "cf8c4408bdbb199efc8d9e9a7c2275d102af6c1bc5e5f938a7e2e5a689e923e0":1219814,
}
NAMES = ("GreymaneGilneanCocktail","GreymaneRazorSwipe","GreymaneInnerBeast","GreymaneDarkflight","GreymaneDisengage")
SHAPES = ("TargetPoint","TargetPoint","None","TargetUnit","TargetPoint")
STOCK = "9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df"


def catalog(historical, stock, package):
    roster = json.loads(pinned(historical,417280,HISTORICAL))
    hero, = (r for r in roster if r["id"] == "Greymane")
    old = {r["id"]:r for r in hero["abilities"]["Greymane"]}
    check([old[n]["shortcut"] for n in NAMES] == ["Q","Q","W","E","E"] and
          "Worgen: Razor Swipe" in old[NAMES[0]]["description"] and
          "shapeshift into a Human" in old[NAMES[4]]["description"] and
          "Shapeshift into a Worgen" in old[NAMES[3]]["description"], "Unexpected original command card")
    root = ET.fromstring(pinned(stock,224724,STOCK))
    abilities = [e for e in root if e.tag.startswith("CAbil")]
    check([e.get("id") for e in abilities[:5]] == list(NAMES), "Different local declaration order")
    check([a.tag for a in abilities[:5]] == ["CAbilEffectTarget","CAbilEffectTarget","CAbilEffectInstant",
                                              "CAbilEffectTarget","CAbilEffectTarget"], "Different targeting")
    gates = [a.find("CmdButtonArray[@index='Execute']").get("Requirements") for a in abilities[:5]]
    check(gates == ["GreymaneDoesNotHaveWorgenForm","GreymaneHasWorgenForm",None,None,"GreymaneHasWorgenForm"],
          "Different form requirements")
    unit = root.find("CUnit[@id='HeroGreymane']")
    for name,slot in zip(NAMES,("Ability1","Ability1","Ability2","Ability3","Ability3")):
        check(unit.find(f"CardLayouts/LayoutButtons[@AbilCmd='{name},Execute'][@Slot='{slot}']") is not None,
              "Unexpected command button")
    check(abilities[3].find("TargetFilters") is not None and
          abilities[4].find("Cost/Cooldown").get("Link") == "Abil/GreymaneDarkflight", "Different E linkage")
    pinned(package,2240899,WELL_98858)
    with closing(MPQArchive(package)) as arc:
        changes = []
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    if node.get("id") in {*NAMES,"HeroGreymane",*filter(None,gates)}:
                        changes.append(node)
        patch, = changes
        check(patch.get("id") == NAMES[0] and [c.tag for c in patch] == ["Cost"] and
              [(v.tag,v.attrib) for v in patch[0]] == [("Cooldown",{"TimeUse":"8"}),
                 ("Vital",{"index":"Energy","value":"70"})], "Different map command override")
        script = read_member(arc,"MapScript.galaxy")
        check(all(x.encode() not in script for x in NAMES),"Map directly modifies an issuing ability")


def analyze(path):
    key = digest(path.read_bytes())
    old = key == SOURCE
    pinned(path,635140 if old else CONTROLS[key],key)
    p = load_protocol(41810) if old else target_protocol()
    build = 41810 if old else 98858
    base = 548 if old else 351
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]) == (build,)*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex() == ROOT_98858), "Different build")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup, heroes, _ = history(tracker)
    roster = {s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"Greymane" and
              s["m_control"]==2 and not s["m_observe"]}
    check(len(roster) == (2 if old else 1) and all(heroes[v][1]=="HeroGreymane" for v in roster.values()),
          "Different physical roster")
    states = timeline(tracker)
    active = defaultdict(set)
    window = {}
    for u, pl in roster.items():
        picks = [(r["_gameloop"], f["m_value"]) for r in tracker if r.get("m_eventName")==b"TalentChosen" and
                 any(v["m_key"]==b"PlayerID" and v["m_value"]==pl for v in r["m_intData"])
                 for f in r["m_stringData"] if f["m_key"]==b"PurchaseName"]
        tick, heroic = picks[3]
        check(any(n in heroic for n in (b"GoForTheThroat",b"CursedBullet",b"MarkedForTheKill")),
              "Unexpected level ten choice")
        window[u] = tick
    early = defaultdict(list)
    counter, rejected, rows = Counter(), Counter(), []
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u,kind,tick = r["_userid"]["m_userId"],r["_eventid"],r["_gameloop"]
        if u in roster and kind==29:
            raise ValueError("Unmodeled control-group event")
        if u in roster and kind==28:
            check(r["m_controlGroupId"] == 10, "Unmodeled selection bank")
            delta=r["m_delta"]
            active[u]=set(remove_items(sorted(active[u]),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
        if kind!=27 or not r["m_abil"]:
            continue
        k = r["m_abil"]["m_abilLink"]-base
        if k not in range(5):
            continue
        check(u in roster and r["m_abil"]==dict(m_abilLink=base+k,m_abilCmdIndex=0,m_abilCmdData=None)
              and list(r["m_data"])==[SHAPES[k]] and r["m_sequence"] is not None and
              all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")), "Ambiguous issuer/shape")
        check(encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)])==frame),
              "Physical ability frame differs")
        state = at(states.get(divmod(next(iter(active[u]),0),1<<(18 if old else 22)),()),tick)
        if len(active[u])!=1 or not state or state[0]>=tick or state[1:]!=("HeroGreymane",roster[u],True):
            rejected[k]+=1
            continue
        if tick<window[u]:
            early[u].append(k)
        counter[k,r["m_cmdFlags"]]+=1
        if old and k!=3:
            rows.append((i,k,strip(r)))
    # Before heroics, Darkflight is the hero's only targeted unit ability. Score sequences using
    # four independent recordings; repeated orders can occur while an ability is on cooldown.
    signatures = []
    for u, seq in early.items():
        points = [k for k in seq if k!=2]
        start = points.index(3)
        check(set(points[:start]) <= {0}, "Worgen-only order before first Darkflight")
        changes = [k for i,k in enumerate(points) if not i or points[i-1]!=k]
        cycles = sum(changes[i:i+4]==[3,1,4,0] for i in range(len(changes)-3))
        reverse = sum(changes[i:i+4]==[3,4,1,0] for i in range(len(changes)-3))
        signatures.append(dict(human_points_before_first_entry=start, forward_cycles=cycles, inverse_cycles=reverse))
    return rows,dict(build=build, sha256=key, forms=signatures,
                     verified={f"{k}/{flags}":n for (k,flags),n in sorted(counter.items())},
                     selected_live_unverified=dict(rejected))


def generate(source,historical,stock,package,output,controls):
    check(not output.exists(),"Use a fresh destination")
    catalog(historical,stock,package)
    items, original = analyze(source)
    refs = dict(sorted((r["sha256"],r) for _,r in (analyze(p) for p in controls)))
    check(refs.keys()==CONTROLS.keys(), "Missing comparison replay")
    for cases in ([original],list(refs.values())):
        sigs=[s for r in cases for s in r["forms"]]
        check(sum(s["human_points_before_first_entry"] for s in sigs)>0 and
              sum(s["forward_cycles"] for s in sigs)>sum(s["inverse_cycles"] for s in sigs),
              "Form transition evidence differs")
    out, ledger = [], []
    for i,k,r in items:
        flags = {256:256,2097408:1048832}[r["m_cmdFlags"]]
        check(any(f"{k}/{flags}" in ref["verified"] for ref in refs.values()),"Unseen target flag mode")
        out.append({**r,"m_abil":{**r["m_abil"],"m_abilLink":351+k},"m_cmdFlags":flags,"m_vector":None})
        ledger.append([i,r["_gameloop"],27])
    p=target_protocol()
    body=encode_game_events(out,p)
    native=[native_row(row,out[i-1]["_gameloop"] if i else 0,p) for i,row in enumerate(out)]
    check(native_encode(native)==body and [f.event for f in iter_game_events(body)]==native and
          [strip(r) for r in p.decode_replay_game_events(body)]==out,"Different target encoding")
    index=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(body)
        (stage/"ordinals.private.json").write_bytes(index)
        stage.rename(output)
    return dict(build=98858,map_sha256=WELL_98858, native_catalog_sha256=STOCK, source=original,controls=refs,
                rows_by_ability=dict(Counter(NAMES[k] for _,k,_ in items)), count=len(out),
                game_bytes=len(body),game_sha256=digest(body),ledger_sha256=digest(index),
                individual_effects_confirmed=False,sync_records_derived=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","historical","stock","package","output"):cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_text(json.dumps(generate(**args),indent=2)+"\n",encoding="utf-8")
