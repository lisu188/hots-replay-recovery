"""Reconstruct separated point runs backwards from TEN without the generator's command indices."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from audit_single_prefix_98858 import compact, compare, historical
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from opening_birth_wire import target_protocol

WIRE = (243557, "2c1ee1c00d4ca39e9e19a3e326ae7183362ea6e224646b11e99ace6f78c899c4")
INDEX = (400877, "5ac38c9e408436fc7238bad26b8748b05de212c64a80cc281f319e75749b97cb")


def read_baseline(path, protocol):
    wire = pinned(path/"game-inputs.private.bin", *WIRE)
    ledger = json.loads(pinned(path/"ordinals.private.json", *INDEX))
    result = {}
    for (i,t,k),event in zip(ledger,protocol.decode_replay_game_events(wire),strict=True):
        check((event["_gameloop"],event["_eventid"])==(t,k) and i not in result, "Invalid parent row")
        event.pop("_bits")
        result[i] = event
    check(len(result)==24278 and list(result)==sorted(result),"Wrong parent ordinals")
    return result


def recover(histories, parent):
    new, links = {}, {}
    covered = Counter()
    skipped = Counter()
    for history in histories.values():
        counts = Counter(e["m_sequence"] for i,e in history if e["_eventid"]==27)
        # Both surrounding events must exist. Stop the backwards scan at the
        # first non-point, even if an earlier order would otherwise qualify.
        for end in range(len(history)-2,2,-1):
            final, close = history[end]
            if (close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None
                    or history[end+1][1]["_gameloop"]<=close["_gameloop"]):
                continue
            j = end-1
            while j>0 and history[j][1]["_eventid"]==104:
                j -= 1
            if j<1 or j==end-1:
                continue
            actor, issue = history[j]
            if (issue["_eventid"]!=27 or actor not in parent or issue["m_cmdFlags"]!=0x100108
                    or issue["_gameloop"]-history[j-1][1]["_gameloop"]<3
                    or set(issue["m_data"])!={"TargetPoint"}
                    or any(issue.get(n) is not None for n in ("m_abil","m_otherUnit","m_unitGroup","m_vector"))):
                continue
            key = issue["m_sequence"]
            points = history[j+1:end]
            if not key or counts[key]!=1 or any(r["m_sequence"] is not None for i,r in points):
                continue
            times = [r["_gameloop"] for i,r in points]
            if times[-1]>=close["_gameloop"] and len(set(times))!=len(times):
                skipped["overlapping_ticks"] += 1
                continue
            check(parent[actor]==dict(issue,m_cmdFlags=0x80108,m_vector=None),"Different issuing command")
            candidates = list(points)
            if times[0]==issue["_gameloop"]:
                if all(i in parent for i,r in points):
                    candidates.append((final,close))
                else:
                    skipped["missing_parent_point"] += 1
            for i,event in candidates:
                expected = dict(event,m_sequence=key)
                if i in parent:
                    check(parent[i]==expected,"Conflict with baseline")
                    covered[event["_eventid"]] += 1
                    continue
                check(i not in new,"Duplicate prediction")
                new[i] = expected
                links[i] = [i,actor,key,final]
    ids = sorted(new)
    rows = [new[i] for i in ids]
    ledger = [[i,new[i]["_gameloop"],new[i]["_eventid"]] for i in ids]
    return rows, ledger, [links[i] for i in ids], covered, skipped


def verify(rows,ledger,links,data,index,anchors,protocol):
    check(anchors==compact(links),"Different issue, key or closing ordinal")
    compare(rows,ledger,data,index,protocol)


def negative_checks(rows, ledger, links, protocol):
    rejected = []
    for kind in sorted({r["_eventid"] for r in rows}):
        j = next(j for j,r in enumerate(rows) if r["_eventid"]==kind)
        for field in ("missing","sequence","ordinal","duplicate","issuer","close","state" if kind==103 else "point"):
            altered, ids, refs = deepcopy(rows), deepcopy(ledger), deepcopy(links)
            row = altered[j]
            if field=="missing":
                row["m_sequence"] = None
            elif field=="sequence":
                row["m_sequence"] += 1
            elif field=="ordinal":
                ids[j][0]+=1
            elif field=="duplicate":
                altered.insert(j,row)
                ids.insert(j,ids[j])
            elif field=="issuer":
                refs[j][1]+=1
            elif field=="close":
                refs[j][3]+=1
            elif field=="state":
                row["m_state"] = 1
            else:
                row["m_target"]["x"] ^= 1
            wire = encode_game_events(altered,protocol)
            try:
                verify(rows,ledger,links,wire,compact(ids),compact(refs),protocol)
            except ValueError:
                rejected.append([kind,field])
            else:
                raise ValueError("Invalid change accepted")
    return rejected


def audit(source, baseline, branch):
    p = target_protocol()
    parent = read_baseline(baseline,p)
    rows,ledger,links,overlaps,excluded = recover(historical(source,parent),parent)
    check(rows,"Empty prediction")
    data = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    verify(rows,ledger,links,data,index,anchors,p)
    return dict(source=SOURCE,parent=len(parent),checked_original_frames=104257,
                added=len(rows),added_by_kind=Counter(r["_eventid"] for r in rows),
                distinct_issuers=len({a[1] for a in links}),overlap_by_kind=overlaps,
                excluded_runs=excluded,wire_bytes=len(data),wire_sha256=digest(data),
                ledger_sha256=digest(index),anchors_sha256=digest(anchors),
                mutations=negative_checks(rows,ledger,links,p),execution_verified=False,sync_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","baseline","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
