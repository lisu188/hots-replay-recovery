"""Rebuild each additional point update using original command positions and a separate interval walk."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from bounded_point_sequences_98858 import BREAKS, FAMILY
from first_sync_game import game
from implicit_point_issues import eligible
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, named_encode, pinned
from opening_birth_wire import target_protocol


def audit(source, baseline, addition):
    proto, original = game(source,SOURCE,41810)
    check(sha256(original).hexdigest()==SOURCE_GAME_SHA256,"Source member differs")
    target = target_protocol()
    merged = pinned(baseline/"game-inputs.private.bin",184066,
                    "b048d1dfa6bd9447cf26cb8228b9c62802f18cc93a3d06ee742b253536182918")
    before_bytes = (baseline/"ordinals.private.json").read_bytes()
    check(sha256(before_bytes).hexdigest()=="86c027fd620b210b2aff90698e8a1299ce231ecdaaa7cc5f3be900268ffa285f",
          "Different baseline ordinal list")
    before = {i:r for (i,t,k),r in zip(json.loads(before_bytes),target.decode_replay_game_events(merged),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    index = json.loads(pinned(addition/"ordinals.private.json",6701,
                      "169f94696fc6cd9986c51776ffb6667df38a5faea4b1ded47e0b972e91317421"))
    check(len(before)==20843 and len(index)==388 and len({i for i,_,_ in index})==388,"Invalid ordinal ledger")
    users, boundaries, ticks, events = defaultdict(list), defaultdict(list), Counter(), {}
    for i,r in enumerate(proto.decode_replay_game_events(original)):
        uid, kind = r["_userid"]["m_userId"], r["_eventid"]
        if kind in FAMILY | BREAKS:
            users[uid].append(i)
            ticks[uid,r["_gameloop"]] += 1
            events[i] = r
            if kind==27 or kind in BREAKS:
                boundaries[uid].append(i)
    rows = []
    coverage = Counter()
    for i,t,k in index:
        r = events[i]
        check(i not in before and k==r["_eventid"]==104 and t==r["_gameloop"] and r["m_sequence"] is None,
              "Unexpected original point update")
        u = r["_userid"]["m_userId"]
        n = bisect_left(boundaries[u],i)
        check(n>0, "Missing preceding command")
        issuer = boundaries[u][n-1]
        parent = events[issuer]
        current = before.get(issuer)
        check(eligible(parent) and parent["m_cmdFlags"]==0x100108 and current is not None and
              eligible(current) and current["m_cmdFlags"]==0x80108 and current["m_sequence"]==parent["m_sequence"],
              "The parent must be an admitted, explicitly numbered point issue of the same user")
        chain = users[u]
        start = bisect_left(chain,issuer)+1
        at = bisect_left(chain,i)
        first = events[chain[start]]
        first_tick = parent["_gameloop"]
        paired = (first["_eventid"]==104 and first["_gameloop"]==first_tick and
                  first["m_target"]!=parent["m_data"]["TargetPoint"] and ticks[u,first_tick]==2)
        if paired:
            check(all(events[j]["_eventid"]==104 and ticks[u,events[j]["_gameloop"]]==1
                      for j in chain[start+1:at+1]),"Ambiguous update before this point")
            coverage["first" if start==at else "continuation"] += 1
        else:
            check(start==at and t>first_tick and n<len(boundaries[u]),"Unanchored delayed update")
            right = boundaries[u][n]
            following = events[right]
            check(following["_eventid"]==27 and following["m_sequence"]==parent["m_sequence"]+1
                  and all(events[j]["_eventid"]==104 for j in chain[start:bisect_left(chain,right)]),
                  "Intervening non-point command or a skipped sequence")
            coverage["first_later"] += 1
        rows.append({**r,"m_sequence":current["m_sequence"]})
    raw = named_encode(rows,target)
    check(raw==pinned(addition/"game-inputs.private.bin",6314,
                     "ab75676db263a3671644498831dd9e7084549cce62a8e7c8968738515dbd189a"),
          "Reconstructed stream differs from the submitted bytes")
    return dict(new=len(index),issuing_users=len({r["_userid"]["m_userId"] for r in rows}),
                by_pattern=dict(coverage),wire_sha256=sha256(raw).hexdigest(),wire_bytes=len(raw))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","addition"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args()))))
