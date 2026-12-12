"""Reconstruct provisional followers backwards from the next keyed issue or admitted point pair."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from audit_single_prefix_98858 import compact, compare, historical
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from opening_birth_wire import target_protocol

WIRE = (165742,"a218c1b7093f998d03edf8ce75fd8d3311edbc2cd7e5112996c610b08fdc0fe0")
INDEX = (135409,"a6e30c72ebf29c2eb3e71b81995da3c8ebf13f9917e7ee71f456b07c4810f02b")
LINKS = (263074,"fecd547e733e591a5418fb9e77e56e6b1c070f06cc528f36f0a575184ace4d7b")


def admitted(directory, histories, p):
    """Rebind all pinned pairs to the original two frames and the candidate point order."""
    data = pinned(directory/"game-inputs.private.bin",*WIRE)
    index = json.loads(pinned(directory/"ordinals.private.json",*INDEX))
    links = json.loads(pinned(directory/"pair-links.private.json",*LINKS))
    events = {i:r for history in histories.values() for i,r in history}
    pairs = {}
    for link,ledger,order in zip(links,index,p.decode_replay_game_events(data),strict=True):
        i,m,prior,key,user,tick = link
        point,state,issuer = events[i],events[m],events[prior]
        check(prior<i and i+1==m and i not in pairs and ledger==[i,tick,27],"Bad pair ledger")
        check(issuer["_eventid"]==27 and issuer["_userid"]==point["_userid"] and
              point["_eventid"]==104 and state["_eventid"]==103 and state["m_state"]==2,
              "Incorrect source pair")
        for r in (point,state,order):
            check((r["_userid"]["m_userId"],r["_gameloop"],r["m_sequence"])==(user,tick,key),
                  "Inconsistent pair identity")
        check(order["_eventid"]==27 and order["m_cmdFlags"]==0x80108 and
              order["m_data"]=={"TargetPoint":point["m_target"]} and
              all(order[n] is None for n in ("m_abil","m_otherUnit","m_unitGroup","m_vector")),
              "Pinned order no longer inverts")
        pairs[i] = key
    check(len(pairs)==8287,"Missing provisional pair")
    return pairs


def reconstruct(histories,pairs):
    proposed,links = {},{}
    cases = Counter()
    for history in histories.values():
        for j in range(len(history)-1,3,-1):
            nxt,successor = history[j]
            if successor["_eventid"]==27:
                following = successor["m_sequence"]
                label = "recorded_order"
            elif nxt in pairs:
                following = pairs[nxt]
                label = "provisional_pair"
            else:
                continue
            stop,close = history[j-1]
            if (close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None
                    or successor["_gameloop"]<=close["_gameloop"]):
                continue
            mid = j-2
            while mid>=2 and history[mid][1]["_eventid"]==104 and history[mid][1]["m_sequence"] is None:
                mid -= 1
            if mid<2:
                continue
            anchor,opening = history[mid-1]
            if anchor not in pairs or pairs[anchor]+1!=following:
                continue
            key = pairs[anchor]
            previous = history[mid-2][1]
            check(history[mid][0]==anchor+1 and history[mid][1]["m_state"]==2,
                  "Pair interrupted")
            if previous["_eventid"]!=103 or previous["m_state"]!=0:
                continue
            gap = opening["_gameloop"]-previous["_gameloop"]
            n = j-mid-2
            if gap<2 or (gap==2 and 0<n<4):
                continue
            cases[label]+=1
            cases["gap_two" if gap==2 else "gap_three_or_more"]+=1
            for i,event in history[mid+1:j]:
                check(i not in proposed and event["m_sequence"] is None and
                      event["_eventid"]==(103 if i==stop else 104),"Not a keyless follower")
                proposed[i] = dict(event,m_sequence=key)
                links[i] = [i,anchor,stop,nxt,key]
    ids = sorted(proposed)
    ledger = [[i,proposed[i]["_gameloop"],proposed[i]["_eventid"]] for i in ids]
    return [proposed[i] for i in ids],ledger,[links[i] for i in ids],cases


def verify(expected, found):
    check(found==expected,"Follower stream, ledger or anchor changed")


def perturb(rows,ledger,links,expected,p):
    data,index,anchors = expected
    rejected = []
    for kind in (103,104):
        j = next(j for j,r in enumerate(rows) if r["_eventid"]==kind)
        for name in ("absent","sequence","user","state" if kind==103 else "point"):
            altered = rows.copy()
            r = altered[j] = rows[j].copy()
            if name=="absent":
                r["m_sequence"] = None
            elif name=="sequence":
                r["m_sequence"] += 1
            elif name=="user":
                r["_userid"] = dict(r["_userid"],m_userId=r["_userid"]["m_userId"]^1)
            elif name=="state":
                r["m_state"] = 1
            else:
                r["m_target"] = dict(r["m_target"],x=r["m_target"]["x"]^1)
            changed = encode_game_events(altered,p)
            try:
                verify(expected,(changed,index,anchors))
            except ValueError:
                rejected.append([kind,name])
            else:
                raise ValueError("Invalid physical follower accepted")
    for field,name in enumerate(("ordinal","pair","close","next","key")):
        changed = links.copy()
        changed[0] = links[0].copy()
        changed[0][field] += 1
        try:
            verify(expected,(data,index,compact(changed)))
        except ValueError:
            rejected.append(["link",name])
        else:
            raise ValueError("Invalid link accepted")
    for name,value in (("loss",ledger[:-1]),("duplicate",ledger+[ledger[-1]])):
        try:
            verify(expected,(data,compact(value),anchors))
        except ValueError:
            rejected.append(["ledger",name])
        else:
            raise ValueError("Invalid ledger accepted")
    return rejected


def audit(source,pairs,followers):
    p = target_protocol()
    histories = historical(source,{})
    starts = admitted(pairs,histories,p)
    rows,ledger,links,cases = reconstruct(histories,starts)
    counts = Counter(r["_eventid"] for r in rows)
    check(counts=={104:4945,103:2715} and len({r[1] for r in links})==counts[103],
          "Different predicted follower set")
    expected = encode_game_events(rows,p),compact(ledger),compact(links)
    found = tuple((followers/name).read_bytes() for name in (
        "game-inputs.private.bin","ordinals.private.json","follow-links.private.json"))
    verify(expected,found)
    data,index,anchors = found
    compare(rows,ledger,data,index,p)
    return dict(source=SOURCE,checked_original_frames=104257,checked_pairs=len(starts),pair_sha256=WIRE[1],
                provisional_followers=len(rows),by_kind=counts,cases=cases,wire_bytes=len(data),
                wire_sha256=digest(data),ledger_sha256=digest(index),links_sha256=digest(anchors),
                mutations=perturb(rows,ledger,links,expected,p),promoted_inputs=0,sync_added=0,
                native_playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","pairs","followers"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
