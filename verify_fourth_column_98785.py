"""Verify a native fourth level-four talent purchase and the ordering of 98785 stock talent cells."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
from xml.etree import ElementTree as ET

from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import compare, history, stat
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, native_row, read_case
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol


FIXTURE = "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18"
LENGTH = 1191738
CATALOG_SET = "5748e4a47a2d36d7a8463d0e53827adbdc8344ba79651ee82813018126c44ad3"
HERO = "LostVikings"
UNIT = "HeroLostVikingsController"
TALENT = "GenericTalentMercenaryLord"
MATCH = "https://heroeslounge.gg/match/view/27786"
DOWNLOAD = "https://heroeslounge.gg/storage/app/uploads/public/6b0/896/3dc/6b08963dc5a67296566533.stormreplay"


def read_path(path):
    # Windows 10 can disable long paths even when the file is on a local disk.
    absolute = str(path.resolve())
    if os.name == "nt" and len(absolute) >= 248 and not absolute.startswith("\\\\?\\"):
        absolute = "\\\\?\\UNC\\" + absolute[2:] if absolute.startswith("\\\\") else "\\\\?\\" + absolute
    return Path(absolute).read_bytes()


def verify_catalogs(roots, build=CURRENT):
    root_key, catalog_set = {
        CURRENT: (ROOT_KEY, CATALOG_SET),
        98858: ("38e51a5494abb1b49d61d36343cf9ec3", "f91fb4ba1e2f748233a663e65e2af863b24ed83baaf1032bba3249172ecf967a"),
    }[build]
    contents, cells, catalog = {}, {}, {}
    for folder in roots:
        receipt = json.loads((folder/"members.json").read_bytes())
        check(receipt["version"] == f"2.57.1.{build}" and receipt["root_md5"] == root_key, "Different stock root")
        for item in receipt["members"]:
            name = item["casc_path"]
            check(name not in contents and not Path(name).is_absolute() and ".." not in Path(name).parts,
                  "Duplicate or invalid member")
            raw = read_path(folder/"members.private"/name)
            sig = sha256(raw).hexdigest()
            check((len(raw), sig) == (item["bytes"], item["sha256"]), "Catalog bytes differ")
            contents[name] = (len(raw), sig)
            for h in ET.fromstring(raw).findall("CHero"):
                rows = h.findall("TalentTreeArray")
                if not rows:
                    continue
                label = h.attrib["id"]
                check(label not in cells and all(set(e.attrib) == {"Talent","Tier","Column"} for e in rows),
                      "Partial, indexed or duplicate tree")
                parsed = [(int(e.attrib["Tier"]), int(e.attrib["Column"]), e.attrib["Talent"]) for e in rows]
                coordinates = [(tier,col) for tier,col,_ in parsed]
                check(coordinates == sorted(set(coordinates)), "Stock row order differs")
                cells[label] = parsed
                if label == HERO:
                    unit, = h.findall("Unit")
                    check(unit.get("value") == UNIT and parsed[7] == (2,4,TALENT), "Different Vikings tree")
                    catalog = dict(casc_path=name,sha256=sig,bytes=len(raw),unit=UNIT)
    abi = json.dumps(contents, sort_keys=True, separators=(",",":")).encode()
    check(sha256(abi).hexdigest() == catalog_set and len(contents) == 103 and len(cells) == 91,
          "Different catalog inventory")
    fourth = [dict(hero=k,selector=i,talent=name) for k,v in sorted(cells.items())
              for i,(tier,col,name) in enumerate(v) if (tier,col) == (2,4)]
    return dict(catalog_set_sha256=catalog_set,files=len(contents),declared_trees=len(cells),
                checked_cells=sum(map(len,cells.values())),unordered_or_duplicate_coordinates=0,
                tier_two_column_four=fourth,control_catalog=catalog)


def verify_replay(file):
    protocol = target_protocol()
    game, _, _, _ = read_case(file,FIXTURE,LENGTH,CURRENT,protocol)
    with closing(MPQArchive(file)) as archive:
        tracker = archive.read_file("replay.tracker.events")
        lobby = protocol.decode_replay_initdata(archive.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
    events = list(protocol.decode_replay_tracker_events(tracker))
    setup, heroes, levels = history(events)
    player, = [pid for pid, (_,unit) in heroes.items() if unit == UNIT]
    uid, = [uid for uid, (_,pid) in setup.items() if pid == player]
    slot=lobby["m_slots"][player-1]
    check(slot["m_userId"] == uid and slot["m_control"] == 2 and not slot["m_observe"], "Different human player")
    target = stat(2726,player,TALENT)
    tracker_index, = compare([target],events,tracker,protocol)
    previous = offset = 0
    for i, e in enumerate(events):
        size, remainder = divmod(e["_bits"],8)
        check(size > 0 and not remainder,"Unaligned tracker frame")
        if i == tracker_index:
            award_frame = tracker[offset:offset+size]
            check(encode_tracker_events([{**target,"_gameloop":2726-previous}],protocol) == award_frame,
                  "Award physical frame differs")
            break
        previous,offset = e["_gameloop"],offset+size
    check(tracker_index == 1188,"Different award ordinal")
    previous = offset = 0
    choices = []
    for i,e in enumerate(protocol.decode_replay_game_events(game)):
        size,remainder = divmod(e["_bits"],8)
        check(size > 0 and not remainder,"Unaligned input")
        if e["_gameloop"] > 2725:
            break
        if e["_eventid"] == 110 and e["_userid"]["m_userId"] == uid:
            choices.append(i)
            if e["_gameloop"] == 2725:
                row = {k:v for k,v in e.items() if k != "_bits"}
                frame = game[offset:offset+size]
                check(row["m_index"] == 7 and
                      encode_game_events([{**row,"_gameloop":2725-previous}],protocol) == frame and
                      native_encode([native_row(row,previous,protocol)]) == frame,"Physical input differs")
                choice_ordinal = i
        previous,offset = e["_gameloop"],offset+size
    level = max(lv for tick,lv in levels[player] if tick < 2725)
    check(len(choices)==2 and choices[-1]==choice_ordinal==25116 and level==4 and heroes[player][0]<2725,
          "Unexpected purchase history")
    return dict(sha256=FIXTURE,bytes=LENGTH,match=MATCH,download=DOWNLOAD,build=CURRENT,root_key=ROOT_KEY,
                hero=HERO,unit=UNIT,player=player,user=uid,level=level,selector=7,tier=2,column=4,talent=TALENT,
                game_event_ordinal=choice_ordinal,selection_loop=2725,input_frame_bytes=len(frame),
                input_frame_sha256=sha256(frame).hexdigest(),tracker_ordinal=tracker_index,award_loop=2726,
                award_frame_bytes=len(award_frame),award_frame_sha256=sha256(award_frame).hexdigest())


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("replay",type=Path)
    cli.add_argument("casc_extractions",type=Path,nargs="+")
    args=cli.parse_args()
    print(json.dumps(dict(stock=verify_catalogs(args.casc_extractions),physical=verify_replay(args.replay),
                          custom_draught_selector_tested=False),indent=2))
