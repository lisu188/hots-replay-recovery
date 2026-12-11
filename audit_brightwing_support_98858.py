"""Verify every available original issue field against the detached support-input branch."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from command_snapshot_owners import OWNER_FIELDS,OwnerHistory
from encoders import encode_game_events
from literal_inputs_98785 import check,pinned
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from terrain_snapshot_height import SyncTerrain


CASES={"4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd",
       "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c",
       "d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c",
       "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892"}


def read(path,p):
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    caster={s["m_userId"]:setup[s["m_userId"]] for s in slots if s.get("m_hero")==b"FaerieDragon" and s["m_control"]==2}
    teams={setup[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_control"]==2}
    return raw,timeline(tr),OwnerHistory(tr),caster,teams


def audit(source,mapfile,snapshot_receipt,base,folder,controls,latest_baseline=None):
    old,current=load_protocol(41810),target_protocol()
    pinned(source,635140,"e8f167cbb163f178c3f01c0eaf6eba393d9f010c2eec533e3ca82c35e7f4c824")
    pinned(mapfile,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    check({sha256(c.read_bytes()).hexdigest() for c in controls}==CASES and len(controls)==4,"wrong native controls")
    with closing(MPQArchive(mapfile)) as a:
        terrain=SyncTerrain(read_member(a,"t3SyncHeightMap"))
    witness=Counter();links=defaultdict(set)
    for path in controls:
        game,st,owners,casters,_=read(path,current)
        for r in current.decode_replay_game_events(game):
            if r["_eventid"]!=27 or not r["m_abil"]:continue
            u,t=r["_userid"]["m_userId"],r["_gameloop"];link=r["m_abil"]["m_abilLink"]; form,=r["m_data"]
            if u in casters and link in (186,269,270):
                witness[link,form,r["m_cmdFlags"]]+=1
            if form!="TargetUnit":continue
            s=r["m_data"]["TargetUnit"];unit=at(st.get(divmod(s["m_tag"],1<<22),()),t)
            pair,why=owners.lookup(s["m_tag"],t,22)
            if unit and unit[3] and unit[0]<t and why in ("alive","revived") and pair==tuple(s[n] for n in OWNER_FIELDS) and (s["m_targetUnitFlags"],s["m_timer"])==(111,0):
                links[unit[1]].add(s["m_snapshotUnitLink"])
    supp=snapshot_receipt.read_bytes()
    check(sha256(supp).hexdigest()=="20c9e6668e8fcb350a925481a43de750065de2fc132354d72948c209d9b340c7","wrong extra native controls")
    for n,item in json.loads(supp)["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):
            links[n].add(item["link"])
    data=(folder/"game-inputs.private.bin").read_bytes()
    index=(folder/"ordinals.private.json").read_bytes()
    ledger=json.loads(index); required={i for i,t,k in ledger}
    prior=base.read_bytes()
    check(sha256(prior).hexdigest()=="9fee20c985682033898b8ac392e7ab98a3460d976093414432988bd592468430" and
          not required&{i for i,t,k in json.loads(prior)} and len(required)==len(ledger),"overlap or duplicate")
    game,states,owners,caster,teams=read(source,old)
    (u,pl),=caster.items()
    off=prev=0;selected=set();rows=[];ordinals=[];empty_count=0; admitted=Counter()
    for i,full in enumerate(old.decode_replay_game_events(game)):
        r={k:v for k,v in full.items() if k!="_bits"}
        k,t,who=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        size,left=divmod(full["_bits"],8)
        check(not left,"unaligned original")
        if k==28 and u==who:
            d=r["m_delta"];selected=set(remove_items(sorted(selected),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k==27 and who==u and r["m_abil"] and r["m_abil"]["m_abilLink"]==126 and set(r["m_data"])=={"None"}:
            empty_count+=1
            check(i in required,"lost an original empty-target issue")
        if i in required:
            source_link=r["m_abil"]["m_abilLink"];target_link={125:269,126:270,410:186}[source_link]
            form,=r["m_data"];flag={256:256,524544:262400}[r["m_cmdFlags"]]
            check(k==27 and u==who and r["m_abil"]==dict(m_abilLink=source_link,m_abilCmdIndex=0,m_abilCmdData=None)
                  and witness[target_link,form,flag] and encode_game_events([{**r,"_gameloop":t-prev}],old)==game[off:off+size],"wrong issue")
            unit=at(states.get(divmod(next(iter(selected),0),1<<18),()),t)
            check(len(selected)==1 and unit and unit[0]<t and unit[1:]==("HeroFaerieDragon",pl,True),"unbound original caster")
            payload=r["m_data"]
            if form=="TargetUnit":
                s=payload[form];index18,generation=divmod(s["m_tag"],1<<18); st=at(states[index18,generation],t)
                xy=s["m_snapshotPoint"];pair,why=owners.lookup(s["m_tag"],t,18)
                check(st and st[0]<t and st[3] and st[1].startswith("Hero") and why in ("alive","revived") and
                      pair==tuple(s[n] for n in OWNER_FIELDS) and st[2]!=pl and
                      (teams[pl]==teams[st[2]])==(source_link!=410) and
                      terrain.sample(xy["x"],xy["y"])==(xy["z"],0),"wrong original snapshot")
                native,=links[st[1]]
                payload={"TargetUnit":{**s,"m_snapshotUnitLink":native,"m_tag":(index18<<22)|generation}}
            else:
                check(source_link==126 and form=="None" and flag==262400,"different empty branch")
            rows.append({**r,"m_abil":{**r["m_abil"],"m_abilLink":target_link},"m_data":payload,"m_cmdFlags":flag,"m_vector":None})
            ordinals.append([i,t,k]);admitted[target_link,form]+=1
        off,prev=off+size,t
    check(off==len(game) and ordinals==ledger and empty_count==9,"source ledger mismatch")
    def compare(payload):
        decoded=[{k:v for k,v in x.items() if k!="_bits"} for x in current.decode_replay_game_events(payload)]
        check(decoded==rows and encode_game_events(rows,current)==payload,"source/native fields differ")
    compare(data)
    negative=[]
    for name in ("erase empty-target flag","reverse projected unit generation"):
        trial=list(current.decode_replay_game_events(data))
        if name.startswith("erase"):
            next(r for r in trial if "None" in r["m_data"])["m_cmdFlags"]=256
        else:
            next(r for r in trial if "TargetUnit" in r["m_data"])["m_data"]["TargetUnit"]["m_tag"]^=1
        bad=encode_game_events(trial,current)
        check(bad!=data and len(list(current.decode_replay_game_events(bad)))==len(rows),"ineffective negative")
        try:compare(bad)
        except ValueError as exc:
            check(str(exc)=="source/native fields differ","unexpected negative failure")
            negative.append(name)
        else:raise ValueError("accepted wrong projection")
    result=dict(records=len(rows),game_bytes=len(data),game_sha256=sha256(data).hexdigest(),ledger_bytes=len(index),
                ledger_sha256=sha256(index).hexdigest(),empty_target_inputs=empty_count,overlapping_prior_ordinals=0,
                forms={f"{a}/{b}":n for (a,b),n in admitted.items()},rejected_mutations=negative)
    if latest_baseline:
        final_index=pinned(latest_baseline/"ordinals.private.json",367674,"1ad2a83446677ce17afab28bb4866f09e29f733a1c9a267a58c93cc644cab888")
        final_wire=pinned(latest_baseline/"game-inputs.private.bin",211787,"988377adc781492e7fb1ca7659d675aacdacdf1d77f8a2e267632f6095d35a00")
        records=json.loads(final_index); decoded=list(current.decode_replay_game_events(final_wire))
        existing={i for i,_,_ in records}
        check(len(existing)==len(records)==len(decoded)==22326 and not existing&required and
              [(t,k) for _,t,k in records]==[(r["_gameloop"],r["_eventid"]) for r in decoded] and
              {i for i,_,_ in json.loads(prior)}<=existing,"latest input baseline or source overlap")
        result["latest_baseline"]=dict(rows=len(existing),ledger_sha256=sha256(final_index).hexdigest(),
                                       wire_sha256=sha256(final_wire).hexdigest(),overlap=0,distinct_union=len(existing|required))
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","mapfile","snapshot_receipt","base","folder","report"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    cli.add_argument("--latest-baseline",type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(audit(**args),indent=2)+"\n").encode())
