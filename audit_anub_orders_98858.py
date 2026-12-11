"""Rebuild Anub'arak's qualified original inputs independently and exercise valid-wire negative controls."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from encoders import encode_game_events
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


CONTROL = {"24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a",
           "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172"}
ORIGINAL = "e8f167cbb163f178c3f01c0eaf6eba393d9f010c2eec533e3ca82c35e7f4c824"
MAPPING = {490:212,491:213,493:215,494:216}


def must(ok,message):
    if not ok:
        raise ValueError(message)


def read(path,old):
    p = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        l=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        rows=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    user,=[s["m_userId"] for s in l["m_slots"] if s.get("m_hero")==b"Anubarak" and s["m_control"]==2 and not s["m_observe"]]
    pl,=[r["m_playerId"] for r in rows if r["_eventid"]==9 and r["m_userId"]==user]
    states=timeline(rows);sel=set()
    prev=off=0
    expected=[];counts=Counter()
    for i,full in enumerate(p.decode_replay_game_events(raw)):
        r={k:v for k,v in full.items() if k != "_bits"}
        t,k=r["_gameloop"],r["_eventid"]
        n,remainder=divmod(full["_bits"],8)
        must(not remainder,"unaligned frame")
        if r["_userid"]["m_userId"]==user:
            if k==28:
                delta=r["m_delta"]
                sel=set(remove_items(sorted(sel),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
            if k==27 and r.get("m_abil") and r["m_abil"]["m_abilLink"] in (MAPPING if old else MAPPING.values()):
                link=r["m_abil"]["m_abilLink"]
                st=at(states.get(divmod(next(iter(sel),0),1 << (18 if old else 22)),()),t)
                if len(sel)==1 and st and st[0]<t and st[1:]==("HeroAnubarak",pl,True):
                    must(encode_game_events([{**r,"_gameloop":t-prev}],p)==raw[off:off+n],"changed original frame")
                    form,=r["m_data"]
                    counts[link,r["m_cmdFlags"],form]+=1
                    if old:
                        must(form==("TargetPoint" if link in (490,494) else "None"),"wrong original form")
                        flags={256:256,1048832:524544}[r["m_cmdFlags"]]
                        mapped={**r,"m_abil":{**r["m_abil"],"m_abilLink":MAPPING[link]},"m_cmdFlags":flags,"m_vector":None}
                        expected.append((i,mapped))
        prev,off=t,off+n
    must(off==len(raw),"missed physical source")
    return expected,counts


def audit(source,baseline,stream,controls):
    must(sha256(source.read_bytes()).hexdigest()==ORIGINAL and source.stat().st_size==635140,"wrong source")
    must({sha256(p.read_bytes()).hexdigest() for p in controls}==CONTROL and len(controls)==2,"wrong controls")
    expected,_=read(source,True)
    observed=[read(c,False)[1] for c in controls]
    ledger=[[i,r["_gameloop"],r["_eventid"]] for i,r in expected]
    events=[r for _,r in expected]
    index=(stream/"ordinals.private.json").read_bytes()
    wire=(stream/"game-inputs.private.bin").read_bytes()
    prev=baseline.read_bytes()
    must(sha256(prev).hexdigest()=="dc55f8c180d9f71541e34771bb5030a541c6458f2249fe5b52f03c0398a0e4ad" and
         not {i for i,_ in expected}&{r[0] for r in json.loads(prev)},"overlap with earlier inputs")
    must(json.dumps(ledger,separators=(",",":")).encode()==index,"different source ordinals")
    for r in events:
        triplet=r["m_abil"]["m_abilLink"],r["m_cmdFlags"],next(iter(r["m_data"]))
        must(all(c[triplet] for c in observed),"missing native exact form")
    p=target_protocol()
    def compare(payload):
        decoded=[{k:v for k,v in e.items() if k!="_bits"} for e in p.decode_replay_game_events(payload)]
        must(decoded==events and encode_game_events(events,p)==payload,"source/native reconstruction differs")
    compare(wire)
    negatives={}
    for label in ("different point","other instant ability"):
        changed=list(p.decode_replay_game_events(wire))
        if label=="different point":
            first=next(r for r in changed if "TargetPoint" in r["m_data"])
            first["m_data"]["TargetPoint"]["x"]^=1
        else:
            first=next(r for r in changed if r["m_abil"]["m_abilLink"]==213)
            first["m_abil"]["m_abilLink"]=215
        bad=encode_game_events(changed,p)
        must(bad!=wire and len(list(p.decode_replay_game_events(bad)))==len(events),"ineffective negative")
        try:
            compare(bad)
        except ValueError as exc:
            must(str(exc)=="source/native reconstruction differs","unexpected negative failure")
            negatives[label]="rejected"
        else:
            raise ValueError("accepted valid-wire mutation")
    return dict(rows=len(events),game_bytes=len(wire),game_sha256=sha256(wire).hexdigest(),ledger_bytes=len(index),
                ledger_sha256=sha256(index).hexdigest(),overlap=0,source_world_points=sum("TargetPoint" in r["m_data"] for r in events),
                physical_controls=len(observed),negative_controls=negatives)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","stream","audit_report"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=vars(cli.parse_args())
    report=args.pop("audit_report")
    report.write_bytes((json.dumps(audit(**args),indent=2)+"\n").encode())
