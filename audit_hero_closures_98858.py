"""Walk backwards from state two and verify the proven subset of ordinary hero issuers."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from audit_ordinary_closures_98858 import recover, verify
from audit_single_prefix_98858 import compact, historical
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol

WIRE = (271064, "8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
INDEX = (431912, "57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")
ACCOUNT = (3265597, "0d7d9f3d0ee0a9d3665b9c9087640dab89b724e0d0da90888ed471ded1a8041d")
HEROES = "44e44f894cff268f7e1844d399b7436122c8104823edab06c862295efe41635c"
ORDINALS = "ac151ab3093949ab2edcab3567e6caf25ea4900a01b39d3f085dbdf965334b12"


def baseline(path,p):
    wire = pinned(path/"game-inputs.private.bin", *WIRE)
    index = json.loads(pinned(path/"ordinals.private.json", *INDEX))
    lines = pinned(path/"source-accounting.private.jsonl", *ACCOUNT).splitlines()
    parent,heroes = {},{}
    for (i,t,k),r in zip(index,p.decode_replay_game_events(wire),strict=True):
        check((r["_gameloop"],r["_eventid"]) == (t,k) and i not in parent, "Parent identity")
        r.pop("_bits")
        parent[i] = r
        record = json.loads(lines[i])
        check(record[:4] == [i,t,r["_userid"]["m_userId"],k], "Accounting identity")
        if record[4] == ["hero_snapshot_orders"]:
            check(k == 27 and set(r["m_data"]) == {"TargetUnit"}, "Different unit order")
            heroes[i] = r
    check(len(parent) == 26099 and len(heroes) == 151 and list(parent) == sorted(parent),
          "Wrong parent scope")
    subset = [[i,r["_gameloop"],27] for i,r in heroes.items()]
    check(digest(compact(subset)) == ORDINALS and
          digest(encode_game_events(list(heroes.values()),p)) == HEROES, "Changed hero order branch")
    return parent,heroes


def mutations(rows,ledger,anchors,p):
    rejected = []
    for label in ("key","state","user","missing","ordinal","issuer","boundary","fake_update"):
        changed,ids,refs = deepcopy(rows),deepcopy(ledger),deepcopy(anchors)
        if label == "key":
            changed[0]["m_sequence"] += 1
        elif label == "state":
            changed[0]["m_state"] = 1
        elif label == "user":
            changed[0]["_userid"]["m_userId"] ^= 1
        elif label == "missing":
            changed.pop()
        elif label == "ordinal":
            ids[0][0] += 1
        elif label == "fake_update":
            refs[0][-1].append(refs[0][2]-1)
        else:
            refs[0][1 if label == "issuer" else 2] += 1
        wire = encode_game_events(changed,p)
        try:
            verify(rows,ledger,anchors,wire,compact(ids),compact(refs),p)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted modified "+label)
    return rejected


def audit(source,parent,branch):
    p = target_protocol()
    projected,heroes = baseline(parent,p)
    users = historical(source,projected)
    rows,ledger,anchors,ends = recover(users,projected)
    check(len(rows) == 6 and ends == {"105":6}, "Different eligible set")
    events = {i:r for items in users.values() for i,r in items}
    gaps = Counter()
    direct = 0
    for c,a,b,key,q,updates in anchors:
        check(a in heroes and not updates and b-1 not in projected and b not in projected,
              "Incomplete hero provenance")
        check(heroes[a]["m_sequence"] == key and events[b-1]["m_sequence"] == q
              and events[b-1]["_eventid"] == 105 and events[b-1]["_userid"] == events[a]["_userid"],
              "Different issue boundary")
        gaps[str(events[b]["_gameloop"] - events[c]["_gameloop"])] += 1
        direct += int(events[c]["_gameloop"] == events[a]["_gameloop"])
    wire = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    links = (branch/"issue-anchors.private.json").read_bytes()
    verify(rows,ledger,anchors,wire,index,links,p)
    return dict(baseline=len(projected),source_hero_orders=len(heroes),closes=len(rows),
                boundaries=ends,boundary_gap_loops=gaps,same_loop_issue_close=direct,
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(index),
                anchors_sha256=digest(links),rejected=mutations(rows,ledger,anchors,p),
                state_two_translated=False,playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
