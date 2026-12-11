"""Score unchanged same-user sequence references and bounded predictions for unit updates."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from bounded_point_sequences_98858 import BREAKS, FAMILY
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from encoders import encode_game_events as named_encode
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_issues_98785 import identity, stock_anchors, lifetime_ends

GROUPS_PIN = "26060e1130605019c64c2b8faa987d4f54ddc22f2a5545f19a875098afeb81a6"
HISTORICAL = ("7efa1c335816eebe802747ae4b16252ed22fcd8387b09d24b115b2917542b52a",
              "2fca3c78d0e459d4452e3fb1f41ff3fce22b9c1f8f113019389195ff171bf618",
              "8c4fb83989b528ea3227f6c97758293d1f650e33caa3d38c6a2a84d27ab0850d",
              "9fe40a6e9ce43228d1b3a3004c3a6a23dac5069f07bcfe2ceefdadc686e6105a")


def issue_class(row):
    shape = next(iter(row["m_data"]))
    return ("ordinary_" if row["m_abil"] is None else "ability_") + shape


def hypotheses(items):
    """Keep predictions blind to the unit update's optional sequence field."""
    starts = [i for i,(_,r,_,_) in enumerate(items) if r["_eventid"] in BREAKS or r["_eventid"] == 27]
    busy = Counter(r["_gameloop"] for _,r,_,_ in items)
    issuers = defaultdict(list)
    for j,left in enumerate(starts):
        i, cmd, _, _ = items[left]
        if cmd["_eventid"] != 27:
            issuers.clear()
            continue
        seq = cmd["m_sequence"]
        issuers[seq].append(i)
        right = starts[j+1] if j+1 < len(starts) else len(items)
        nxt = items[right][1] if right < len(items) else None
        consecutive = nxt and nxt["_eventid"] == 27 and nxt["m_sequence"] == seq+1
        bracket = items[left+1:right]
        until_close = bracket[:-1] if bracket and bracket[-1][1]["_eventid"]==103 and bracket[-1][1]["m_state"]==0 else bracket
        clean = bool(until_close) and all(r["_eventid"]==105 for _,r,_,_ in until_close)
        first = bracket[0][1] if bracket else None
        paired = first and first["_eventid"]==105 and first["_gameloop"]==cmd["_gameloop"] and busy[cmd["_gameloop"]]==2
        category = issue_class(cmd)
        prefix = True
        open_updates = True
        for n,(ix,r,prev,frame) in enumerate(bracket):
            if r["_eventid"] != 105:
                prefix = False
                if r["_eventid"] != 104:
                    open_updates = False
                continue
            labels = []
            if len(issuers[seq])==1:
                labels.append(category+"/latest")
                if open_updates and consecutive:
                    labels.append(category+"/consecutive_open_updates")
                if prefix and consecutive and clean:
                    labels.append(category+"/consecutive_units")
                    if paired and (n==0 or busy[r["_gameloop"]]==1):
                        labels.append(category+"/paired_then_units")
                if paired and n==0:
                    labels.append(category+"/same_loop_pair")
            yield ix,r,prev,frame,i,seq,labels,issuers


def scan(case):
    path, key, build, stock = case
    old = build == 41810
    p = load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==key, "Unknown replay")
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([head["m_version"]["m_build"],head["m_version"]["m_baseBuild"],head["m_dataBuildNum"]] == [build]*3,
              "Build fields disagree")
        if not old:
            check(head["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        wire = read_member(arc,"replay.game.events")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states, owners = timeline(tracker), OwnerHistory(tracker)
    anchors = stock_anchors(stock,tracker) if key in EXPECTED else {}
    ends = lifetime_ends(tracker,anchors)
    commands = defaultdict(list)
    by_i = {}
    snapshots = Counter()
    geometries = Counter()
    optional = Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(p,wire)):
        if r["_eventid"] in FAMILY | BREAKS:
            commands[r["_userid"]["m_userId"]].append((i,r,prev,frame))
        if r["_eventid"] == 27:
            by_i[i] = issue_class(r)
        if r["_eventid"] != 105:
            continue
        tgt,tick = r["m_target"],r["_gameloop"]
        optional["absent" if r["m_sequence"] is None else "present"] += 1
        live = identity(tick,tgt["m_tag"],states,owners,18 if old else 22)
        if not live or live[2] != tuple(tgt[k] for k in OWNER_FIELDS):
            continue
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame, "Labelled native snapshot differs")
        tag, name, pair = live
        role = (name,tgt["m_snapshotUnitLink"],tgt["m_targetUnitFlags"],tgt["m_timer"])
        snapshots[role] += 1
        xyz = tuple(tgt["m_snapshotPoint"][k] for k in "xyz")
        if tag in anchors and tick < ends.get(tag,tick+1) and anchors[tag]==(xyz,name):
            geometries[role] += 1
    scores = defaultdict(Counter)
    proposals = {}
    for items in commands.values():
        for i,r,prev,frame,issuer,seq,labels,issuers in hypotheses(items):
            actual = r["m_sequence"]
            status = "absent" if actual is None else "match" if actual==seq else "different"
            for label in labels:
                scores[label][status] += 1
            recorded = issuers.get(actual,[]) if actual is not None else []
            direct = recorded[0] if len(recorded)==1 else None
            if direct is not None:
                scores["recorded/"+by_i[direct]]["match"] += 1
            if not labels and direct is None:
                continue
            check(named_encode([{**r,"_gameloop":r["_gameloop"]-prev}],p)==frame, "Physical update frame differs")
            if not old:
                check(native_encode([native_row(r,prev,p)])==frame, "Independent native frame differs")
            if old:
                proposals[i] = (r,issuer,seq,labels,direct,by_i.get(direct),digest(frame))
    return dict(sha256=key,build=build,scores=scores,optional=optional,
                snapshots=[[list(k),v] for k,v in sorted(snapshots.items())],
                geometries=[[list(k),v] for k,v in sorted(geometries.items())]), proposals


def current(case):
    return scan(case)[0]


def cohorts(prior):
    raw=prior.read_bytes().replace(b"\r\n",b"\n")
    check(digest(raw)==GROUPS_PIN,"Unexpected independent control cohorts")
    groups=[set(group) for group in json.loads(raw)["control_groups"]]
    check([len(g) for g in groups]==[14,7,10] and len(set.union(*groups))==31,"Cohorts overlap")
    return groups


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("prior",type=Path)
    cli.add_argument("stock",type=Path)
    cli.add_argument("references",nargs=31,type=Path)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("--history",required=True,type=Path,nargs=4)
    cli.add_argument("--history-out",required=True,type=Path)
    args=cli.parse_args()
    old,train,test=cohorts(args.prior)
    cases=[]
    for path in args.references:
        key=digest(path.read_bytes())
        cases.append((path,key,98785 if key in old else 98858,args.stock))
    check({key for _,key,_,_ in cases}==old|train|test,"Different physical controls")
    history={digest(path.read_bytes()):path for path in args.history}
    check(set(history)==set(HISTORICAL),"Different 41810 controls")
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports=sorted(pool.map(current,cases),key=lambda d:d["sha256"])
        historical=list(pool.map(current,[(history[key],key,41810,None) for key in HISTORICAL]))
    args.out.write_bytes((json.dumps(reports,separators=(",",":"))+"\n").encode())
    args.history_out.write_bytes(json.dumps(historical,separators=(",",":")).encode())
