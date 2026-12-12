"""Compare visible single-close discrepancies to full source intervals, without assigning extra keys."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from opening_birth_wire import target_protocol
from ordinary_command_census_98858 import BASE, RESET, measure_user, merge


RESULT = (3859289, "ef01ee7f7652956d03121f20dc99f64a9d6cc36b503998d93a664cbb388b76bc")


def intervals(rows):
    previous = None
    closes = []
    for i,kind,key,ordinary in rows:
        if kind in RESET:
            previous = None
            closes.clear()
        if ordinary:
            if previous is not None and len(closes)==1 and closes[0][1]!=previous[1]:
                yield previous[0],closes[0][0],i
            previous = i,key
            closes.clear()
        if kind==103:
            closes.append((i,key))


def census(path, pin):
    with ZipFile(BytesIO(pinned(path,*pin))) as z:
        wire = z.read("game/sparse-game-inputs.bin")
        ledger = json.loads(z.read("game/source-ordinals.json"))
    p = target_protocol()
    users = defaultdict(list)
    for (i,t,k),r in zip(ledger,p.decode_replay_game_events(wire),strict=True):
        check((t,k)==(r["_gameloop"],r["_eventid"]), "Mismatched ordinal ledger")
        ordinary = (k==27 and r["m_cmdFlags"]==0x80108 and
                    all(r[f] is None for f in ("m_abil","m_otherUnit","m_unitGroup","m_vector")) and
                    set(r["m_data"]) in ({"TargetPoint"},{"TargetUnit"}))
        users[r["_userid"]["m_userId"]].append((i,k,r.get("m_sequence"),ordinary))
    discrepancies = {d for events in users.values() for d in intervals(events)}
    counts = merge(measure_user(row[1:] for row in events) for events in users.values())
    check(counts["wrong_single"]==len(discrepancies), "Different interval counts")
    return counts,discrepancies


def audit(source,before,after):
    p,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source")
    users = defaultdict(list)
    owners = {}
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        k = r["_eventid"]
        if k in (25,27,28,29,101,102,103,104,105):
            uid = owners[i] = r["_userid"]["m_userId"]
            users[uid].append((i,k,r.get("m_state")))
    old,left = census(before,BASE)
    new,right = census(after,RESULT)
    check(right<=left, "New single-close discrepancy")
    context = []
    for a,z,b in sorted(right):
        check(owners[a]==owners[z]==owners[b], "Different user")
        inside = [(i,k,s) for i,k,s in users[owners[z]] if a<i<b]
        context.append(dict(first=a,visible_close=z,last=b,orders=sum(k==27 for _,k,s in inside),
                            closes=sum(s==0 for _,k,s in inside if k==103),
                            state_two=sum(s==2 for _,k,s in inside if k==103)))
    return dict(before=old,after=new,removed=len(left-right),new=len(right-left),
                remaining=context,ownership_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","before","after","output"):
        cli.add_argument(name,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    report = audit(**args)
    with out.open("xb") as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(report["removed"],report["new"],[(r["first"],r["orders"],r["closes"],r["state_two"]) for r in report["remaining"]])
