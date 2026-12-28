"""Independently regenerate every defender order and field from the physical 41810 frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_hero_fields_98858 import line, pack_target, unpack_target
from command_snapshot_owners import OwnerHistory
from defender_targets_98858 import BASE, FIELD_BASE, FIELD_INDEX, LEDGER, MOBILE, ORDER_CONTROLS, PREVIOUS
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


TYPES={"MercDefenderMeleeKnight":(527,290),"MercDefenderRangedMage":(528,291),
       "MercDefenderSiegeGiant":(559,315)}
UNIT_DATA={
    ("HeroBarbarian",261,2097408):(261,1048832),
    ("HeroGreymane",551,2097408):(354,1048832),
    ("HeroKaelthas",572,2097408):(387,1048832),
    ("HeroKaelthas",572,256):(387,256),
}


def references(directory):
    cases=json.loads(pinned(directory/"mobile-target-controls-98858.json",32073,MOBILE))
    extra=json.loads(pinned(directory/"defender-order-controls-98858.json",8337,ORDER_CONTROLS))
    for name,(_,link) in TYPES.items():
        labels=[n for n,item in cases["summary"].items() if item["link"]==link]
        check(labels==[name],"Ambiguous type reference")
        names=[game["grounded"][name] for game in cases["controls"].values()]
        check(len(names)==5 and all(c.get("implicit/524552",0)>0 for c in names)
              and sum(c.get("update",0) for c in names)>0,"Missing physical witness")
    for (actor,_,_),(link,flags) in UNIT_DATA.items():
        label=f"{actor[4:]}/{link}/{flags}"
        check(extra["counts"]["matches"].get(label,0)>0,"Missing spell witness")
        if actor in ("HeroBarbarian","HeroGreymane"):
            check(all(extra["counts"]["labelled"].get(label+"/"+n,0)>0 for n in TYPES),
                  "Missing class-specific targets")
    check("Kaelthas/26/256" not in extra["counts"]["matches"],"Re-evaluate outstanding attack mode")


def read_source(old,game,states,*,types=TYPES,owners=(15,)):
    active=defaultdict(tuple)
    last={}
    frames={}
    evidence=defaultdict(list)
    candidates=[]
    positions=defaultdict(set)
    offset=prior=0
    for i,r in enumerate(old.decode_replay_game_events(game)):
        size,padding=divmod(r.pop("_bits"),8)
        check(not padding,"Unaligned source")
        t,u,k=r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        payload=game[offset:offset+size]
        if k in (25,29,101,102):
            active[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            active[u]=hero.selection(active[u],r["m_delta"])
            last[u]=i
        if k in (27,103,104,105):
            evidence[u,r["m_sequence"]].append((i,t,k))
        if k in (27,105):
            target=r["m_target"] if k==105 else r["m_data"].get("TargetUnit")
            if k==105:
                frames[i]=(r,prior,payload)
            if target:
                word=target["m_tag"]
                xyz=tuple(target["m_snapshotPoint"][c] for c in "xyz")
                positions[word,t].add((u,xyz))
                s=at(states.get(divmod(word,1<<18),()),t)
                if s and s[1] in types and s[3]:
                    check(s[0]<t and s[2] in owners,"Wrong team or exact birth boundary")
                    candidates.append((i,r,prior,payload,active[u],last.get(u),s[1]))
        prior=t
        offset+=size
    check(i==104256 and offset==len(game) and len(frames)==10851,"Incomplete input coverage")
    return candidates,frames,evidence,positions


def recover(cases,old,owners,positions,live,users,baseline,grid,evidence):
    attempts={}
    fields={}
    skipped=Counter()
    repeated=set()
    tags=set()
    for i,r,before,frame,selected,anchor,name in cases:
        k,u,t=r["_eventid"],r["_userid"]["m_userId"],r["_gameloop"]
        check(i not in baseline and 0<t<19521,"Overlapping or terminal source row")
        check(encode_game_events([dict(r,_gameloop=t-before)],old)==frame,"Source frame")
        target=r["m_target"] if k==105 else r["m_data"]["TargetUnit"]
        word=target["m_tag"]
        tags.add(word)
        check(owners.lookup(word,t,18)==((15,15),"alive") and
              (target["m_snapshotControlPlayerId"],target["m_snapshotUpkeepPlayerId"])==(15,15)
              and (target["m_targetUnitFlags"],target["m_timer"])==(111,0),"Nonordinary target")
        check(target["m_snapshotUnitLink"]==TYPES[name][0],"Unexpected source type")
        xyz=tuple(target["m_snapshotPoint"][key] for key in "xyz")
        seen=positions[word,t]
        check({p for _,p in seen}=={xyz},"Inconsistent historical coordinates")
        ground=hero.height(grid,*xyz[:2])
        if xyz[2]!=ground:
            check(name=="MercDefenderSiegeGiant" and ground is not None,"Unexpected different height")
            skipped[f"{k}/height/{xyz[2]-ground}"]+=1
            continue
        moved=dict(target,m_tag=hero.expanded(word),m_snapshotUnitLink=TYPES[name][1])
        if k==105:
            fields[i]=(name,moved,any(other!=u for other,_ in seen))
            continue
        check(selected and len(selected)==1 and anchor in baseline,"Missing selection")
        actor,=selected
        selection=baseline[anchor]
        check(selection["_eventid"]==28 and selection["_userid"]==r["_userid"]
              and selection["m_controlGroupId"]==10
              and selection["m_delta"]["m_addUnitTags"]==[hero.expanded(actor)],"Actor mismatch")
        caster=live(actor,t,users[u])
        check(caster and caster[1][0]==users[u],"Dead issuer")
        a=r["m_abil"]
        check(r["m_otherUnit"] is r["m_unitGroup"] is None and type(r["m_sequence"]) is int
              and r["m_sequence"]>0,"Unsupported command")
        if a is None:
            check(r["m_cmdFlags"]==1048840,"Unexpected implicit shape")
            flags,ability=524552,None
        else:
            check(a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None,"Different command")
            key=caster[0],a["m_abilLink"],r["m_cmdFlags"]
            if key==("HeroKaelthas",31,256):
                skipped["missing_attack_mode"]+=1
                continue
            check(key in UNIT_DATA,"Unverified spell")
            link,flags=UNIT_DATA[key]
            ability=dict(a,m_abilLink=link)
        track=evidence[u,r["m_sequence"]]
        issues=[n for n,_,kind in track if kind==27]
        if len(issues)>1:
            check(len(track)==len(issues)==2 and a is None,"Ambiguous consumer")
            repeated.add(tuple(issues))
        attempts[i]=dict(r,m_cmdFlags=flags,m_abil=ability,m_vector=None,m_data={"TargetUnit":moved})
    for i,j in repeated:
        first,last=attempts[i],attempts[j]
        check(0<last["_gameloop"]-first["_gameloop"]<=3 and
              dict(first,_gameloop=last["_gameloop"])==last,"Different repeated order")
    check(skipped=={"27/height/8192":1,"105/height/6832":1,"missing_attack_mode":6}
          and len(attempts)==201 and len(fields)==854 and len(repeated)==3 and len(tags)==38,
          "Incomplete classification")
    return attempts,fields,skipped

def verify_orders(directory,new,attempts):
    ledger=[[i,r["_gameloop"],27] for i,r in sorted(attempts.items())]
    orders=[attempts[i] for i,_,_ in ledger]
    native=[native_row(r,orders[j-1]["_gameloop"] if j else 0,new) for j,r in enumerate(orders)]
    wire=native_encode(native)
    index=json.dumps(ledger,separators=(",",":")).encode()
    check(encode_game_events(orders,new)==wire and [f.event for f in iter_game_events(wire)]==native,
          "Order encoder disagreement")
    check([strip(r) for r in new.decode_replay_game_events(wire)]==orders,"Order decode disagreement")
    expected=wire,index
    hero.verify(expected,(directory/"game-inputs.private.bin").read_bytes(),
                (directory/"ordinals.private.json").read_bytes())
    # Both owners are 15. Use a valid value other than 15 for tests that edit owners.
    mutations=[(wire[:-1],index),(wire+b"\0",index),(wire,index[:-1]),(wire,index+b" ")]
    target=("m_data","TargetUnit")
    keys=[("_gameloop",),("_userid","m_userId"),("m_sequence",),("m_cmdFlags",)]
    keys+=[target+(key,) for key in ("m_tag","m_snapshotUnitLink","m_targetUnitFlags","m_timer",
                                    "m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId")]
    keys+=[target+("m_snapshotPoint",c) for c in "xyz"]
    for path in keys:
        altered=deepcopy(orders[-1])
        part=altered
        for key in path[:-1]:
            part=part[key]
        part[path[-1]]^=1
        mutations.append((encode_game_events(orders[:-1]+[altered],new),index))
    for k in ("m_abilLink","m_abilCmdIndex"):
        changed=deepcopy(orders)
        next(r["m_abil"] for r in changed if r["m_abil"])[k]^=1
        mutations.append((encode_game_events(changed,new),index))
    for j in range(3):
        changed=deepcopy(ledger)
        changed[0][j]^=1
        mutations.append((wire,json.dumps(changed,separators=(",",":")).encode()))
    reject(expected,mutations)
    return dict(rows=len(orders),game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(index)),len(mutations)


def reject(expected,mutations):
    for changed in mutations:
        try:
            hero.verify(expected,*changed)
        except ValueError:
            continue
        raise ValueError("Accepted corrupted stream or index")


def verify_fields(directory,prior,frames,added,old,new,baseline,*,
                  pins=(PREVIOUS,FIELD_BASE,FIELD_INDEX),sizes=(4786,5640)):
    previous,base,ledger=pins
    old_count,expected_count=sizes
    old_manifest=json.loads(pinned(prior/"report.json",*previous))
    raw=pinned(prior/"unit-targets.private.bin",*base)
    idx=pinned(prior/"unit-targets.private.jsonl",*ledger)
    before={entry["ordinal"]:entry for entry in map(json.loads,idx.splitlines())}
    check(len(before)==old_count and before.keys().isdisjoint(added),"Detached overlap")
    old_wire,old_index,wire,index=bytearray(),bytearray(),bytearray(),bytearray()
    counts,peers,seq=Counter(),Counter(),Counter()
    first=None
    for i in sorted(before.keys()|added.keys()):
        row,prev,frame=frames[i]
        t,u=row["_gameloop"],row["_userid"]["m_userId"]
        check(encode_game_events([dict(row,_gameloop=t-prev)],old)==frame,"Source update")
        if i in before:
            entry=before[i]
            offset=entry["offset"]
            data=raw[offset:offset+20]
            check(offset==len(old_wire) and entry["source_frame_sha256"]==digest(frame),"Prior provenance")
            old_index.extend(line(entry))
            old_wire.extend(data)
        else:
            name,snap,other=added[i]
            entry=dict(unit=name,ordinal=i,user=u,loop=t,bits=154,peer_confirmed=other,
                       parent_has_complete_input=False,source_frame_sha256=digest(frame))
            data=pack_target(snap)
            check(unpack_target(data,new)==snap,"Detached decoder mismatch")
            counts[name]+=1
            if other:
                peers[name]+=1
            seq["absent" if row["m_sequence"] is None else "present"]+=1
            if first is None:
                first=len(wire)
        check(entry["parent_has_complete_input"]==(i in baseline),"Wrong complete-input status")
        if i in baseline:
            check(pack_target(baseline[i]["m_target"])==data,"Different target in parent")
        wire.extend(data)
        index.extend(line(dict(entry,offset=len(wire)-20)))
    check(raw==old_wire and idx==old_index,"Changed previous detached records")
    expected=wire,index
    received=(directory/"unit-targets.private.bin").read_bytes(),(directory/"unit-targets.private.jsonl").read_bytes()
    check(received==expected,"Different detached bytes or ledger")
    cases=[]
    for byte in range(first,first+20):
        mutant=wire.copy()
        mutant[byte]^=128
        cases.append((mutant,index))
    cases.extend(((wire,index[:-1]),(wire,index+b" "),(wire+b"\0",index)))
    reject(expected,cases)
    report=json.loads((directory/"report.json").read_bytes())
    check((report["wire_sha256"],report["index_sha256"])==(digest(wire),digest(index))
          and report["wire_bytes"]==len(wire)==expected_count*20,"Field report hashes")
    check(report["target_fields"]==expected_count and report["parent_complete"]==27
          and report["outside_parent"]==expected_count-27
          and report["prior_position_conflicts"]==old_manifest["prior_position_conflicts"]
          and report["admitted"]==Counter(old_manifest["admitted"])+counts and report["added"]==counts
          and report["added_sequences"]==seq and report["peer_confirmed"]==peers
          and report["complete_inputs_added"]==0 and report["allocation_verified"] is False
          and report["positions_simulated"] is False,"Detached report accounting")
    return len(cases)


def audit(source,wells,curve,intervals,observations,parent,prior,result):
    references(observations)
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    old,new=load_protocol(41810),target_protocol()
    with closing(MPQArchive(source)) as arc:
        game=read_member(arc,"replay.game.events")
        tracker=list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    check(digest(game)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    states=timeline(tracker)
    owners=OwnerHistory(tracker)
    users={r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"]==9}
    predicted=hero.independent_histories(hero.lobby_predictions(source,41810),tracker,hero.source_curve(curve),19521)
    live=hero.life_test(intervals,predicted,states,owners)
    rows=new.decode_replay_game_events(pinned(parent/"game-inputs.private.bin",*BASE))
    ledger=json.loads(pinned(parent/"ordinals.private.json",*LEDGER))
    baseline={i:r for (i,t,k),r in zip(ledger,rows,strict=True) if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(baseline)==27067,"Prior coverage")
    cases,frames,evidence,positions=read_source(old,game,states)
    orders,fields,holds=recover(cases,old,owners,positions,live,users,baseline,grid,evidence)
    branch,mutants=verify_orders(result/"orders",new,orders)
    changed=verify_fields(result/"fields",prior,frames,fields,old,new,baseline)
    report=json.loads((result/"report.json").read_bytes())
    check(branch==report["branch"] and report["field_receipt"]==digest((result/"fields/report.json").read_bytes())
          and report["orders"]==ORDER_CONTROLS and report["allocation_verified"] is False,"Report mismatch")
    return dict(orders=branch,new_targets=len(fields),withheld=holds,order_mutations_rejected=mutants,
                field_mutations_rejected=changed,recovered_prior_targets=4786,updates_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","wells","curve","intervals","observations","parent","prior","result"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
