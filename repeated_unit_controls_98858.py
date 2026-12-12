"""Predict masked update and close references after a repeated ordinary unit order."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from literal_inputs_98785 import SOURCE, check, digest, native_row
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from repeated_order_controls_98858 import implicit_unit, masked, count
from single_prefix_98858 import REPORT
from unit_issues_98785 import identity


def windows(history):
    """Only keys on recorded issues remain visible in this history."""
    starts = [i for i,row in enumerate(history) if row[1]==27]
    counts = Counter(history[i][2] for i in starts)
    for before,i in zip(starts,starts[1:]):
        tick,_,key,point_flag,_ = history[i]
        left = history[i-1]
        if point_flag is not None or not key or counts[key]!=1:
            continue
        if left[1]!=103 or left[4]!=0 or tick<=left[0]:
            continue
        end = i+1
        while end<len(history) and history[end][1] in (104,105):
            end += 1
        if end+1>=len(history):
            continue
        close,right = history[end:end+2]
        if close[1]!=103 or close[4]!=0 or right[0]<=close[0] or right[1:3]!=(27,key+1):
            continue
        yield before,i,end,tick-left[0],right[0]-close[0],close[0]-tick,key


def decode(protocol,raw,row,user,frames,wire):
    _,tick,kind,seq,_,state,start,size,prior = row
    data = raw[start:start+size]
    frame, = protocol.decode_replay_game_events(data)
    check(frame["_eventid"]==kind and frame["_userid"]["m_userId"]==user and
          frame["_gameloop"]==tick-prior and frame["_bits"]==8*size and
          frame.get("m_sequence")==seq and frame.get("m_state")==state,"Wrong frame index")
    frames.append(native_row(frame,0,protocol))
    wire.extend(data)
    return frame


def inspect_unit(target,tick,states,owners):
    live = identity(tick,target["m_tag"],states,owners,22)
    if not live:
        return "unresolved",None
    if live[2]!=tuple(target[k] for k in OWNER_FIELDS):
        return "other_owners",None
    return "grounded",live[1]


def score(job):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],"Different control")
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
        tracker = read_member(arc,"replay.tracker.events")
    check(digest(raw)==meta["game"],"Different physical member")
    events = list(p.decode_replay_tracker_events(tracker))
    states,owners = timeline(events),OwnerHistory(events)
    bins,examples = {},{}
    frames,wire = [],bytearray()
    counters = Counter()
    times = defaultdict(Counter)
    for user,items in users.items():
        uid = int(user)
        for before,i,end,g1,g2,duration,expected in windows(masked(items)):
            previous,issue = items[before],items[i]
            if not implicit_unit(raw,issue,uid):
                continue
            if previous[4]==0x80108:
                physical(raw,previous,uid,False)
                prior = "P"
            elif implicit_unit(raw,previous,uid):
                prior = "U"
            else:
                continue
            physical(raw,items[i-1],uid,False)
            physical(raw,items[end],uid,False)
            decode(p,raw,items[end+1],uid,frames,wire)
            start = decode(p,raw,issue,uid,frames,wire)
            first = start["m_data"]["TargetUnit"]
            status,old_name = inspect_unit(first,issue[1],states,owners)
            counters["issue_"+status] += 1
            last,kind,ordinal = first,27,issue[0]
            points = units = exact = switches = wrong_p = wrong_u = 0
            for record in items[i+1:end]:
                row = decode(p,raw,record,uid,frames,wire)
                if record[2]==104:
                    points += 1
                    wrong_p += record[3]!=expected
                    kind = 104
                    continue
                units += 1
                wrong_u += record[3]!=expected
                unit = row["m_target"]
                status,name = inspect_unit(unit,record[1],states,owners)
                counters["update_"+status] += 1
                same_tag = unit["m_tag"]==last["m_tag"]
                exact += unit==first
                switches += not same_tag
                what = "identical" if unit==last else "changed" if same_tag else "switch"
                counters[f"{kind}_to_105_{what}"] += 1
                counters[what+"_both_nonzero"] += bool(unit["m_tag"] and last["m_tag"])
                counters[what+"_both_zero"] += not (unit["m_tag"] or last["m_tag"])
                counters[what+"_zero_tag_flags175"] += unit["m_tag"]==0 and unit["m_targetUnitFlags"]==175
                examples.setdefault(f"{kind}_to_105_{what}",[issue[0],ordinal,record[0]])
                if name is not None and old_name is not None:
                    counters[what+"_both_grounded"] += 1
                    counters[what+"_tracker_type_change"] += name!=old_name
                for field in ("m_snapshotUnitLink","m_snapshotPoint","m_targetUnitFlags","m_timer"):
                    counters[what+"_different_"+field] += unit[field]!=last[field]
                counters[what+"_different_owners"] += any(unit[k]!=last[k] for k in OWNER_FIELDS)
                last,old_name,kind,ordinal = unit,name,105,record[0]
            if points:
                shape = "M" if units else "P"
            elif units:
                shape = "R" if exact==units else "U" if switches else "S"
            else:
                shape = "Z"
            cell = f"{prior}{min(3,g1)}{min(3,g2)}{min(3,duration)}{shape}"
            bad = items[end][3]!=expected
            count(bins,cell,[1,points,units,switches,exact,wrong_p,wrong_u,int(bad),
                             int(bool(wrong_p or wrong_u or bad))])
            times[shape][duration] += 1
            if wrong_p or wrong_u or bad:
                for r in items[i+1:end+1]:
                    if r[3]!=expected:
                        examples.setdefault("error_"+cell+"_"+str(r[2]),[issue[0],r[0],expected,r[3]])
    check(native_encode(frames)==wire,"Different native encoding")
    return key,dict(build=build,game=meta["game"],tracker=digest(tracker),scores=bins,
                    transitions=counters,examples=examples),times


def summarize(results):
    controls,totals = {},{}
    times = defaultdict(Counter)
    changes = Counter()
    for key,case,observations in results:
        controls[key] = case
        changes.update(case["transitions"])
        for shape,hist in observations.items():
            times[shape].update(hist)
        for cell,delta in case["scores"].items():
            prior,g1,g2,duration,shape = cell
            for a in range(1,int(g1)+1):
                for b in range(1,int(g2)+1):
                    for category in ("any",shape):
                        count(totals,f"{a}/{b}/{category}",delta)
    return dict(controls=controls,transitions=changes,close_delay=times,summary=totals,
                builds=Counter(case["build"] for case in controls.values()))


def measure(paths,original,additional,fresh,holdout,previous,workers):
    files = json.loads(paths.read_bytes())
    report = previous.read_bytes()
    check(digest(report)==REPORT,"Different reference inventory")
    records = json.loads(report)["controls"]
    check(records.keys()|{SOURCE}==files.keys() and SOURCE not in records,"Unexpected inventory")
    result = dict(inventory=REPORT)
    games = set()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for label in ("development","validation"):
            jobs = []
            for key,proof in sorted(records.items()):
                group = proof["group"]
                if group=="41810" or (group=="holdout")!=(label=="validation"):
                    continue
                folder = {"holdout":holdout,"final6":fresh,"additional10":additional}.get(group,original)
                jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof))
            summary = result[label] = summarize(pool.map(score,jobs))
            check(summary["builds"]==({98858:12} if label=="validation" else {98785:14,98858:45}),
                  "Different modern recordings")
            games.update(case["game"] for case in summary["controls"].values())
            print(label,summary["summary"]["1/1/any"],summary["transitions"],flush=True)
    check(len(games)==71,"Duplicate game member")
    return result


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    result = measure(**args)
    with dest.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
