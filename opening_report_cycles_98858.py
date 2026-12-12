"""Infer symbolic sound roles from the other participants and verify withheld physical reports."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, ROOT_KEY, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from opening_sound_roles import STOCK
from protocol_loader import load_protocol
from single_prefix_98858 import REPORT


def order(historical, common):
    players = list(range(1,11))
    if common:
        players.insert(10 if historical else 0,0)
    return players


def fit(first, historical, held):
    """No measurement from the withheld player is used to infer handles."""
    solutions = []
    for common in (False,True):
        visit = order(historical,common)
        result = {}
        for player,words in first.items():
            if player==held:
                continue
            roles = visit if len(words)==len(visit) else [i for i in visit if i!=player]
            if len(roles)!=len(words) or any(result.setdefault(r,w)!=w for r,w in zip(roles,words)):
                break
        else:
            if len(result)==len(visit)==len(set(result.values())):
                solutions.append(result)
    check(len(solutions)==1,"No unique assignment from the other reporters")
    return solutions[0]


def validate_cycles(by_player,historical):
    first = {}
    check(len(by_player)>=9 and set(by_player)<=set(range(1,11)), "Insufficient reporter coverage")
    for player,rows in by_player.items():
        series = [r[7] for r in rows]
        check(series and series[0] in series[1:], "No repeat for first word")
        first[player] = series[:series.index(series[0],1)]
    consensus = None
    tests = []
    for player,rows in sorted(by_player.items()):
        roles = fit(first,historical,player)
        check(consensus is None or consensus==roles,"Held-out trials disagree")
        consensus = roles
        visit = order(historical,0 in roles)
        candidates = []
        for include in (False,True):
            expected = [roles[r] for r in visit if include or r!=player]*2
            if [r[7] for r in rows[:len(expected)]]==expected:
                candidates.append((include,expected))
        check(len(candidates)==1,"Neither or both two-cycle templates match")
        include,expected = candidates[0]
        check(rows[0][1]==rows[len(expected)-1][1],"A repeated batch spans ticks")
        tests.append((player,include,expected))
    return consensus,tests


def load(path,key,build,member,full=False):
    check(digest(path.read_bytes())==key, "Different recording")
    historical = build==41810
    p = load_protocol(41810) if historical else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = header["m_version"]
        check(v["m_build"]==v["m_baseBuild"]==header["m_dataBuildNum"]==build, "Different build")
        if not historical:
            expected_root = ROOT if build==98858 else ROOT_KEY
            check(header["m_ngdpRootKey"]["m_data"].hex()==expected_root,"Different root")
        details = p.decode_replay_details(read_member(arc,"replay.details"))
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tracker = read_member(arc,"replay.tracker.events")
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==member, "Different physical member")
    players,packs = {},{}
    for r in p.decode_replay_tracker_events(tracker):
        if r["_gameloop"]>0:
            break
        if r["_eventid"]==9 and r["m_userId"] is not None:
            uid,player = r["m_userId"],r["m_playerId"]
            slot = slots[r["m_slotId"]]
            check(uid not in players and slot["m_userId"]==uid and slot["m_observe"]==0,
                  "Non-unique reporter or slot mismatch")
            players[uid] = player
            packs[player] = slot.get("m_announcerPack") in (b"NoAnnouncerPack",b"LadyofThorns")
    check(len(players)==10 and set(players.values())==set(range(1,11)), "Unexpected reporter mapping")
    reports = []
    prior = offset = 0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        tick = r["_gameloop"]
        if not full and tick>320:
            break
        n,pad = divmod(r["_bits"],8)
        check(not pad and n and offset+n<=len(raw), "Unaligned physical frame")
        if r["_eventid"]==46:
            frame = raw[offset:offset+n]
            uid = r["_userid"]["m_userId"]
            if historical:
                encoded = encode_game_events([dict(r,_gameloop=tick-prior)],p)
            else:
                encoded = native_encode([native_row(r,prior,p)])
            check(encoded==frame, "Frame round trip differs")
            reports.append([i,tick,uid,players[uid],prior,offset,n,r["m_sound"]])
        prior,offset = tick,offset+n
    if full:
        check(offset==len(raw) and i+1==104257,"Source not exhausted")
    return reports,details["m_cacheHandles"][-1][8:].hex(),packs,raw


def group(reports):
    grouped = defaultdict(list)
    for r in reports:
        if r[1]<=320:
            grouped[r[3]].append(r)
    return grouped


def measure(job):
    key,path,build,member,cohort = job
    reports,map_digest,packs,raw = load(path,key,build,member)
    grouped = group(reports)
    roles,trials = validate_cycles(grouped,False)
    p = target_protocol()
    stats = Counter()
    for player,include,expected in trials:
        rows = grouped[player]
        for row,prediction in zip(rows,expected):
            _,tick,uid,_,prev,offset,n,_ = row
            event, = p.decode_replay_game_events(raw[offset:offset+n])
            check(event["_userid"]["m_userId"]==uid and event["_gameloop"]==tick-prev,
                  "Inconsistent frame metadata")
            event.update(m_sound=prediction,_gameloop=tick)
            check(native_encode([native_row(event,prev,p)])==raw[offset:offset+n],
                  "Predicted role differs from actual bytes")
            stats["matched_frames"]+=1
        stats["reporters"]+=1
        stats["include_own"]+=int(include)
        stats["noncontiguous"]+=int(rows[len(expected)-1][0]-rows[0][0]+1!=len(expected))
        stats["default_pack"]+=int(packs[player])
        stats["default_included"]+=int(packs[player] and include)
        if 0 in roles:
            stats["shared_reporters"]+=1
            stats["shared_twice"]+=int(sum(r[7]==roles[0] for r in rows)==2)
    ascending = all(roles[6+i]==roles[6]+i and roles[6+i]>>16==1 for i in range(5))
    return key,dict(group=cohort,build=build,map_digest=map_digest,common=0 in roles,
                    distinct=len(roles),suffix=ascending,stats=stats,
                    roles_sha256=digest(json.dumps(roles,sort_keys=True).encode()))


def audit(paths,previous,workers):
    check(digest(previous.read_bytes())==REPORT,"Different reference measurements")
    meta = json.loads(previous.read_bytes())["controls"]
    files = json.loads(paths.read_bytes())
    check(set(files)==set(meta)|{SOURCE} and len(meta)==75,"Wrong recording list")
    jobs = []
    for key,v in sorted(meta.items()):
        if v["group"]=="41810":
            continue
        build = 98785 if v["group"]=="98785" else 98858
        jobs.append((key,Path(files[key]),build,v["game"],v["group"]))
    check(len({j[3] for j in jobs})==len(jobs)==71,"Incomplete or repeated series")
    with ProcessPoolExecutor(workers) as pool:
        cases = dict(pool.map(measure,jobs))
    groups = {}
    for name,predicate in (("current",lambda v:v["build"]==98858),
                           ("current_dragon",lambda v:v["build"]==98858 and v["map_digest"]==STOCK),
                           ("additional12",lambda v:v["group"]=="holdout"),
                           ("prior",lambda v:v["build"]==98785)):
        rows = [v for v in cases.values() if predicate(v)]
        keys = sorted({k for row in rows for k in row["stats"]})
        groups[name] = dict(files=len(rows),with_shared=sum(r["common"] for r in rows),
                            suffix=sum(r["suffix"] for r in rows),
                            **{k:sum(r["stats"][k] for r in rows) for k in keys})
    return dict(control_pin=REPORT,through_loop=320,groups=groups,controls=cases)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","previous","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = audit(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["groups"])
