"""Audit missing 41810 command references starting at individual physical state-zero frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

from activation_bound_inputs_98858 import PARENT, INDEX
from audit_ordinary_closures_98858 import verify
from audit_single_prefix_98858 import compact, historical
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol


def recover(history,base):
    additions,links,stat = {},[],Counter()
    for items in history.values():
        members,mapped = defaultdict(list),defaultdict(list)
        limit,high = [],0
        for n,r in items:
            limit.append(high)
            if r["_eventid"] not in (27,103,104,105):
                continue
            if r["m_sequence"]:
                members[r["m_sequence"]].append(n)
                high = max(high,r["m_sequence"])
            if n in base:
                mapped[base[n]["m_sequence"]].append(n)
        for pos,(z,end) in enumerate(items[:-1]):
            if end.get("m_state")!=0 or end.get("m_sequence") is not None or z in base:
                continue
            first,nxt = items[pos+1]
            other = pos+1+int(nxt["_eventid"] in (104,105))
            if other==len(items):
                continue
            stop,manager = items[other]
            q = manager.get("m_sequence")
            if (not q or q!=nxt.get("m_sequence") or manager.get("m_state")!=2 or
                    manager["_gameloop"]!=nxt["_gameloop"] or nxt["_gameloop"]<=end["_gameloop"] or
                    stop-first!=other-pos-1 or members[q]!=list(range(first,stop+1)) or mapped.get(q)):
                continue
            start = pos-1
            while start>=0 and items[start][1]["_eventid"] in (104,105) and items[start][1]["m_sequence"] is None:
                start -= 1
            if start<0:
                continue
            i,issue = items[start]
            k = issue.get("m_sequence")
            if (i not in base or issue["_eventid"]!=27 or not k or not limit[start]<k<q or
                    members[k]!=[i] or issue["m_cmdFlags"]!=0x100108 or
                    any(issue.get(f) is not None for f in ("m_abil","m_otherUnit","m_vector","m_unitGroup"))
                    or set(issue["m_data"]) not in ({"TargetPoint"},{"TargetUnit"})):
                continue
            body = items[start+1:pos]
            if mapped[k]!=[i,*[a for a,_ in body if a in base]]:
                continue
            check(base[i]["m_cmdFlags"]==0x80108 and base[i]["m_data"].keys()==issue["m_data"].keys(),
                  "Wrong projected issue")
            additions[z] = dict(end,m_sequence=k)
            stat["jump" if q>k+1 else "next"] += 1
            points = []
            if q>k+1 and all(e["_eventid"]==104 for _,e in body):
                a = issue["m_data"].get("TargetPoint")
                for n,r in body:
                    b = r["m_target"]
                    if a is not None:
                        check((b["x"]-a["x"])**2+(b["y"]-a["y"])**2>65536,"Short displacement")
                    a = b
                    if n not in base:
                        additions[n] = dict(r,m_sequence=k)
                        points.append(n)
            links.append([i,z,stop,k,q,points])
    rows = [additions[i] for i in sorted(additions)]
    ledger = [[i,additions[i]["_gameloop"],additions[i]["_eventid"]] for i in sorted(additions)]
    return rows,ledger,sorted(links),stat


def audit(source,parent,branch):
    p = target_protocol()
    raw = pinned(parent/"game-inputs.private.bin",*PARENT)
    tab = json.loads(pinned(parent/"ordinals.private.json",*INDEX))
    base = {n:r for (n,t,k),r in zip(tab,p.decode_replay_game_events(raw),strict=True)
            if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(base)==26861,"Changed parent")
    rows,ledger,links,stats = recover(historical(source,base),base)
    report = json.loads((branch/"receipt.json").read_bytes())
    wire = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    anchors = (branch/"issue-anchors.private.json").read_bytes()
    verify(rows,ledger,links,wire,index,anchors,p)
    check(Counter(v[2] for v in ledger)=={103:146,104:27} and stats=={"next":59,"jump":87}
          and report["wire_sha256"]==digest(wire) and report["ledger_sha256"]==digest(index)
          and report["anchors_sha256"]==digest(anchors),"Coverage difference")
    rejected = []
    for case in ("close","point","state","location","user","missing","ordinal","issue","limit","links"):
        new,ids,refs = deepcopy(rows),deepcopy(ledger),deepcopy(links)
        marker = next(r for r in new if r["_eventid"]==103)
        point = next(r for r in new if r["_eventid"]==104)
        if case=="close":
            marker["m_sequence"] += 1
        elif case=="point":
            point["m_sequence"] += 1
        elif case=="location":
            point["m_target"]["x"] ^= 1
        elif case=="state":
            marker["m_state"] = 1
        elif case=="user":
            marker["_userid"]["m_userId"] ^= 1
        elif case=="missing":
            new.pop()
        elif case=="ordinal":
            ids[0][0] += 1
        elif case=="links":
            next(a[-1] for a in refs if a[-1]).pop()
        else:
            refs[0][0 if case=="issue" else 2] += 1
        altered = encode_game_events(new,p)
        try:
            verify(rows,ledger,links,altered,compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(case)
        else:
            raise ValueError("Accepted modified "+case)
    return dict(parent=len(base),closes=stats,points=sum(len(a[-1]) for a in links),wire_bytes=len(wire),
                wire_sha256=digest(wire),ledger_sha256=digest(index),anchors_sha256=digest(anchors),
                rejected=rejected,playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
