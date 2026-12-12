"""Translate selected primary Deep Tunnel point orders using physical relocation witnesses."""
import json
from argparse import ArgumentParser
from collections import defaultdict, Counter
from contextlib import closing
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from abathur_orders_98858 import HERO, REFERENCE, check_card, tag
from build_extended_spikes_map import HISTORICAL
from click_controls_98858 import BUILD, ROOT, catalog_files
from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import SOURCE, ROOT_KEY, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from symbiote_release_98785 import tracker_state
from symbiote_stab_98785 import CONTROLS, XML

CASES = {SOURCE:(635140,41810), REFERENCE:(1319576,BUILD), **{k:(n,98785) for k,n in CONTROLS.items()}}
LOCUST = b"AbathurLocustNormal"
INDEX = (379817,"a1772099ca8ec995d74463a4818d9fa6f4ff2386155edc0b4532200dbbe3d007")
BASE = (223922,"edf662a8002a393d881663dcc0fda2d521b4f4cd38be80e416471c6dbd39ef8c")


def point_order(r):
    a = r["m_abil"]
    return (a is not None and a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None
            and set(r["m_data"])=={"TargetPoint"} and r["m_unitGroup"] is None
            and r["m_otherUnit"] is None and r.get("m_vector") is None
            and type(r["m_sequence"]) is int and 1<=r["m_sequence"]<=2**32)


def observe(path):
    key = digest(path.read_bytes())
    size,build = CASES[key]
    pinned(path,size,key)
    modern = build!=41810
    p = target_protocol() if modern else load_protocol(41810)
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = h["m_version"]
        check([v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (not modern or h["m_ngdpRootKey"]["m_data"].hex()==(ROOT if build==BUILD else ROOT_KEY)),
              "Build or data root changed")
        raw = read_member(arc,"replay.game.events")
        track = read_member(arc,"replay.tracker.events")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    user, owner, lives = tracker_state(p,track,slots)
    events = list(p.decode_replay_tracker_events(track))
    hero, = [r for r in events if r["_eventid"]==1 and r["m_unitTypeName"]==HERO.encode()
             and r["m_controlPlayerId"]==owner and r["_gameloop"]<=82]
    state = timeline(events)[tag(hero)]
    word = (hero["m_unitTagIndex"]<<(22 if modern else 18)) | hero["m_unitTagRecycle"]
    locusts, positions = [], []
    prev = offset = 0
    for r in events:
        t = r["_gameloop"]
        n, tail = divmod(r["_bits"],8)
        check(n and not tail,"Invalid tracker boundary")
        keep = r is hero
        if r["_eventid"]==1 and r["m_controlPlayerId"]==owner:
            if r["m_unitTypeName"]==LOCUST:
                locusts.append((t,r["m_x"],r["m_y"]))
                keep = True
        if r["_eventid"]==8:
            idx = r["m_firstUnitIndex"]
            items = r["m_items"]
            check(len(items)%3==0,"Position array is not triples")
            for delta,x,y in zip(items[::3],items[1::3],items[2::3]):
                idx += delta
                if idx==hero["m_unitTagIndex"]:
                    positions.append((t,x,y))
                    keep = True
        if keep:
            check(encode_tracker_events([dict(r,_gameloop=t-prev)],p)==track[offset:offset+n],"Tracker mismatch")
        prev,offset = t,offset+n
    check(offset==len(track),"Incomplete tracker")
    selected = set()
    points,actors = defaultdict(list),defaultdict(set)
    issued = Counter()
    seen = Counter()
    native = []
    physical = bytearray()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        t,uid,k = r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        if k==27 and r["m_abil"]:
            actors[r["m_abil"]["m_abilLink"]].add(uid)
        if uid!=user or k not in (27,28,29):
            continue
        check(k!=29 and encode_physical(p,r,prev)==frame,"Group action or invalid physical frame")
        if modern:
            native.append(native_row(r,prev,p))
            physical.extend(frame)
        if k==28:
            delta = r["m_delta"]
            check(r["m_controlGroupId"]==10,"Different selection bank")
            selected = set(remove_items(sorted(selected),delta["m_removeMask"])) | set(delta["m_addUnitTags"])
            continue
        issued[t] += 1
        if not point_order(r):
            continue
        link = r["m_abil"]["m_abilLink"]
        seen[link]+=1
        s = at(state,t)
        if selected!={word} or not s or s[1:]!=(HERO,owner,True) or s[0]>=t:
            continue
        if any(l.born<=t<=l.died for l in lives):
            continue
        points[link].append((i,strip(r)))
    if modern:
        check(native_encode(native)==physical,"Physical control frame encoding differs")
    witnesses = defaultdict(list)
    for link,rows in points.items():
        for _,r in rows:
            t = r["_gameloop"]
            x,y = [r["m_data"]["TargetPoint"][k]/4096 for k in ("x","y")]
            for (a,u,v),(b,w,z) in zip(locusts,locusts[1:]):
                if a<t<b and b-a==240 and issued[t]==1 and hypot(x-u,y-v)>=40 and hypot(x-w,y-z)<=6:
                    witnesses[link].append(t)
    return key,points,witnesses,actors,seen,positions


def catalog(a):
    check_card(a.catalogs,a.gate,a.wells)
    hero, = [r for r in json.loads(pinned(a.historical,417280,HISTORICAL)) if r["id"]=="Abathur"]
    old = {r["id"]:r["cooldown"] for r in hero["abilities"]["Abathur"]}
    check(old["AbathurDeepTunnel"]==30 and old["AbathurSpawnLocusts"]==15,"Historical card differs")
    xml, = [v for k,v in catalog_files(a.catalogs).items() if k.endswith("/abathurdata.xml")]
    root = ET.fromstring(pinned(xml,309244,XML))
    for query in ("CUnit[@id='HeroAbathur']/CardLayouts/LayoutButtons[@Slot='Mount'][@AbilCmd='AbathurDeepTunnel,Execute']",
                  "CUnit[@id='HeroAbathur']/BehaviorArray[@Link='LocustSpawnTimer']",
                  "CAbilEffectTarget[@id='AbathurDeepTunnel']/Effect[@value='DeepTunnelPersistent']",
                  "CEffectCreatePersistent[@id='DeepTunnelPersistent']/ExpireEffect[@value='DeepTunnelSet']",
                  "CEffectSet[@id='DeepTunnelSet']/EffectArray[@value='DeepTunnelTeleport']",
                  "CEffectTeleport[@id='DeepTunnelTeleport']",
                  "CBehaviorBuff[@id='LocustSpawnTimer']/PeriodicEffect[@value='AbathurLocustSpawnIssueSpawnOrder']",
                  "CEffectIssueOrder[@id='AbathurLocustSpawnIssueSpawnOrder']/Abil[@value='AbathurSpawnLocusts']",
                  "CAbilEffectInstant[@id='AbathurSpawnLocusts']/Cost/Cooldown[@TimeUse='15']",
                  "CEffectCreateUnit[@id='LocustSpawnCreateNormalUnit']/SpawnUnit[@value='AbathurLocustNormal']"):
        check(root.find(query) is not None,query)
    with closing(MPQArchive(a.wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    check(not any(k in node.get("id","") for k in ("DeepTunnel","LocustSpawn","AbathurSpawnLocusts")),
                          "Conflicting map entry")


def identify(data):
    key,points,witnesses,actors,seen,positions = data
    link, = witnesses
    check(link==(164 if key==SOURCE else 155) and len(actors[link])==1,"Unexpected displacement link or actor")
    rows = points[link]
    flags = {r["m_cmdFlags"] for _,r in rows if r["_gameloop"] in witnesses[link]}
    confirmations = 0
    for _,r in rows:
        t = r["_gameloop"]
        if t in witnesses[link]:
            pt = r["m_data"]["TargetPoint"]
            pos = next(((u,x,y) for u,x,y in positions if u>t),None)
            if pos and pos[0]-t<=1200 and hypot(pt["x"]/4096-pos[1],pt["y"]/4096-pos[2])<=6:
                confirmations+=1
    stats = dict(link=link,flags=sorted(flags),primary_orders=len(rows),witnesses=witnesses[link],
                 first_hero_position_nearby=confirmations,point_orders=seen[link])
    return rows,stats


def generate(a):
    catalog(a)
    pinned(a.parent/"game-inputs.private.bin",*BASE)
    prior = {i for i,t,k in json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))}
    check(len(prior)==23049,"Parent ledger count")
    cases = {}
    for path in a.replays:
        data = observe(path)
        check(data[0] not in cases,"Repeated control")
        cases[data[0]] = identify(data)
    check(cases.keys()==CASES.keys(),"Wrong replay set")
    source,old = cases[SOURCE]
    _,target = cases[REFERENCE]
    check(old["point_orders"]==len(source)==11 and len(old["witnesses"])>=3
          and target["first_hero_position_nearby"]>=1 and
          sum(len(cases[h][1]["witnesses"]) for h in CONTROLS)>=5 and
          sum(cases[h][1]["first_hero_position_nearby"] for h in CONTROLS)>=2,
          "Insufficient physical displacement witnesses")
    flags, = target["flags"]
    rows = []
    ledger = []
    for i,r in source:
        check(i not in prior and {delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}=={flags},
              "Overlap or command flag disagreement")
        rows.append(dict(r,m_abil=dict(r["m_abil"],m_abilLink=target["link"]),m_cmdFlags=flags,m_vector=None))
        ledger.append([i,r["_gameloop"],27])
    p = target_protocol()
    wire = encode_game_events(rows,p)
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Detached target encoding differs")
    index = json.dumps(ledger,separators=(",",":")).encode()
    report = dict(build=BUILD,root=ROOT,map_sha256=digest(a.wells.read_bytes()),catalog_sha256=XML,
                  historical_sha256=HISTORICAL,source_sha256=SOURCE,control_sha256=REFERENCE,
                  baseline=INDEX[1],rows=len(rows),wire_bytes=len(wire),wire_sha256=digest(wire),
                  index_bytes=len(index),index_sha256=digest(index),sync_added=0,execution_verified=False,
                  cases={k:v[1] for k,v in cases.items()},ability="AbathurDeepTunnel")
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"receipt.json").write_bytes((json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("gate","wells","catalogs","historical","parent","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("replays",nargs=4,type=Path)
    print(json.dumps(generate(parser.parse_args()),sort_keys=True))
