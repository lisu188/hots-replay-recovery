"""Verify the original primary Nova selection and a separately witnessed enemy Darkflight."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from click_controls_98858 import catalog_files, LIBS
from command_authored_xy import get_target
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from common_attack_orders_98858 import ORDINARY, resolve
from darkflight_targets_98858 import BASE, INDEX, SPELLS, ability_mode, control
from encoders import encode_game_events
from fractional_slam_98858 import report_file
from fractional_spell_orders_98858 import existing
from greymane_orders_98858 import catalog
from greymane_unit_orders_98858 import physical
from hero_camera_lifetimes import core_horizon, independent_histories, recorded_histories, timers
from hero_snapshot_orders_98858 import living, mapped, selected_orders, unchanged_position
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import groups, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import history
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_height_controls_98858 import heights
from unit_issues_98785 import identity, terrain
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

NOVA = "HeroNova"
REF = "95e82736b508c35a9eaa9c379b02b2274d94182ddfb3211b2310023c14436cf5"
GAME = "5cb7c5f6182c3b8ace5c7a46c109b3d7db8b03c93070c3d215156b410e72cf37"
MAP = "60f3737b16c5f687d214ad90746b0e32900ab796ddf4a907a380a7cd6037d672"


def selection_delta(link,word):
    group = dict(m_unitLink=link,m_subgroupPriority=15,m_intraSubgroupPriority=1,m_count=1)
    return dict(m_subgroupIndex=0,m_removeMask={"None":None},m_addSubgroups=[group],m_addUnitTags=[word])


def require_selection(row, uid, birth, link, word):
    check(row["_eventid"] == 28 and row["_userid"]["m_userId"] == uid
          and row["_gameloop"] == birth+1 and row["m_controlGroupId"] == 10
          and row["m_delta"] == selection_delta(link,word), "Nova selection")


def observe(path, stock=None, catalogs=None):
    modern = stock is not None
    p = target_protocol() if modern else load_protocol(41810)
    build,bits,link = (98858,22,112) if modern else (41810,18,75)
    pinned(path,675454 if modern else 635140,REF if modern else SOURCE)
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"]) == (build,)*3
              and (not modern or header["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Replay build")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game = read_member(arc,"replay.game.events")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        map_id = p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"][-1][8:].hex()
    check(digest(game) == (GAME if modern else SOURCE_GAME_SHA256), "Game bytes")
    states,owners = timeline(tracker),OwnerHistory(tracker)
    (tag,(player,_,life)), = [(key,data) for key,data in recorded_histories(tracker).items()
                             if data[1] == b"HeroNova"]
    uid, = [e["m_userId"] for e in tracker if e["_eventid"] == 9 and e["m_playerId"] == player]
    slot, = [s for s in slots if s.get("m_userId") == uid]
    check(slot["m_control"] == 2 and not slot["m_observe"] and slot["m_hero"] == b"Nova", "Lobby owner")
    birth = life[0][0]
    word = (tag[0]<<bits)|tag[1]
    check(states[tag][0] == (birth,NOVA,player,True), "Primary generation")
    exact, different = Counter(), Counter()
    if modern:
        pinned(stock,2383953,MAP)
        check(map_id == MAP, "Control map")
        grid = terrain(stock)
        files = catalog_files(catalogs)
        table = timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
        cutoff = core_horizon(tracker,header["m_elapsedGameLoops"])
        proposal = [(birth,*tag,player,player,b"HeroNova")]
        predicted = independent_histories(proposal,tracker,table,cutoff)[tag][2]
        observed = [row for row in life if row[0] <= cutoff]
        (exact if predicted == observed else different)[NOVA] += 1
        check(exact[NOVA] == 1 and not different[NOVA], "Control lifetime")
    bank, references = [], Counter()
    chosen = None
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,owner = r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if owner == uid and k in (25,28,29,101,102):
            bank.append(k)
        verify = False
        if k == 28:
            for group,w in groups(r["m_delta"]):
                if w != word and group["m_unitLink"] != link:
                    continue
                check(bank == [28] and w == word and identity(t,w,states,owners,bits)
                      == (tag,NOVA,(player,player)), "Ambiguous selection")
                require_selection(r,uid,birth,link,word)
                chosen = i,strip(r)
                verify = True
        snap = get_target(r)
        if snap:
            obj = identity(t,snap["m_tag"],states,owners,bits)
            if obj and (obj[0] == tag or snap["m_snapshotUnitLink"] == link):
                check(obj == (tag,NOVA,(player,player)) and snap["m_snapshotUnitLink"] == link
                      and tuple(snap[c] for c in OWNER_FIELDS) == obj[2]
                      and (snap["m_targetUnitFlags"],snap["m_timer"]) == (111,0), "Nova snapshot")
                if modern:
                    x,y,z = [snap["m_snapshotPoint"][c] for c in "xyz"]
                    check(heights(grid,x,y)[0] == z, "Current Nova height")
                references["updates" if k == 105 else "explicit" if r["m_abil"] else "implicit"] += 1
                verify = True
        if verify:
            check(encode_physical(p,r,prev) == frame, "Physical frame")
            if modern:
                check(native_encode([native_row(strip(r),prev,p)]) == frame, "Current native fields")
    check(chosen and bank == ([28,101] if modern else [28]), "Selection history")
    counts = (42,27,4) if modern else (16,20,165)
    check(references == dict(zip(("implicit","explicit","updates"),counts)), "Nova control counts")
    return chosen,tag,player,references,exact,different


def translate_order(r, mapped_target, word):
    src = r["m_data"]["TargetUnit"]
    tag = divmod(word,1<<22)
    check(r["_eventid"] == 27 and r["m_abil"] == dict(m_abilLink=551,m_abilCmdIndex=0,m_abilCmdData=None)
          and r["m_cmdFlags"] == 256 and type(r["m_sequence"]) is int and r["m_sequence"] > 0
          and r["m_unitGroup"] is None and r["m_otherUnit"] is None
          and src["m_snapshotUnitLink"] == 75 and divmod(src["m_tag"],1<<18) == tag
          and (src["m_targetUnitFlags"],src["m_timer"]) == (111,0)
          and mapped_target == dict(src,m_tag=word,m_snapshotUnitLink=112), "Changed Nova target")
    return dict(r,m_vector=None,m_data={"TargetUnit":mapped_target},m_abil=dict(r["m_abil"],m_abilLink=354))


def project(a):
    parent = read_parent(a.parent,BASE,INDEX,target_protocol())
    catalog(a.historical,a.stock,a.wells)
    receipt = report_file(a.observations/"greymane-unit-orders-98858.json",SPELLS)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        ref = pool.submit(observe,a.nova,a.reference_map,a.catalogs)
        caster = pool.submit(control,a.greymane)
        _,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        (ordinal,selection),tag,player,old_counts,_,_ = observe(a.source)
        _,_,_,current_counts,exact,different = ref.result()
        key,evidence = caster.result()
    check(key == ORDINARY and evidence == receipt["native"][key]
          and evidence["forms"]["Darkflight/256"] == 48, "Darkflight control")
    owners,peers,_,_,_,_,_,heroes,_,_ = geo
    p,tr,_,_,_,_,_,_,rows = physical(a.source)
    states = timeline(tr)
    _,raw,users,_,conflicts = windows(a.source,a.intervals)
    check(ordinal not in parent and tag in heroes and heroes[tag][:2] == (NOVA,(player,player))
          and living(tag,player,selection["_gameloop"],states,heroes,conflicts), "TEN activation")
    word = (tag[0]<<22)|tag[1]
    selected = dict(selection,m_delta=selection_delta(112,word))
    modes,_ = existing([(i,r,*obj) for i,r,obj in rows],parent)
    attempts = {i:(r,obj) for i,r,obj in rows if obj[0] == tag and i not in parent}
    histories,frames = history(p,raw)
    added = [(ordinal,selected)]
    withheld = 0
    for uid,items in histories.items():
        uses = Counter(r["m_sequence"] for _,r in items if r["_eventid"] in (27,103,104,105))
        for i,r,actor,anchor in selected_orders(items):
            if i not in attempts:
                continue
            old,obj = attempts[i]
            check(old == r and i > ordinal and obj == (tag,NOVA,(player,player)), "TEN identity")
            if ability_mode(r,modes,{key:evidence}) != (354,256):
                withheld += 1
                continue
            t,seq = r["_gameloop"],r["m_sequence"]
            check(uses[seq] == 1 and not any(q["_eventid"] in (27,103,104,105)
                  and q["_userid"] == r["_userid"] and q["m_sequence"] == seq
                  for q in parent.values()), "Key collision")
            check(actor in heroes and heroes[actor][0] == "HeroGreymane" and anchor in parent
                  and mapped(actor,parent[anchor],uid) and living(actor,users[uid],t,states,heroes,conflicts)
                  and identity(t,(actor[0]<<18)|actor[1],states,owners,18) == (actor,*heroes[actor][:2]),
                  "Caster lifetime or owner")
            check(living(tag,player,t,states,heroes,conflicts)
                  and unchanged_position(peers[tag,t],r["m_data"]["TargetUnit"]), "Nova lifetime or XYZ")
            prev,frame = frames[i]
            check(encode_physical(p,r,prev) == frame, "Original ability")
            snap = resolve(r,obj,geo,{(NOVA,112)},exact,different)
            added.append((i,translate_order(r,snap,word)))
    check(len(attempts) == 2 and withheld == 1 and len(added) == 2, "Nova coverage")
    target = target_protocol()
    events = [row for _,row in added]
    wire = encode_game_events(events,target)
    native = delta_rows(events,target)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in target.decode_replay_game_events(wire)] == events, "Native projection")
    ledger = json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in added],separators=(",",":")).encode()
    result = dict(source=SOURCE,source_game_sha256=SOURCE_GAME_SHA256,baseline=len(parent),build=98858,
                  map_sha256=WELLS,root=ROOT,control=REF,control_game_sha256=GAME,control_map=MAP,
                  greymane_control=key,selected_darkflight=evidence["forms"]["Darkflight/256"],
                  old_references=old_counts,current_references=current_counts,unit_links=[75,112],
                  rows=len(added),game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(ledger),
                  withheld_mode=withheld,execution_verified=False,synchronization_verified=False,
                  playback_verified=False,world_positions_recomputed=False)
    a.output.mkdir()
    (a.output/"game-inputs.private.bin").write_bytes(wire)
    (a.output/"ordinals.private.json").write_bytes(ledger)
    (a.output/"receipt.json").write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","intervals","observations",
                 "historical","stock","parent","output","greymane","nova","reference_map"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(project(cli.parse_args())["game_sha256"])
