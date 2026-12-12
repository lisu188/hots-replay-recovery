"""Verify why merely tracking the previous apparent point issue is insufficient."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import table
from isolated_orders_98858 import REPORT
from literal_inputs_98785 import check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import encode_physical
from single_prefix_controls_98858 import runs

CASES = (
    ("4491014c", 63890, 1429, 1427, 63689, 104),
    ("467ed99b", 144363, 2345, 2344, 144335, 27),
)


def verify(paths,original,fresh,earlier):
    files = json.loads(paths.read_bytes())
    check(digest(earlier.read_bytes())==REPORT,"Control indices changed")
    cases = json.loads(earlier.read_bytes())["controls"]
    p = target_protocol()
    result = {}
    for prefix,end,guess,actual,warning,kind in CASES:
        key, = [k for k in cases if k.startswith(prefix)]
        proof = cases[key]
        folder = fresh if proof["group"]=="final6" else original
        meta,users,index = table(folder/(key+".private.z"))
        path = Path(files[key])
        check(digest(path.read_bytes())==meta["replay"]==key and meta["build"]==98858
              and index==proof["index"],"Different physical recording")
        with closing(MPQArchive(path)) as arc:
            raw = read_member(arc,"replay.game.events")
        check(digest(raw)==proof["game"]==meta["game"],"Different game member")
        user,items,j = next((uid,rows,i) for uid,rows in users.items()
                            for i,row in enumerate(rows) if row[0]==end)
        start = next(i for i,row in enumerate(items) if row[0]==warning)
        check(start<j-1 and items[start][2]==kind and items[j-1][2:5]==[27,guess,0x80108]
              and items[j][2:4]==[103,actual] and items[j][5]==0 and actual!=guess,
              "Counterexample changed")
        verified = []
        for ordinal,tick,k,s,_,_,offset,size,prior in items[start-1:j+1]:
            frame = raw[offset:offset+size]
            event, = p.decode_replay_game_events(frame)
            event["_gameloop"] += prior
            check((event["_gameloop"],event["_eventid"],event["_userid"]["m_userId"],event["m_sequence"])
                  ==(tick,k,int(user),s) and encode_physical(p,event,prior)==frame,"Different frame")
            verified.append([ordinal,tick,k,s,event.get("m_cmdFlags"),digest(frame)])
        check(not any(r[0]==end for _,events in runs(items,raw,98858) for r in events),
              "Ambiguous close admitted")
        result[key] = dict(ordinal=end,previous_issue=guess,actual_key=actual,excluded=True,frames=verified)
    return result


if __name__=="__main__":
    cli = ArgumentParser()
    for n in ("paths","original","fresh","earlier","output"):
        cli.add_argument(n,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    cases = verify(**args)
    with out.open("xb") as f:
        f.write((json.dumps(cases,indent=2,sort_keys=True)+"\n").encode())
    print(len(cases),"counterexamples rejected")
