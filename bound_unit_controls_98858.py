"""Check implicit unit orders with strictly uninterrupted event-105 bursts through state zero."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import table
from isolated_order_controls_98858 import GROUPS
from isolated_orders_98858 import REPORT
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical


def read(raw, proto, uid, row):
    i,t,k,seq,flag,state,offset,size,prior = row
    frame = raw[offset:offset+size]
    event, = proto.decode_replay_game_events(frame)
    event["_gameloop"] += prior
    check((event["_gameloop"],event["_eventid"],event["_userid"]["m_userId"],event.get("m_sequence"),
           event.get("m_state")) == (t,k,int(uid),seq,state) and
          encode_physical(proto,event,prior)==frame, "Physical command differs")
    return event


def candidates(raw,proto,users,old):
    for uid,items in users.items():
        counts = Counter(r[3] for r in items if r[2]==27)
        for j in range(1,len(items)-2):
            issue = items[j]
            if issue[2]!=27 or not issue[3] or counts[issue[3]]!=1 or items[j+1][2]!=105:
                continue
            k = j+1
            while k<len(items) and items[k][2]==105:
                k+=1
            if k>=len(items) or items[k][2]!=103 or items[k][5]!=0:
                continue
            cmd = read(raw,proto,uid,issue)
            if (cmd["m_cmdFlags"]!=(0x100108 if old else 0x80108) or set(cmd["m_data"])!={"TargetUnit"} or
                any(cmd.get(n) is not None for n in ("m_abil","m_unitGroup","m_vector","m_otherUnit"))):
                continue
            close = read(raw,proto,uid,items[k])
            burst = [(r,read(raw,proto,uid,r)) for r in items[j+1:k]]
            left = items[j-1]
            right = items[k+1] if k+1<len(items) else None
            labels = ["all"]
            if all(e["m_target"]==cmd["m_data"]["TargetUnit"] for r,e in burst):
                labels.append("same_target")
            if left[1]<issue[1]:
                labels.append("prior_loop")
            if left[2]==27 and left[3]==issue[3]-1:
                labels.append("prior_order")
            if right and right[1]>items[k][1] and issue[1]>left[1]:
                labels.append("isolated")
            yield labels,issue,cmd,burst,items[k],close


def changes(cmd,burst):
    a = cmd["m_data"]["TargetUnit"]
    pattern = ""
    for row,event in burst:
        b = event["m_target"]
        if a["m_targetUnitFlags"] != 111 or b["m_targetUnitFlags"] != 111 or a["m_timer"] or b["m_timer"]:
            return None
        pattern += ("R" if a==b else "M" if a["m_tag"]==b["m_tag"] else "U")
        a = b
    return pattern


def first_switch(cmd,burst):
    a = cmd["m_data"]["TargetUnit"]
    b = burst[0][1]["m_target"]
    return changes(cmd,burst[:1])=="U" and a["m_snapshotPoint"]!=b["m_snapshotPoint"]


def measure(paths,original,additional,fresh,report):
    check(digest(report.read_bytes())==REPORT,"Wrong cohort")
    recordings = json.loads(report.read_bytes())["controls"]
    files = json.loads(paths.read_bytes())
    check(set(recordings)==set(files)-{SOURCE} and len(recordings)==63,"Missing recording")
    cases = {}
    for key,proof in sorted(recordings.items()):
        group = proof["group"]
        old = group=="41810"
        folder = fresh if group=="final6" else additional if group=="additional10" else original
        p = load_protocol(41810) if old else target_protocol()
        path = Path(files[key])
        meta,users,index = table(folder/(key+".private.z"))
        check(meta["replay"]==key==digest(path.read_bytes()) and meta["game"]==proof["game"] and
              index==proof["index"],"Different control recording")
        with closing(MPQArchive(path)) as arc:
            raw = read_member(arc,"replay.game.events")
        check(digest(raw)==meta["game"],"Wrong physical game")
        stats = {}
        for labels,issue,cmd,burst,end,close in candidates(raw,p,users,old):
            pattern = changes(cmd,burst)
            if pattern:
                labels.append(pattern)
            expected = None if old else issue[3]
            if first_switch(cmd,burst):
                entry = stats.setdefault("first_switch",[0,0,0,0,0])
                entry[0]+=1
                entry[1]+=burst[0][0][3]!=expected
                entry[2]+=1
                entry[3]+=end[3]!=expected
                entry[4]=max(entry[4],len(burst))
            for label in labels:
                entry = stats.setdefault(label,[0,0,0,0,0])
                entry[0]+=len(burst)
                entry[1]+=sum(r[3]!=expected for r,e in burst)
                entry[2]+=1
                entry[3]+=end[3]!=expected
                entry[4]=max(entry[4],len(burst))
        cases[key]=dict(group=group,scores=stats)
    summary={}
    for label in sorted({label for case in cases.values() for label in case["scores"]}):
        summary[label]={}
        for group in GROUPS:
            rows=[v["scores"][label] for v in cases.values() if v["group"]==group and label in v["scores"]]
            summary[label][group]=dict(files=len(rows), updates=sum(t[0] for t in rows),
                errors=sum(t[1] for t in rows), closes=sum(t[2] for t in rows),
                close_errors=sum(t[3] for t in rows), maximum=max((t[4] for t in rows),default=0))
    return dict(summary=summary,cohort=REPORT,controls=cases)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","report","output"):
        cli.add_argument(n,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    result=measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    for name,scores in result["summary"].items():
        print(name,[tuple(v.values()) for v in scores.values()])
