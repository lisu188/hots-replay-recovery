"""Mask child keys when measuring physical point / explicit / point triples."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from command_descriptor_history_98858 import cases, descriptor
from hanamura_transition_67679 import GAME, REPLAY, EXAMPLE
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from order_exposure_98858 import target
from paired_point_starts_98858 import TRACKED, LEGACY, MODERN
from protocol_loader import load_protocol
from score_public_command_transition import SCHEMAS
from single_prefix_98858 import REPORT


def mode(row, old):
    """Classify a primary explicit command. Return current flags and target form."""
    ab=row.get("m_abil")
    if (row["_eventid"]!=27 or not ab or ab["m_abilCmdIndex"]!=0 or ab["m_abilCmdData"] is not None
            or any(row.get(k) is not None for k in ("m_unitGroup","m_vector","m_otherUnit"))):
        return None
    flags=row["m_cmdFlags"]
    if flags not in (0x100,0x200100 if old else 0x100100):
        return None
    shape,=row["m_data"]
    if shape not in ("None","TargetPoint"):
        return None
    return (0x100 if flags==0x100 else 0x100100),shape


def intervals(masked):
    """Read only loop, event type, physical issue key, ordinary point flag and state."""
    uses=Counter(key for t,k,key,pt,s in masked if k==27)
    high=0
    for j,(t,k,key,point,state) in enumerate(masked):
        if k!=27:
            continue
        fresh=key>high
        high=max(high,key)
        if not (fresh and point and uses[key]==uses[key+1]==uses[key+2]==1):
            continue
        c=j+1
        while c<len(masked) and masked[c][1]==104:
            c+=1
        if c+2>=len(masked):
            continue
        z,p,q=masked[c:c+3]
        if (z[1]==103 and z[4]==0 and t<z[0]<p[0]<=q[0] and p[1:3]==(27,key+1)
                and q[1:4]==(27,key+2,True)):
            yield j,c,key


def classify(command,count,same):
    flags,shape=command
    return f"{flags:x}/{shape}/{count}/"+("same" if same else "later")


def tally(masked,truth,read):
    summary=Counter()
    classes=defaultdict(Counter)
    for j,c,key in intervals(masked):
        command=read(j,c)
        if command is None:
            continue
        # The supplied child keys are accessed only after admitting the interval.
        label=classify(command,c-j-1,masked[c+1][0]==masked[c+2][0])
        score=Counter(windows=1,updates=c-j-1)
        for pos in range(j+1,c+1):
            kind="close" if pos==c else "update"
            if truth[pos] is None:
                score["absent_"+kind]+=1
            elif truth[pos]!=key:
                score["wrong_"+kind]+=1
            else:
                score["correct_"+kind]+=1
        summary.update(score)
        classes[label].update(score)
    return dict(counts=summary,classes=classes)


def merge(records):
    counts=Counter()
    classes=defaultdict(Counter)
    for record in records:
        counts.update(record["counts"])
        for label,totals in record["classes"].items():
            classes[label].update(totals)
    return dict(counts=counts,classes=classes)


def modern(path,index,proof,key):
    meta,users,h=table(index)
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==98858 and meta["game"]==proof["game"] and h==proof["index"],"Current index")
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Current member")
    protocol=target_protocol()
    result=[]
    for uid,rows in users.items():
        def read(j,c):
            for pos in (j,c+2):
                check(target(raw,rows[pos],int(uid))[0]=="P","Expected ordinary point issue")
            _,tick,k,seq,_,_,offset,size,prior=rows[c+1]
            r,=protocol.decode_replay_game_events(raw[offset:offset+size])
            check(r["_userid"]["m_userId"]==int(uid) and r["_eventid"]==k==27
                  and r["m_sequence"]==seq and r["_gameloop"]+prior==tick,"Interposed frame")
            command=mode(r,False)
            if command is not None:
                physical(raw,rows[c],int(uid),False)
                for pos in range(j+1,c):
                    target(raw,rows[pos],int(uid))
            return command
        masked=[(t,k,q if k==27 else None,f==0x80108,s) for _,t,k,q,f,s,*_ in rows]
        result.append(tally(masked,[r[3] for r in rows],read))
    return merge(result)


def historical(case):
    path,group,build,key,game,schema=case
    check(digest(path.read_bytes())==key,"Historical recording")
    protocol=load_protocol(build)
    if schema:
        check(digest(Path(protocol.__file__).read_bytes().replace(b"\r\n",b"\n"))==schema,"Protocol")
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.game.events")
    check(digest(raw)==game,"Historical member")
    old=build==41810
    users=defaultdict(list)
    bits=0
    for r in protocol.decode_replay_game_events(raw):
        bits+=r["_bits"]
        if r["_eventid"] in TRACKED:
            users[r["_userid"]["m_userId"]].append(r)
    check(bits==len(raw)*8,"Partial historical decode")
    result=[]
    for rows in users.values():
        masked=[]
        for r in rows:
            k=r["_eventid"]
            point=k==27 and descriptor(r)==(LEGACY if old else MODERN) and "TargetPoint" in r["m_data"]
            masked.append((r["_gameloop"],k,r["m_sequence"] if k==27 else None,point,r.get("m_state")))
        result.append(tally(masked,[r.get("m_sequence") for r in rows],lambda j,c:mode(rows[c+1],old)))
    return merge(result)


def census(ten,historical_paths,public,hanamura,paths,original,additional,fresh,holdout,inventory):
    maps=json.loads(paths.read_bytes())
    raw=inventory.read_bytes()
    check(digest(raw)==REPORT,"Inventory")
    proofs=json.loads(raw)["controls"]
    controls=cases(ten,historical_paths,public)
    sample=sorted((r for r in controls if r[1]=="41810"),key=lambda r:r[3])[:2]
    selected=[r for r in controls if r[1]=="TEN" or r[2]>=66488]+sample
    selected.append((hanamura/(EXAMPLE[2]+".private.StormReplay"),"67679",67679,REPLAY,GAME,SCHEMAS[68509]))
    records={}
    for key,proof in sorted(proofs.items()):
        if proof["group"] not in ("41810","98785"):
            folder={"holdout":holdout,"final6":fresh,"additional10":additional}.get(proof["group"],original)
            detail=modern(Path(maps[key]),folder/(key+".private.z"),proof,key)
            records[key]=dict(build=98858,game=proof["game"],**detail)
    for case in selected:
        _,group,build,key,game,_=case
        records[key]=dict(build=build,game=game,**historical(case))
    check(Counter(x["build"] for x in records.values())=={41810:3,66488:1,67679:1,68509:1,75589:1,98858:57}
          and len({x["game"] for x in records.values()})==64,"Recording set")
    groups=defaultdict(list)
    for key,r in records.items():
        groups["TEN" if key==SOURCE else str(r["build"])].append(r)
    summary={group:merge(rows) for group,rows in groups.items()}
    for group,row in summary.items():
        print(group,dict(row["counts"]),flush=True)
    return dict(inventory=REPORT,summary=summary,recordings=records)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("ten","historical_paths","public","hanamura","paths","original","additional","fresh","holdout","inventory","output"):
        cli.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    data=census(**args)
    with out.open("xb") as f:
        f.write((json.dumps(data,separators=(",",":"),sort_keys=True)+"\n").encode())
