"""Verify every Greymane unit-order field by replaying the source ledger and physical type witnesses."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from command_authored_xy import fixed
from command_snapshot_owners import OWNER_FIELDS,OwnerHistory
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,check,pinned
from map_startup_identity import parse_objects
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from terrain_snapshot_height import SyncTerrain


def read(path,p):
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    human=[s for s in slots if s.get("m_hero") and s["m_control"]==2 and not s["m_observe"]]
    caster={s["m_userId"]:setup[s["m_userId"]] for s in human if s["m_hero"]==b"Greymane"}
    teams={setup[s["m_userId"]]:s["m_teamId"] for s in human}
    teams.update({11:0,12:1})
    picks={v:[(r["_gameloop"],next(a["m_value"] for a in r["m_stringData"] if a["m_key"]==b"PurchaseName")) for r in tr
             if r.get("m_eventName")==b"TalentChosen" and any(a["m_key"]==b"PlayerID" and a["m_value"]==v for a in r["m_intData"])][3] for v in caster.values()}
    return raw,timeline(tr),OwnerHistory(tr),caster,teams,picks


def audit(source,package,supp,baseline,folder,controls):
    old,q=load_protocol(41810),target_protocol()
    pinned(source,635140,SOURCE)
    pinned(package,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    keys={"24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a","ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36",
          "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e","d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c",
          "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892"}
    check({sha256(f.read_bytes()).hexdigest() for f in controls}==keys and len(controls)==5,"wrong native sources")
    with closing(MPQArchive(package)) as arc:
        plane=SyncTerrain(read_member(arc,"t3SyncHeightMap"));objects=parse_objects(read_member(arc,"Objects"))
    tags=defaultdict(set);forms=Counter()
    for path in controls:
        game,states,owners,casters,_,picks=read(path,q)
        for r in q.decode_replay_game_events(game):
            if r["_eventid"]!=27 or not r["m_abil"] or "TargetUnit" not in r["m_data"]:continue
            t,u=r["_gameloop"],r["_userid"]["m_userId"];s=r["m_data"]["TargetUnit"];n=r["m_abil"]["m_abilLink"]
            state=at(states.get(divmod(s["m_tag"],4194304),()),t);pair,why=owners.lookup(s["m_tag"],t,22)
            if state and state[0]<t and state[3] and why in ("alive","revived") and pair==tuple(s[x] for x in OWNER_FIELDS) and (s["m_targetUnitFlags"],s["m_timer"])==(111,0):
                tags[state[1]].add(s["m_snapshotUnitLink"])
                if n in (354,357) and u in casters:
                    if n==357:check(picks[casters[u]][1]==b"GreymaneHeroicAbilityGoForTheThroat" and t>picks[casters[u]][0],"wrong target tier")
                    forms[n,r["m_cmdFlags"]]+=1
    data=supp.read_bytes();check(sha256(data).hexdigest()=="20c9e6668e8fcb350a925481a43de750065de2fc132354d72948c209d9b340c7","wrong typed supplement")
    for name,item in json.loads(data)["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):tags[name].add(item["link"])
    index=(folder/"ordinals.private.json").read_bytes();ledger=json.loads(index);required={i for i,t,k in ledger}
    base=json.loads(pinned(baseline,368371,"e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"))
    check(len(required)==len(ledger) and not required&{i for i,t,k in base},"overlap or duplicates")
    raw,states,owners,casters,teams,picks=read(source,old)
    selected=defaultdict(set);rows=[];order=[];counts=Counter();cursor=previous=0
    for i,full in enumerate(old.decode_replay_game_events(raw)):
        r={k:v for k,v in full.items() if k!="_bits"}
        kind,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"];size,rem=divmod(full["_bits"],8)
        check(not rem,"unaligned")
        if kind==28 and u in casters:
            d=r["m_delta"];selected[u]=set(remove_items(sorted(selected[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if i in required:
            n=r["m_abil"]["m_abilLink"]; target={551:354,555:357}[n];flags={256:256,2097408:1048832}[r["m_cmdFlags"]]
            check(kind==27 and u in casters and r["m_abil"]==dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None) and forms[target,flags] and
                  encode_game_events([{**r,"_gameloop":t-previous}],old)==raw[cursor:cursor+size],"source issue bytes")
            unit=at(states.get(divmod(next(iter(selected[u]),0),262144),()),t);own=casters[u]
            check(len(selected[u])==1 and unit and unit[0]<t and unit[1:]==("HeroGreymane",own,True),"unbound source caster")
            s=r["m_data"]["TargetUnit"];rank,generation=divmod(s["m_tag"],262144);unit=at(states[rank,generation],t)
            pair,why=owners.lookup(s["m_tag"],t,18);pos=s["m_snapshotPoint"]
            check(unit and unit[0]<t and unit[3] and why in ("alive","revived") and pair==tuple(s[f] for f in OWNER_FIELDS)
                  and teams[pair[0]]!=teams[own] and plane.sample(pos["x"],pos["y"])==(pos["z"],0),"wrong native target")
            if target==357:
                check(unit[1].startswith("Hero") and picks[own][1]==b"GreymaneHeroicAbilityGoForTheThroat" and picks[own][0]<t,"wrong source heroic")
            if not unit[1].startswith("Hero"):
                check(generation==1 and objects[rank].unit_type==unit[1] and (pos["x"],pos["y"])==(fixed(objects[rank].x),fixed(objects[rank].y)),"wrong fixed anchor")
            type_link,=tags[unit[1]]
            rows.append({**r,"m_abil":{**r["m_abil"],"m_abilLink":target},"m_cmdFlags":flags,"m_vector":None,
                         "m_data":{"TargetUnit":{**s,"m_tag":(rank<<22)|generation,"m_snapshotUnitLink":type_link}}})
            order.append([i,t,kind]);counts[str(target)]+=1
        previous=t;cursor+=size
    wire=(folder/"game-inputs.private.bin").read_bytes()
    def equal(payload):
        decoded=[{k:v for k,v in row.items() if k!="_bits"} for row in q.decode_replay_game_events(payload)]
        return decoded==rows and encode_game_events(rows,q)==payload
    check(cursor==len(raw) and order==ledger and equal(wire),"source fields or output bytes differ")
    negatives=[]
    for field in ("m_abilLink","m_tag","m_cmdFlags"):
        trial=list(q.decode_replay_game_events(wire))
        if field=="m_abilLink":trial[0]["m_abil"][field]+=1
        elif field=="m_tag":trial[0]["m_data"]["TargetUnit"][field]^=1
        else:trial[0][field]^=1048576
        changed=encode_game_events(trial,q)
        check(len(list(q.decode_replay_game_events(changed)))==len(rows) and not equal(changed),"wrong projection accepted")
        negatives.append(field)
    return dict(records=len(rows),by_native_link=counts,game_bytes=len(wire),game_sha256=sha256(wire).hexdigest(),
                ledger_bytes=len(index),ledger_sha256=sha256(index).hexdigest(),overlap=0,rejected_mutations=negatives)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","package","supp","baseline","folder","report"):cli.add_argument(k,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    a=vars(cli.parse_args());report=a.pop("report");report.write_bytes((json.dumps(audit(**a),indent=2)+"\n").encode())
