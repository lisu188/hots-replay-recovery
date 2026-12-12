"""Close an already projected point issuer before one explicit and one ordinary issue."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from first_sync_game import game
from interposed_controls_98858 import classify, mode
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, history
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical

BASE=(265203,"c3aa2d87687fea6b9dcf6b538d1718b2ecb6b2783ef4a7ca67ddd5b5b931fb13")
INDEX=(428674,"623b7e70461283ba25080d3de8c600cac1f00493d7546863de67ae1f6b948b23")
CONTROLS="03a0220059ba62c4b595794b5e300a0d375162f5441a687f7150620137f37af9"


def ordinary(row):
    return row["_eventid"]==27 and descriptor(row)==LEGACY and set(row["m_data"])=={"TargetPoint"}


def intervals(items,parent,tracks):
    uses=Counter(r["m_sequence"] for _,r in items if r["_eventid"] in FAMILY)
    high=0
    for j,(i,a) in enumerate(items):
        if a["_eventid"] not in FAMILY:
            continue
        key=a["m_sequence"]
        fresh=(key or 0)>high
        high=max(high,key or 0)
        if not (fresh and ordinary(a) and i in parent and uses[key]==uses[key+1]==uses[key+2]==1):
            continue
        c=j+1
        while c<len(items) and items[c][1]["_eventid"]==104 and items[c][1]["m_sequence"] is None:
            c+=1
        if c+2>=len(items):
            continue
        (z,close),(p,explicit),(q,last)=items[c:c+3]
        if (z in parent or close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None
                or p not in parent or q not in parent or not ordinary(last)
                or last["m_sequence"]!=key+2):
            continue
        command=mode(explicit,True)
        if not command or explicit["m_sequence"]!=key+1:
            continue
        if not a["_gameloop"]<close["_gameloop"]<explicit["_gameloop"]<=last["_gameloop"]:
            continue
        updates=[n for n,_ in items[j+1:c]]
        if (tracks.get(key)!=[i,*updates] or tracks.get(key+1,[])[:1]!=[p]
                or tracks.get(key+2,[])[:1]!=[q] or not all(n in parent for n in updates)):
            continue
        for n,r in ((i,a),(q,last)):
            check(parent[n]==dict(r,m_cmdFlags=0x80108,m_vector=None),"Different point anchor")
        for n,r in items[j+1:c]:
            check(parent[n]==dict(r,m_sequence=key),"Changed prefix")
        check(mode(parent[p],False)==command,"Different explicit issue mode")
        ability=dict(explicit["m_abil"],m_abilLink=parent[p]["m_abil"]["m_abilLink"])
        check(parent[p]==dict(explicit,m_abil=ability,m_cmdFlags=command[0],m_vector=None),
              "Different explicit payload")
        label=classify(command,len(updates),explicit["_gameloop"]==last["_gameloop"])
        yield items[j:c+3],[z,i,p,q,key,key+1,key+2,updates],label


def project(source,parent_dir,controls,output):
    check(not output.exists(),"Use a fresh output directory")
    data=controls.read_bytes().replace(b"\r\n",b"\n")
    check(len(data)==368700 and digest(data)==CONTROLS,"Different masked controls")
    evidence=json.loads(data)
    old,raw=game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source member")
    target=target_protocol()
    parent=read_parent(parent_dir,BASE,INDEX,target)
    tracks=defaultdict(lambda:defaultdict(list))
    for n,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(n)
    users,frames=history(old,raw)
    additions={}
    labels=Counter()
    for u,items in users.items():
        for window,link,label in intervals(items,parent,tracks[u]):
            z,i,p,q,key,_,_,updates=link
            for n,r in window:
                prior,wire=frames[n]
                check(encode_physical(old,r,prior)==wire,"Different historical frame")
            close=window[-3][1]
            projected=dict(close,m_sequence=key)
            check(encode_physical(old,dict(projected,m_sequence=None),frames[z][0])==frames[z][1],
                  "Source restoration failed")
            check(z not in additions,"Duplicate assignment")
            additions[z]=projected,link
            labels[label]+=1
    check(additions,"No verified closes")
    support=confirm(evidence,labels)
    rows,anchors=zip(*(additions[z] for z in sorted(additions)))
    wire=encode_game_events(rows,target)
    physical=delta_rows(rows,target)
    check(native_encode(physical)==wire and [f.event for f in iter_game_events(wire)]==physical
          and [strip(r) for r in target.decode_replay_game_events(wire)]==list(rows),"Wire mismatch")
    ledger=json.dumps([[a[0],r["_gameloop"],103] for a,r in zip(anchors,rows)],separators=(",",":")).encode()
    links=json.dumps(anchors,separators=(",",":")).encode()
    receipt=dict(build=98858,source=SOURCE,baseline=len(parent),rows=len(rows),classes=labels,
                 evidence=CONTROLS,control_support=support,anchors_sha256=digest(links),
                 wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                 prefix_updates=sum(len(a[-1]) for a in anchors),other_rows_added=0,sync_added=0,
                 playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issue-anchors.private.json").write_bytes(links)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


def confirm(evidence,labels):
    scored=evidence["summary"]["98858"]
    for row in evidence["summary"].values():
        counts=row["counts"]
        check(not counts.get("wrong_update") and not counts.get("wrong_close"),
              "Observed counterexample in the triple cohort")
    totals=scored["counts"]
    check(totals["correct_close"]==totals["windows"] and totals["correct_update"]==totals["updates"],
          "Incomplete modern calibration")
    support={}
    for label in labels:
        matches=scored["classes"].get(label,{})
        n=matches.get("windows",0)
        check(n>0 and matches.get("correct_close")==n,"Missing matching physical close")
        games=sum(label in r["classes"] for r in evidence["recordings"].values() if r["build"]==98858)
        check(games>0,"No individual witness")
        support[label]=dict(matches=n,recordings=games)
    return support


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","parent_dir","controls","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
