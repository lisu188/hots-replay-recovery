"""Read the 43 projected spell attempts against independent 98858 physical controls."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from audit_fractional_unit_orders_98858 import on_slope
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from fractional_spell_orders_98858 import BASE,LEDGER,kael,greymane,brightwing
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_issues_98785 import identity
from well_resources_98785 import WELLS

REFERENCES = kael.CONTROLS | greymane.CONTROLS | brightwing.PATCH
LINKS = {572:387,551:354,555:357,125:269,126:270,410:186}
ACTORS = {387:"HeroKaelthas",354:"HeroGreymane",357:"HeroGreymane",
          269:"HeroFaerieDragon",270:"HeroFaerieDragon",186:"HeroFaerieDragon"}


def recording(pair):
    key,path = pair
    old = key == SOURCE
    pinned(path,635140 if old else REFERENCES[key],key)
    p = load_protocol(41810) if old else target_protocol()
    bits = 18 if old else 22
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]] == [41810 if old else 98858]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Replay build or root")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
    setup = history(tr)[0]
    team = {setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    casters = {s["m_userId"] for s in slots if s.get("m_hero") in (b"Kaelthas",b"Greymane",b"FaerieDragon")
               and s["m_control"]==2 and not s["m_observe"]}
    states, owned = timeline(tr),OwnerHistory(tr)
    selected, peers = defaultdict(set),defaultdict(set)
    typed, modes = Counter(), Counter()
    rows = []
    for i,(r,before,frame) in enumerate(iter_frames(p,raw)):
        u,t,k = r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if k==28 and u in casters:
            check(r["m_controlGroupId"]==10, "Unrecognized caster selection")
            d=r["m_delta"]
            selected[u]=set(remove_items(sorted(selected[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        snap = r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if not snap:
            continue
        if old:
            peers[t,snap["m_tag"]].add((u,tuple(snap["m_snapshotPoint"][c] for c in "xyz")))
        if k!=27 or not r["m_abil"] or (snap["m_targetUnitFlags"],snap["m_timer"])!=(111,0):
            continue
        target = identity(t,snap["m_tag"],states,owned,bits)
        if not target or target[2]!=tuple(snap[c] for c in OWNER_FIELDS):
            continue
        tag,name,pair = target
        if not name.startswith("Hero"):
            continue
        if not old:
            check(encode_game_events([native_row(r,before,p)])==frame,"Native typed order")
        typed[name,snap["m_snapshotUnitLink"]]+=1
        link = r["m_abil"]["m_abilLink"]
        target_link = LINKS.get(link) if old else link
        if target_link not in ACTORS or len(selected[u])!=1 or u not in setup:
            continue
        owner = setup[u][1]
        tag0, = selected[u]
        state = at(states.get(divmod(tag0,1<<bits),()),t)
        if not state or state[0]>=t or state[1:]!=(ACTORS[target_link],owner,True):
            continue
        if pair[0] not in team or owner==pair[0] or (team[owner]==team[pair[0]])!=(target_link in (269,270)):
            continue
        if r["m_abil"]!=dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None) or any(
                r.get(f) is not None for f in ("m_unitGroup","m_vector","m_otherUnit")):
            continue
        check(encode_physical(p,r,before)==frame,"Source frame")
        modes[target_link,r["m_cmdFlags"]]+=1
        if old:
            rows.append((i,r,name))
    if old:
        rows=[(i,r,name,{pos for u,pos in peers[r["_gameloop"],r["m_data"]["TargetUnit"]["m_tag"]]
                         if u!=r["_userid"]["m_userId"]}) for i,r,name in rows]
    return modes,typed,rows


def verify(results, wells, baseline, output):
    pinned(baseline/"game-inputs.private.bin",*BASE)
    occupied = {i for i,t,k in json.loads(pinned(baseline/"ordinals.private.json",*LEDGER))}
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc,"t3SyncHeightMap")
    modes = sum((x[0] for x in results[1:]),Counter())
    types = sum((x[1] for x in results[1:]),Counter())
    expected, ledger = [], []
    current, last = target_protocol(),0
    cohort = Counter()
    coverage = {}
    for i,r,name,others in results[0][2]:
        if i in occupied:
            continue
        snap = r["m_data"]["TargetUnit"]
        xyz = tuple(snap["m_snapshotPoint"][k] for k in "xyz")
        if (others and others!={xyz}) or not on_slope(grid,xyz):
            continue
        ability = LINKS[r["m_abil"]["m_abilLink"]]
        flags = {256:256,2097408:1048832}[r["m_cmdFlags"]]
        if not modes[ability,flags]:
            continue
        candidates = {link for (hero,link),count in types.items() if count and hero==name}
        if not candidates:
            continue
        link, = candidates
        check({h for h,k in types if k==link}=={name},"Nonunique current label")
        slot,generation = divmod(snap["m_tag"],1<<18)
        t = r["_gameloop"]
        target = dict(snap,m_snapshotUnitLink=link,m_tag=(slot<<22)|generation)
        projected = dict(r,m_data={"TargetUnit":target},m_cmdFlags=flags,m_vector=None,
                         m_abil=dict(r["m_abil"],m_abilLink=ability))
        expected.append(native_row(projected,last,current))
        ledger.append([i,t,27])
        cohort[name]+=1
        coverage[f"{ability}/{flags}"] = modes[ability,flags]
        last=t
    index = (output/"ordinals.private.json").read_bytes()
    check(json.loads(index)==ledger and len(ledger)==43,"Direct source set differs")
    wire = (output/"game-inputs.private.bin").read_bytes()
    check(encode_game_events(expected)==wire and [item.event for item in iter_game_events(wire)]==expected,
          "Full target payload differs")
    return dict(rows=len(ledger),targets=cohort,controls=len(REFERENCES),typed_physical_modes=coverage,
                wire_sha256=digest(wire),ledger_sha256=digest(index))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("source","wells","parent","output"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("references",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args()
    files={digest(f.read_bytes()):f for f in args.references}
    check(set(files)==set(REFERENCES) and len(files)==len(args.references),"Wrong native controls")
    with ProcessPoolExecutor(args.workers) as pool:
        results=list(pool.map(recording,[(SOURCE,args.source),*sorted(files.items())]))
    print(json.dumps(verify(results,args.wells,args.parent,args.output),indent=2,sort_keys=True))
