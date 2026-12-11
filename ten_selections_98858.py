"""Rebuild complete TEN singleton selections using owner-bound 98858 captures and the historical-layout wells map."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from click_controls_98858 import catalog_files, LIBS
from encoders import encode_game_events
from first_sync_selections import encode_frame
from hero_camera_lifetimes import core_horizon, independent_histories, lobby_predictions, timers
from hero_revive_wire import source_curve
from literal_inputs_98785 import check, pinned, digest
from match_selections import at
from native_controls_98858 import ROOT
from opening_birth_wire import FIELDS, model, target_protocol
from predict_camp_captures import SOURCE
from selection_controls_98858 import cases, field_shape
from target_clicks_98858 import map_binding
from well_resources_98785 import WELLS

BASE_GAME=(208335,"8caf08132c88e969da41b9ac60d8155a1b3c8d5ebc22754a297f1fb7822a2d7a")
BASE_ORDINALS=(363655,"f5b943e7ca6723319aaf7c21845f1378a8c76ce2346ccecc2865cb7cfc479d55")


def normalized(row):
    return {k:v for k,v in row.items() if k!="_bits"}


def generate(source,gate,wells,curve,catalogs,tracker,controls,returns,baseline,output):
    pinned(source,635140,SOURCE)
    refs=json.loads(pinned(controls,17547,"fc78800d788dc5431d7eb8291fc61895d03bb71fc1273c642d11d1b56c18e313"))
    exits=json.loads(pinned(returns,6110,"c2cca291baf1d453abe5efe4230f4a54e2a39245498e03a0a73317dad3c78466"))
    src_exits={r["ordinal"]:r for ref in exits if ref["build"]==41810 and ref["sha256"]==SOURCE for r in ref["returns"]}
    target_exits=[r for ref in exits if ref["build"]==98858 and ref["control_group_updates"]==0 for r in ref["returns"]]
    check(len(src_exits)==4 and len(target_exits)==13 and all(r["reconstructed_from_primary"] for r in list(src_exits.values())+target_exits),
          "Unverified hero return")
    delays={r["delay"] for r in target_exits}
    transfers=[ref["first_vehicle_delays"] for ref in refs if ref["first_vehicle_delays"]]
    check(len(transfers)==5 and transfers.count([1])==3 and transfers.count([2])==2,"Unexpected initial vehicle evidence")
    links=defaultdict(set)
    holders=defaultdict(set)
    for ref in refs:
        for unit,link,pri,intra,count,n in ref["units"]:
            links[unit].add(link)
        for group,shape,n in ref["singleton_shapes"]:
            unit,link,pri,intra,count=group
            if n>0:
                holders[unit,pri,intra,count,tuple(shape)].add(ref["sha256"])
    files=catalog_files(catalogs)
    lib=files[LIBS+"/mapmechanicslib.galaxy"]
    stock=timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    map_binding(gate,wells,lib,curve,stock)
    old,players,tr,history,events,updates=cases(source,41810)
    p=target_protocol()
    check(len(events)==158 and updates==0,"Unexpected source selection stream")
    startup,heroes,_=model(source,41810,old,gate,lib)
    actual=list(p.decode_replay_tracker_events(pinned(tracker,19219,"5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6")))
    born={(r["m_unitTagIndex"],r["m_unitTagRecycle"]):r for r in actual if r["_eventid"]==1}
    check(len(born)==len(startup)+len(heroes)==182,"Opening allocations differ")
    for r in startup+heroes:
        b=born[r["m_unitTagIndex"],r["m_unitTagRecycle"]]
        check(all(r[k]==b[k] for k in ("_gameloop",*FIELDS)),"Target tracker or starting allocation differs")
    hist=independent_histories(lobby_predictions(source,41810),tr,source_curve(curve),core_horizon(tr,tr[-1]["_gameloop"]))
    dragon,=[k for k,r in born.items() if r["m_unitTypeName"]==b"VehicleDragon" and r["_gameloop"]==0]
    first=next(r["_gameloop"] for r in tr if r.get("m_eventName")==b"DragonKnightActivated")
    baseline_index=json.loads(pinned(baseline/"ordinals.private.json",*BASE_ORDINALS))
    baseline_events=p.decode_replay_game_events(pinned(baseline/"game-inputs.private.bin",*BASE_GAME))
    prior_rows={i:normalized(row) for (i,t,k),row in zip(baseline_index,baseline_events,strict=True) if k==28}
    check(set(prior_rows)=={22,23,24,25},"Different protected selection ordinals")
    seen=set()
    initial={}
    selected={}
    reasons=Counter()
    for i,r,pr,frame in events:
        t,u=r["_gameloop"],r["_userid"]["m_userId"]
        d=r["m_delta"]
        check(encode_game_events([dict(r,_gameloop=t-pr)],old)==frame,"Source frame differs")
        shape=field_shape(r)
        first_selection=u not in seen
        seen.add(u)
        if len(d["m_addUnitTags"])!=1 or len(d["m_addSubgroups"])!=1:
            reasons["requires another selection or allocation"]+=1
            continue
        actor=divmod(d["m_addUnitTags"][0],1<<18)
        state=at(history[actor],t)
        if actor not in born or not state or state[0]>=t or not state[3] or state[2]!=players[u]:
            reasons["no prior owned target startup generation"]+=1
            continue
        birth=born[actor]
        unit=state[1]
        check(history[actor][0]==(birth["_gameloop"],birth["m_unitTypeName"].decode(),birth["m_controlPlayerId"],True)
              and birth["m_unitTypeName"].decode()==unit,"Original generation differs from modeled unit")
        g=d["m_addSubgroups"][0]
        attributes=g["m_subgroupPriority"],g["m_intraSubgroupPriority"],g["m_count"]
        evidence=(unit,*attributes,shape)
        if actor in hist:
            owner,hero,life=hist[actor]
            alive=at(life,t)
            check(owner==players[u] and hero.decode()==unit and alive and alive[0]<t and alive[1],"Primary not alive and owned")
            if i in src_exits:
                ret=src_exits[i]
                check(shape==(10,0,"ZeroIndices") and ret["hero"]==unit and ret["delay"] in delays,"Source return differs")
                if (u,actor) not in initial:
                    reasons["earlier verified owner selection unavailable"]+=1
                    continue
                prev=initial[u,actor]
                g0=prev["m_delta"]["m_addSubgroups"][0]
                check(tuple(g0[k] for k in ("m_subgroupPriority","m_intraSubgroupPriority","m_count"))==attributes,
                      "Earlier source selection or target group changed")
                mode="return to primary"
            elif first_selection and shape==(10,0,"None"):
                mode="initial primary"
            else:
                reasons["unverified primary selection change"]+=1
                continue
        elif actor==dragon and t==first+1 and state[0]==first and shape==(10,0,"ZeroIndices"):
            mode="first vehicle"
        else:
            reasons["unverified placed unit transition"]+=1
            continue
        if mode!="return to primary" and not holders[evidence]:
            reasons["missing typed owner selection: "+unit]+=1
            continue
        check(len(links[unit])==1,"Conflicting or absent native link")
        row=normalized(deepcopy(r))
        row["m_delta"]["m_addSubgroups"][0]["m_unitLink"]=next(iter(links[unit]))
        row["m_delta"]["m_addUnitTags"]=[actor[0]<<22|actor[1]]
        if mode=="initial primary":
            initial[u,actor]=row
        elif mode=="return to primary":
            check(all(row["m_delta"][k]==prev["m_delta"][k] for k in ("m_addSubgroups","m_addUnitTags")),
                  "Target return is not the previously admitted starting primary")
        if i in prior_rows:
            check(row==prior_rows[i],"Different earlier projected selection")
        selected[i]=(row,mode)
    check(set(prior_rows)<=set(selected) and len(selected)==13,"Unexpected number of complete selections")
    fresh={i:r for i,(r,_) in selected.items() if i not in prior_rows}
    check(not {i for i,t,k in baseline_index}&fresh.keys(),"New selection overlaps a prior input")
    wire=encode_game_events(list(fresh.values()),p)
    independent=[]; prev=0
    for i,row in fresh.items():
        independent.append(encode_frame(row,prev,p))
        prev=row["_gameloop"]
    check(b"".join(independent)==wire and [normalized(r) for r in p.decode_replay_game_events(wire)]==list(fresh.values()),"New frames differ")
    ledger=json.dumps([[i,r["_gameloop"],28] for i,r in fresh.items()],separators=(",",":")).encode()
    check(not output.exists(),"Use a fresh output directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(build=98858,root=ROOT,map_sha256=WELLS,source_sha256=SOURCE,source_selections=len(events),qualified=len(selected),
                existing=len(prior_rows),additional=len(fresh),native_replays=len(refs),physical_frames=sum(r["selection_frames"] for r in refs),
                physical_bytes=sum(r["selection_bytes"] for r in refs),native_vehicle_delays=transfers,source_returns=len(src_exits),
                physical_returns=sum(len(ref["returns"]) for ref in exits if ref["build"]==98858),physical_returns_without_group_writes=len(target_exits),
                additions_by_role=dict(Counter(selected[i][1] for i in fresh)),withheld=dict(reasons),
                typed_links={u:sorted(v) for u,v in sorted(links.items())},wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_bytes=len(ledger),ledger_sha256=digest(ledger),sync_records_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","tracker","controls","returns","baseline","output","receipt"):
        cli.add_argument(name,type=Path)
    a=vars(cli.parse_args())
    receipt=a.pop("receipt")
    report=generate(**a)
    with receipt.open("xb") as file:file.write((json.dumps(report,indent=2)+"\n").encode())
    print(report)
