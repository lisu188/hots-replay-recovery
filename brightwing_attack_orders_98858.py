"""Reconstruct selected Greymane attack attempts on primary Brightwing snapshots."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from common_attack_orders_98858 import observe, ORDINARY, resolve
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import (BBASE, BINDEX, BRIGHTWING, living, mapped, references,
                                       selected_orders, unchanged_position, wing_link)
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import groups, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import history
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit
from unit_issues_98785 import identity, terrain
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

MAP = "f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"
COMMON = "a4954811828960389cfa24e6792c7a304dbdf7f5cc10aec78930f646dfdee78e"
TYPED = {
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c": (943736, 1),
    "3b8e4755a42ef8797d4388d4507d238d141b0e7d5323b7f8dd25af4fa7ad4741": (1469895, 19),
}


def shape(r, ability, link):
    snap = r["m_data"].get("TargetUnit", {})
    return (r["_eventid"] == 27 and r["m_cmdFlags"] == 256
            and r["m_abil"] == dict(m_abilLink=ability, m_abilCmdIndex=0, m_abilCmdData=None)
            and type(r["m_sequence"]) is int and r["m_sequence"] > 0
            and r["m_unitGroup"] is None and r["m_otherUnit"] is None and r.get("m_vector") is None
            and snap.get("m_snapshotUnitLink") == link
            and snap["m_targetUnitFlags"] == 111 and snap["m_timer"] == 0)


def typed_control(job):
    key, path, stock = job
    size, count = TYPED[key]
    pinned(path, size, key)
    pinned(stock, 2228175, MAP)
    plane = terrain(stock)
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (98858,)*3
              and header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Control version")
        handles = p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"]
        check(handles[-1][8:].hex() == MAP, "Control map")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        body = read_member(arc,"replay.game.events")
    players = {r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"] == 9}
    sides = {r["m_playerId"]:slots[r["m_slotId"]]["m_teamId"] for r in tracker if r["_eventid"] == 9}
    owners, states = OwnerHistory(tracker), timeline(tracker)
    seen, attempts, selected = Counter(), [], set()
    for r, prev, frame in iter_frames(p, body):
        uid, t = r["_userid"]["m_userId"], r["_gameloop"]
        if r["_eventid"] == 28 and r["m_controlGroupId"] == 10:
            for group, word in groups(r["m_delta"]):
                obj = identity(t, word, states, owners, 22)
                if obj and obj[1] == BRIGHTWING:
                    check(obj[2][0] == players[uid] and group["m_unitLink"] == 470, "Control selection")
                    selected.add(obj[0])
        if r["_eventid"] != 27:
            continue
        token = uid, r["m_sequence"]
        seen[token] += 1
        snap = r["m_data"].get("TargetUnit")
        if (not snap or (r["m_abil"] or {}).get("m_abilLink") != 26 or r["m_cmdFlags"] != 256):
            continue
        obj = identity(t, snap["m_tag"], states, owners, 22)
        if not obj or obj[1] != BRIGHTWING:
            continue
        check(shape(r,26,470) and obj[0] in selected and obj[2] == tuple(snap[c] for c in OWNER_FIELDS)
              and sides[players[uid]] != sides[obj[2][0]], "Control identity or shape")
        x,y,z = [snap["m_snapshotPoint"][c] for c in "xyz"]
        check(z == heights(plane,x,y)[0]+4096, "Control Z")
        check(native_encode([native_row(r,prev,p)]) == encode_physical(p,r,prev) == frame, "Control frame")
        attempts.append(token)
    check(len(attempts) == count and all(seen[k] == 1 for k in attempts), "Control count or key")
    return key, dict(game_sha256=digest(body), orders=count)


def translate(r, new):
    check(shape(r,31,64), "Not a historical attack on Brightwing")
    src = r["m_data"]["TargetUnit"]
    index, recycle = divmod(src["m_tag"],1<<18)
    check(0 < index < 1024 and recycle > 0
          and new == dict(src,m_tag=(index<<22)|recycle,m_snapshotUnitLink=470), "Target mismatch")
    return dict(r, m_abil=dict(r["m_abil"],m_abilLink=26), m_vector=None, m_data={"TargetUnit":new})


def generate(a):
    pinned(a.source,635140,SOURCE)
    files = {digest(f.read_bytes()):f for f in a.references}
    check(set(files) == set(TYPED)|{ORDINARY} and len(a.references) == 3, "Control set")
    parent = read_parent(a.parent,BBASE,BINDEX,target_protocol())
    native = wing_link(a.observations,a.altitude or a.observations/"brightwing-altitude-98858.json",parent)
    common = report_file(a.observations/"common-attack-orders-98858.json",COMMON)
    check(common["source"] == SOURCE and common["map_sha256"] == WELLS, "Attack mapping")
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        typed = dict(pool.map(typed_control,[(key,files[key],a.stock) for key in TYPED]))
        greymane = pool.submit(observe,(ORDINARY,files[ORDINARY]))
        source = pool.submit(observe,(SOURCE,a.source))
        binding, geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        current = greymane.result()[2][26,"TargetUnit",256]
        old_count, physical = source.result()[2], source.result()[4]
    check(current == 362 and old_count[31,"TargetUnit",256] == 94, "Greymane witnesses")
    _,good,bad = references(a.observations,binding)
    owners,peers,_,_,_,_,_,heroes,_,_ = geo
    old,raw,users,_,conflicts = windows(a.source,a.intervals)
    check(digest(raw) == SOURCE_GAME_SHA256, "Original member")
    with closing(MPQArchive(a.source)) as arc:
        states = timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    histories,frames = history(old,raw)
    attempts = {i:(r,obj) for i,r,obj in physical if obj and obj[1] == BRIGHTWING}
    check(len(attempts) == 12 and not attempts.keys() & parent.keys(), "Source attempts")
    taken = {(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values()
             if r["_eventid"] in (27,103,104,105)}
    output = []
    for uid,items in histories.items():
        uses = Counter(r["m_sequence"] for _,r in items if r["_eventid"] in (27,103,104,105))
        for i,r,actor,anchor in selected_orders(items):
            if i not in attempts:
                continue
            old_row,obj = attempts[i]
            t,seq = r["_gameloop"],r["m_sequence"]
            check(old_row == r and uses[seq] == 1 and (uid,seq) not in taken, "Reused issue key")
            check(actor in heroes and heroes[actor][0] == "HeroGreymane" and anchor in parent
                  and mapped(actor,parent[anchor],uid), "Issuer selection")
            tag,_,pair = obj
            check(living(actor,users[uid],t,states,heroes,conflicts)
                  and living(tag,pair[0],t,states,heroes,conflicts), "Primary lifetime")
            check(identity(t,(actor[0]<<18)|actor[1],states,owners,18) == (actor,*heroes[actor][:2]),
                  "Issuer owner")
            check(unchanged_position(peers[tag,t],r["m_data"]["TargetUnit"]), "Contradictory position")
            snapshot = resolve(r,obj,geo,native,good,bad,brightwing=True)
            before, frame = frames[i]
            check(encode_physical(old,r,before) == frame, "Source frame")
            output.append((i,translate(r,snapshot)))
    check(len(output) == len(attempts), "Missing selected order")
    report = dict(source=SOURCE, source_game_sha256=SOURCE_GAME_SHA256, baseline=len(parent),
                  map_sha256=WELLS, build=98858, root=ROOT, typed_controls=typed, stock_map=MAP,
                  selected_greymane_controls=current, original_greymane_unit_orders=94,
                  ability_links=[31,26], unit_links=[64,470], z_offset=4096,
                  attack_execution_verified=False, synchronization_verified=False, playback_verified=False,
                  world_positions_recomputed=False, **emit(sorted(output),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","intervals","observations","stock","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=3,type=Path)
    cli.add_argument("--altitude",type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(generate(cli.parse_args())["game_sha256"])
