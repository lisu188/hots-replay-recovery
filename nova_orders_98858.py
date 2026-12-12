"""Reconstruct complete Nova-targeted orders outside the 26,125-event baseline."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from common_attack_orders_98858 import ORDINARY, resolve
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import living, mapped, selected_orders, unchanged_position
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from nova_selection_98858 import NOVA, REF, observe, require_selection, selection_delta
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_inputs_98858 import emit
from unit_issues_98785 import identity
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

BASE = (271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX = (432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")
SELECTION = "beaf2ba5bed38494997e3086304aea3da74c03d53730c4711a77f8a33f4361de"
CONTROLS = {
    ORDINARY: (1273855, (26,)),
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892": (1246978,(261,387)),
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd": (1306615,(269,)),
}
# Legacy link and flags -> current link, flags, required caster, same team.
MODES = {
    (None,0x100108): (None,0x80108,None,False),
    (31,256): (26,256,"HeroGreymane",False),
    (261,2097408): (261,1048832,"HeroBarbarian",False),
    (572,2097408): (387,1048832,"HeroKaelthas",False),
    (125,256): (269,256,"HeroFaerieDragon",True),
}


def command(r):
    a = r["m_abil"]
    link = a["m_abilLink"] if a else None
    if (r["_eventid"] != 27 or r["m_otherUnit"] is not None or r["m_unitGroup"] is not None
            or r.get("m_vector") is not None or set(r["m_data"]) != {"TargetUnit"}
            or type(r["m_sequence"]) is not int or r["m_sequence"] <= 0
            or (a is not None and a != dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None))):
        return None
    return link,r["m_cmdFlags"]


def convert(r, snap, mode):
    link,flags,_,_ = mode
    src = r["m_data"]["TargetUnit"]
    index,generation = divmod(src["m_tag"],1<<18)
    check(MODES.get(command(r)) == mode and src["m_snapshotUnitLink"] == 75
          and (src["m_targetUnitFlags"],src["m_timer"]) == (111,0)
          and {delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)} == {flags}
          and snap == dict(src,m_tag=(index<<22)|generation,m_snapshotUnitLink=112), "Changed order")
    ability = None if link is None else dict(r["m_abil"],m_abilLink=link)
    return dict(r,m_data={"TargetUnit":snap},m_abil=ability,m_cmdFlags=flags,m_vector=None)


def teams(slots,tr):
    return {e["m_playerId"]:slots[e["m_slotId"]]["m_teamId"] for e in tr if e["_eventid"] == 9}


def nova_modes(path):
    p = target_protocol()
    pinned(path,675454,REF)
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,owners = timeline(tr),OwnerHistory(tr)
    counts = Counter()
    for r,prev,frame in iter_frames(p,raw):
        if r["_eventid"] != 27 or command(r) not in ((None,0x80108),(26,256)):
            continue
        src = r["m_data"]["TargetUnit"]
        if src["m_snapshotUnitLink"] != 112:
            continue
        obj = identity(r["_gameloop"],src["m_tag"],states,owners,22)
        if not obj:
            continue
        check(obj[1] == NOVA and tuple(src[f] for f in OWNER_FIELDS) == obj[2]
              and (src["m_targetUnitFlags"],src["m_timer"]) == (111,0)
              and encode_physical(p,r,prev) == native_encode([native_row(r,prev,p)]) == frame,
              "Nova mode witness")
        counts[command(r)] += 1
    check(counts == {(None,0x80108):42,(26,256):8}, "Nova implicit or attack count")


def verify_modes(job):
    key,path = job
    size,links = CONTROLS[key]
    pinned(path,size,key)
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = h["m_version"]
        check([v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]] == [98858]*3
              and h["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Control build")
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        raw = read_member(arc,"replay.game.events")
    side,states,owners = teams(slots,tr),timeline(tr),OwnerHistory(tr)
    users = {e["m_userId"]:e["m_playerId"] for e in tr if e["_eventid"] == 9}
    expected = {(n,f):(caster,ally) for n,f,caster,ally in MODES.values() if n in links}
    actors = {u for u in users if any(s.get("m_userId") == u and s.get("m_hero")
              and "Hero"+s["m_hero"].decode() in {c for c,_ in expected.values()}
              and s["m_control"] == 2 and not s["m_observe"] for s in slots)}
    selection,counts = defaultdict(set),Counter()
    for r,prev,frame in iter_frames(p,raw):
        u,t,k = r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if u not in actors:
            continue
        if k in (25,29,101,102):
            selection[u] = None
        if k == 28 and r["m_controlGroupId"] == 10:
            delta = r["m_delta"]
            if selection[u] is not None or delta["m_removeMask"] == {"ZeroIndices":[]}:
                survivors = remove_items(sorted(selection[u] or ()),delta["m_removeMask"])
                selection[u] = set(survivors).union(delta["m_addUnitTags"])
        if k != 27 or command(r) not in expected or not selection[u] or len(selection[u]) != 1:
            continue
        caster,ally = expected[command(r)]
        actor = identity(t,next(iter(selection[u])),states,owners,22)
        src = r["m_data"]["TargetUnit"]
        obj = identity(t,src["m_tag"],states,owners,22)
        if (not actor or actor[1] != caster or actor[2][0] != users[u] or not obj
                or not obj[1].startswith("Hero") or obj[2][0] not in side or obj[2][0] == users[u]
                or (side[users[u]] == side[obj[2][0]]) != ally
                or obj[2] != tuple(src[f] for f in OWNER_FIELDS)
                or (src["m_targetUnitFlags"],src["m_timer"]) != (111,0)):
            continue
        check(encode_physical(p,r,prev) == native_encode([native_row(r,prev,p)]) == frame, "Control wire")
        counts[command(r)[0]] += 1
    check(set(counts) == set(links), "Missing selected-caster mode")
    return key,dict(game_sha256=digest(raw),counts=dict(counts))


def project(a):
    pinned(a.source,635140,SOURCE)
    parent = read_parent(a.parent,BASE,INDEX,target_protocol())
    check(len(parent) == 26125,"Baseline count")
    receipt = report_file(a.observations/"nova-selection-98858.json",SELECTION)
    files = {digest(f.read_bytes()):f for f in a.references}
    check(files.keys() == CONTROLS.keys() and len(a.references) == 3, "Control set")
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        ref = pool.submit(observe,a.nova,a.reference_map,a.catalogs)
        typed = pool.submit(nova_modes,a.nova)
        tasks = [pool.submit(verify_modes,item) for item in files.items()]
        binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        _,_,_,counts,exact,different = ref.result()
        typed.result()
        controls = dict(job.result() for job in tasks)
    check(receipt["control"] == REF and receipt["current_references"] == counts
          and receipt["map_sha256"] == binding["map_sha256"] == WELLS, "Nova evidence")
    owners,peers,_,_,_,_,_,heroes,_,_ = geo
    p,raw,users,_,conflicts = windows(a.source,a.intervals)
    check(digest(raw) == SOURCE_GAME_SHA256, "Game digest")
    with closing(MPQArchive(a.source)) as arc:
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    states,side = timeline(tr),teams(slots,tr)
    tag, = [tag for tag,data in heroes.items() if data[0] == NOVA]
    pair = heroes[tag][1]
    uid, = [u for u,player in users.items() if player == pair[0]]
    histories,frames = history(p,raw)
    selection, = [(i,r) for i,r in histories[uid] if r["_eventid"] in (25,28,29,101,102)]
    anchor,row = selection
    old_word,new_word = (tag[0]<<18)|tag[1],(tag[0]<<22)|tag[1]
    require_selection(row,uid,states[tag][0][0],75,old_word)
    check(parent[anchor] == dict(row,m_delta=selection_delta(112,new_word)), "Translated selection")
    observed,held,issued,added = Counter(),Counter(),Counter(),[]
    used = {(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values()
            if r["_eventid"] in (27,103,104,105)}
    for user,items in histories.items():
        uses = Counter(r["m_sequence"] for _,r in items if r["_eventid"] == 27)
        for i,r,actor,prior in selected_orders(items):
            src = r["m_data"].get("TargetUnit")
            if not src:
                continue
            mode = MODES.get(command(r))
            if i in parent and mode:
                check(command(parent[i]) == mode[:2] and parent[i]["m_sequence"] == r["m_sequence"]
                      and parent[i]["_gameloop"] == r["_gameloop"] and parent[i]["_userid"] == r["_userid"],
                      "Different baseline mode")
                observed[mode[0]] += 1
            if src["m_tag"] != old_word:
                continue
            t,seq = r["_gameloop"],r["m_sequence"]
            prev,frame = frames[i]
            check(i > anchor and encode_physical(p,r,prev) == frame, "Source frame")
            issued["explicit" if r["m_abil"] else "implicit"] += 1
            if i in parent:
                check((r["m_abil"] or {}).get("m_abilLink") == 551, "Unexpected overlap")
                held["baseline_darkflight"] += 1
                continue
            if not mode:
                held["outside_witnessed_modes"] += 1
                continue
            _,_,caster,ally = mode
            if uses[seq] != 1 or (user,seq) in used:
                held["issue_key_reuse"] += 1
                continue
            check(actor in heroes and prior in parent and mapped(actor,parent[prior],user)
                  and (caster is None or heroes[actor][0] == caster)
                  and (side[pair[0]] == side[users[user]]) == ally and users[user] != pair[0]
                  and living(actor,users[user],t,states,heroes,conflicts)
                  and identity(t,(actor[0]<<18)|actor[1],states,owners,18) == (actor,*heroes[actor][:2]),
                  "Actor, selection or team")
            obj = identity(t,old_word,states,owners,18)
            check(obj == (tag,NOVA,pair) and living(tag,pair[0],t,states,heroes,conflicts), "Target life")
            if not unchanged_position(peers[tag,t],src):
                held["coordinate_conflict"] += 1
                continue
            snap = resolve(r,obj,geo,{(NOVA,112)},exact,different)
            added.append((i,convert(r,snap,mode)))
    check(observed == {None:267,26:45,261:56,387:30,269:9}, "Parent mappings")
    check(issued == {"implicit":16,"explicit":20} and held.total()+len(added) == issued.total(), "Census")
    totals = Counter(str(command(r)[0] or "implicit") for _,r in added)
    check(totals == {"implicit":12,"26":7,"261":3,"387":2,"269":1}, "Nova eligible orders")
    result = dict(source=SOURCE,source_game_sha256=SOURCE_GAME_SHA256,baseline=len(parent),build=98858,
                  root=ROOT,map_sha256=WELLS,source_orders=issued,excluded=held,by_current_link=totals,
                  selection_control=REF,physical_mode_controls=controls,execution_verified=False,
                  world_positions_recomputed=False,synchronization_verified=False,playback_verified=False,
                  **emit(sorted(added),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","intervals","observations",
                 "parent","output","nova","reference_map"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=3,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(project(cli.parse_args())["game_sha256"])
