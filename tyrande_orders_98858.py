"""Translate ordinary Sentinel and Lunar Flare orders with current physical point-mode evidence."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from click_controls_98858 import BUILD, ROOT, catalog_files
from encoders import encode_game_events
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames

REFERENCE = "9d03b55bd84716edaf1238230fa9fc55c09ab22ae25e3dc31c3901d1ff35d754"
PRIOR = "d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c"
CASES = {SOURCE:635140,REFERENCE:864863,PRIOR:933681}
BASE = (235883,"f855832b5cffcb2ab10528b80af48738c32f49b130a5ad6a4dbc1fab70f65c66")
INDEX = (392563,"798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b")
XML = "13782a68b8966eb57122e1b30a776cac7dae514b7d39011061b4fdfd783a7bc0"
W,E = "TyrandeSentinelShot","TyrandeLunarFlare"
OLD,NEW = {W:242,E:352},{W:672,E:675}


def catalog(a):
    verify_map(a.gate,a.wells)
    hero, = [r for r in json.loads(pinned(a.historical,417280,HISTORICAL)) if r["id"]=="Tyrande"]
    abilities = {r["id"]:r for r in hero["abilities"]["Tyrande"]}
    check(abilities[W]["shortcut"]=="W" and "across the battleground" in abilities[W]["description"]
          and abilities[E]["shortcut"]=="E" and "target area" in abilities[E]["description"],
          "Historical card differs")
    xml, = [v for k,v in catalog_files(a.catalogs).items() if k.endswith("/tyrandedata.xml")]
    root = ET.fromstring(pinned(xml,145936,XML))
    ids = [r.get("id") for r in root if r.tag.startswith("CAbil")]
    for role,slot,distance in ((W,"Ability2","500"),(E,"Ability3","$TyrandeLunarFlareRange")):
        path = f"CUnit[@id='HeroTyrande']/CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{role},Execute']"
        item = root.find(f"CAbilEffectTarget[@id='{role}']")
        check(root.find(path) is not None and item.find("Range").get("value")==distance
              and (item.find("CmdButtonArray/Flags[@index='AllowMinimap'][@value='1']") is not None)==(role==W),
              "Current card, point range or minimap mode differs")
    check(ids.index(E)-ids.index(W)==NEW[E]-NEW[W] and
          root.find("const[@id='$TyrandeLunarFlareRange']").get("value")=="10.5","Current relative ability order differs")
    with closing(MPQArchive(a.wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    if node.get("id") in (W,E,"HeroTyrande"):
                        check(not node.tag.startswith("CAbil") and node.find("CardLayouts") is None,
                              "Map-local override")


def observe(path,key):
    modern = key!=SOURCE
    p = target_protocol() if modern else load_protocol(41810)
    build = BUILD if modern else 41810
    pinned(path,CASES[key],key)
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = h["m_version"]
        check([v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (not modern or h["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
    setup,heroes,_ = history(tracker)
    user, = [s["m_userId"] for s in slots if s.get("m_hero")==b"Tyrande" and s["m_control"]==2 and not s["m_observe"]]
    owner = setup[user][1]
    check(heroes[owner][1]=="HeroTyrande","Wrong physical roster")
    selected,states = set(),timeline(tracker)
    roles = {link:name for name,link in (NEW if modern else OLD).items()}
    issued, skipped = Counter(), Counter()
    commands = []
    actors = defaultdict(set)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        uid,t,k = r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if k==27 and r["m_abil"]:
            actors[r["m_abil"]["m_abilLink"]].add(uid)
        if uid!=user or k not in (27,28,29):
            continue
        check(k!=29,"Unsupported selection group")
        if k==28:
            check(r["m_controlGroupId"]==10 and encode_physical(p,r,prev)==frame,"Different selection bank")
            delta = r["m_delta"]
            selected = set(remove_items(sorted(selected),delta["m_removeMask"])) | set(delta["m_addUnitTags"])
            continue
        link = (r["m_abil"] or {}).get("m_abilLink")
        if link not in roles:
            continue
        check(r["m_abil"]==dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None)
              and all(r.get(k) is None for k in ("m_unitGroup","m_vector","m_otherUnit"))
              and set(r["m_data"])=={"TargetPoint"} and type(r["m_sequence"]) is int and 1<=r["m_sequence"]<=2**32
              and encode_physical(p,r,prev)==frame and (not modern or native_encode([native_row(r,prev,p)])==frame),
              "Different command signature or physical frame")
        identity = divmod(next(iter(selected),0),1<<(22 if modern else 18))
        s = at(states.get(identity,()),t)
        if len(selected)!=1 or not s or s[0]>=t or s[1:]!=("HeroTyrande",owner,True):
            skipped[link,r["m_cmdFlags"]]+=1
            continue
        commands.append((i,roles[link],strip(r)))
        issued[link,r["m_cmdFlags"]]+=1
    check(all(actors[k]=={user} for k in roles),"Contested role assignment")
    check(skipped==({(675,1048832):1} if key==PRIOR else {}),"Selection evidence changed")
    return commands,issued


def project(a):
    catalog(a)
    pinned(a.parent/"game-inputs.private.bin",*BASE)
    prior = {i for i,t,k in json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))}
    check(len(prior)==23790,"Wrong baseline")
    source,old = observe(a.source,SOURCE)
    _,previous = observe(a.prior,PRIOR)
    _,modern = observe(a.reference,REFERENCE)
    check(old=={(242,256):39,(242,65792):3,(352,256):41}
          and previous=={(672,1048832):42,(672,1081600):10,(675,1048832):28}
          and modern=={(672,256):23,(675,256):46},"Physical counts changed")
    rows,ledger,withheld = [],[],Counter()
    for i,role,r in source:
        flags, = {delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
        link = NEW[role]
        check(i not in prior,"Overlap with parent")
        if not modern[link,flags]:
            withheld[f"{role}/{flags}"]+=1
            continue
        rows.append(dict(r,m_cmdFlags=flags,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=link)))
        ledger.append([i,r["_gameloop"],27])
    check(withheld=={W+"/33024":3} and len(rows)==80,"Unexpected uncovered mode")
    p = target_protocol()
    wire = encode_game_events(rows,p)
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Detached codecs disagree")
    index = json.dumps(ledger,separators=(",",":")).encode()
    report = dict(build=BUILD,root=ROOT,source=SOURCE,reference=REFERENCE,other_control=PRIOR,
                  parent_index=INDEX[1],catalog_sha256=XML,historical_sha256=HISTORICAL,
                  map_sha256=digest(a.wells.read_bytes()),rows=len(rows),withheld=withheld,
                  wire_sha256=digest(wire),wire_bytes=len(wire),index_sha256=digest(index),index_bytes=len(index),
                  orders={role:dict(source_link=OLD[role],target_link=NEW[role],flags=256,
                                    issued=old[OLD[role],256],reference=modern[NEW[role],256]) for role in OLD},
                  current_minimap_other_mode=previous[672,1081600],sync_added=0,execution_verified=False)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","prior","reference","historical","catalogs","gate","wells","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
