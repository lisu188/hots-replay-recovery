"""Verify the selection immediately after an occupied Dragon Knight dies."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from encoders import encode_game_events
from first_sync_selections import encode_frame
from literal_inputs_98785 import check, pinned, digest
from match_selections import at
from native_controls_98858 import EXPECTED
from predict_camp_captures import SOURCE
from selection_controls_98858 import cases, field_shape


def sequence(job):
    path,key,size,build=job
    pinned(path,size,key)
    p,players,tr,hist,events,updates=cases(path,build)
    bits=18 if build==41810 else 22
    primary={(r["m_unitTagIndex"],r["m_unitTagRecycle"]):r["m_controlPlayerId"] for r in tr
             if r["_eventid"]==1 and 0<r["_gameloop"]<=82 and r["m_unitTypeName"].startswith(b"Hero")}
    prior={}
    earliest={}
    returns=[]
    for i,r,previous,frame in events:
        u,t=r["_userid"]["m_userId"],r["_gameloop"]
        if r["m_controlGroupId"]!=10: continue
        d=r["m_delta"]
        a=d["m_addUnitTags"]
        if len(a)==1 and len(d["m_addSubgroups"])==1:
            actor=divmod(a[0],1<<bits)
            state=at(hist.get(actor,()),t)
            if (state and state[0]<t and state[3] and state[2]==players.get(u) and primary.get(actor)==players.get(u)
                    and field_shape(r)==(10,0,"None")):
                earliest.setdefault((u,actor),(i,d["m_addSubgroups"],a))
            earlier=prior.get(u)
            if earlier and primary.get(actor)==players.get(u) and state and state[3] and state[2]==players[u] and state[0]<t:
                last_i,last_tick,vehicle=earlier
                steps=hist[vehicle]
                death=[x[0] for x in steps if x[1]=="VehicleDragon" and not x[3] and last_tick<x[0]<t]
                if len(death)==1 and field_shape(r)==(10,0,"ZeroIndices"):
                    group=d["m_addSubgroups"][0]
                    check(encode_game_events([dict(r,_gameloop=t-previous)],p)==frame,"Different original return")
                    if build==98858:check(encode_frame(r,previous,p)==frame,"Different native return")
                    old=earliest.get((u,actor))
                    reconstructed=False
                    if old and old[0]<last_i:
                        predicted=dict(r,m_controlGroupId=10,m_delta=dict(m_subgroupIndex=0,m_removeMask={"ZeroIndices":[]},
                                       m_addSubgroups=old[1],m_addUnitTags=old[2]))
                        reconstructed=encode_game_events([dict(predicted,_gameloop=t-previous)],p)==frame
                        check(reconstructed,"Initial primary selection failed to predict the return")
                    returns.append(dict(ordinal=i,prior_vehicle_selection=last_i,delay=t-death[0],hero=state[1],
                                        reconstructed_from_primary=reconstructed,
                                        priority=group["m_subgroupPriority"],intra=group["m_intraSubgroupPriority"],count=group["m_count"]))
            if state and state[1]=="VehicleDragon" and state[3] and state[2]==players.get(u) and state[0]<t and field_shape(r)==(10,0,"ZeroIndices"):
                prior[u]=(i,t,actor)
                continue
        prior.pop(u,None)
    return dict(sha256=key,build=build,control_group_updates=updates,returns=returns)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("controls",nargs=5,type=Path)
    a=cli.parse_args()
    paths={digest(path.read_bytes()):path for path in a.controls}
    check(set(paths)==set(EXPECTED),"Need the physical Dragon Shire cohort")
    jobs=[(a.source,SOURCE,635140,41810)]+[(paths[k],k,EXPECTED[k],98858) for k in sorted(EXPECTED)]
    with ProcessPoolExecutor(3) as pool:result=list(pool.map(sequence,jobs))
    with a.output.open("xb") as file:file.write((json.dumps(result,indent=2)+"\n").encode())
    print([[r["build"],len(r["returns"]),sorted({item["delay"] for item in r["returns"]})] for r in result])
