"""Identify the selected allied role independently and invert the detached 98858 Tyrande orders."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_slam_altitude_98858 import compare, primary
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import iter_frames
from tyrande_heal_98858 import BASE, INDEX
from tyrande_heal_controls_98858 import read
from unit_issues_98785 import identity, OwnerHistory
from well_resources_98785 import WELLS

STOCK="a928ba6bba52edb3deb33ba12e11afe097d8817f08dc93b03492a3021baaf2a9"


def identify(freq,modern):
    """Distinguish a direct friendly heal from ordinary attacks and ally-only buffs."""
    candidates={n for n,role in freq if role=="ally" and not freq.get((n,"enemy"))
                and (not modern or freq.get((n,"self")))}
    check(len(candidates)==1,"Ambiguous selected allied spell")
    return next(iter(candidates))


def role(case):
    p,build,raw,tr,users,sides,casters=case
    modern=build==98858
    bits=22 if modern else 18
    owners,states=OwnerHistory(tr),timeline(tr)
    banks=defaultdict(list)
    freq=Counter()
    for r,prev,frame in iter_frames(p,raw):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if u not in casters:
            continue
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            banks[u]=hero.selection(banks[u],r["m_delta"])
        if (k!=27 or not primary(r) or "TargetUnit" not in r["m_data"] or r["m_cmdFlags"]!=256
                or not banks[u] or len(banks[u])!=1):
            continue
        snap=r["m_data"]["TargetUnit"]
        obj=identity(t,snap["m_tag"],states,owners,bits)
        if not obj or obj[2][0] not in sides or not obj[1].startswith("Hero") or not hero.snapshot_agrees(snap,obj[2]):
            continue
        actor=at(states.get(divmod(banks[u][0],1<<bits),()),t)
        if not actor or actor[0]>=t or actor[1:]!=("HeroTyrande",users[u],True):
            continue
        if modern:
            check(native_encode([native_row(r,prev,p)])==frame,"Stock frame")
        else:
            check(encode_game_events([dict(strip(r),_gameloop=t-prev)],p)==frame,"Historical frame")
        relation="self" if snap["m_tag"]==banks[u][0] else "ally" if sides[users[u]]==sides[obj[2][0]] else "enemy"
        freq[r["m_abil"]["m_abilLink"],relation]+=1
    link=identify(freq,modern)
    return link,{key:freq[link,key] for key in ("ally","self","enemy")}


def rebuild(a,case,source,target,labels):
    p,_,game,tr,users,sides,casters=case
    check(digest(game)==SOURCE_GAME_SHA256,"Historical events")
    pinned(a.wells,2240899,WELLS)
    with closing(MPQArchive(a.wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    states=timeline(tr)
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    occupied={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(base),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(occupied)==27034,"Parent ledger")
    used={(r["_userid"]["m_userId"],r["m_sequence"]) for r in occupied.values() if r["_eventid"] in (27,103,104,105)}
    banks,anchors=defaultdict(list),{}
    instances,points=defaultdict(list),defaultdict(set)
    maxkey=Counter()
    possible=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if u in casters and k in (25,29,101,102):
            banks[u]=None
        if u in casters and k==28 and r["m_controlGroupId"]==10:
            banks[u],anchors[u]=hero.selection(banks[u],r["m_delta"]),i
        if k not in (27,103,104,105):
            continue
        seq=r.get("m_sequence") or 0
        high=maxkey[u]
        maxkey[u]=max(high,seq)
        instances[u,seq].append(i)
        snap=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if not snap:
            continue
        xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
        points[snap["m_tag"],t].add(xyz)
        if (k!=27 or i in occupied or not primary(r) or r["m_abil"]["m_abilLink"]!=source
                or r["m_cmdFlags"]!=256 or seq<=high or (u,seq) in used or u not in casters
                or not banks[u] or len(banks[u])!=1 or anchors[u] not in occupied):
            continue
        bank=occupied[anchors[u]]
        actor=banks[u][0]
        if (bank["_eventid"]!=28 or bank["_userid"]!=r["_userid"] or bank["m_controlGroupId"]!=10
                or bank["m_delta"]["m_addUnitTags"]!=[hero.expanded(actor)]):
            continue
        caster=live(actor,t,users[u])
        obj=live(snap["m_tag"],t,snap["m_snapshotControlPlayerId"])
        if not caster or caster[0]!="HeroTyrande" or not obj or obj[0] not in labels:
            continue
        name,pair=obj
        if (not hero.snapshot_agrees(snap,pair) or sides[users[u]]!=sides[pair[0]] or actor==snap["m_tag"]
                or not hero.height_agrees(grid,xyz,name,0)):
            continue
        possible.append((i,strip(r),prev,frame,name,xyz))
    expected=[]
    counts=Counter()
    for i,r,prev,frame,name,xyz in possible:
        snap=r["m_data"]["TargetUnit"]
        if (points[snap["m_tag"],r["_gameloop"]]!={xyz}
                or instances[r["_userid"]["m_userId"],r["m_sequence"]]!=[i]):
            continue
        updated=dict(snap,m_snapshotUnitLink=labels[name],m_tag=hero.expanded(snap["m_tag"]))
        event=dict(r,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=target),m_data={"TargetUnit":updated})
        expected.append((i,r,prev,frame,event))
        counts[name]+=1
    check(len(expected)==20,"Different historical set")
    return p,expected,counts


def audit(a):
    old=read(SOURCE,a.source)
    source,earlier=role(old)
    target,current=role(read(STOCK,a.stock))
    labels=hero.links(a.observations)
    p,expected,counts=rebuild(a,old,source,target,labels)
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    ledger=(a.branch/"ordinals.private.json").read_bytes()
    compare(p,expected,wire,ledger)
    rejected=[]
    def reject(name,body,index):
        try:
            compare(p,expected,body,index)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted damaged input")
    reject("omitted order",wire,json.dumps(json.loads(ledger)[:-1]))
    for field in ("m_abilLink","m_abilCmdIndex","m_sequence","m_cmdFlags","m_timer","m_tag","m_snapshotUnitLink","z"):
        rows=deepcopy([e[4] for e in expected])
        row=rows[0]
        snap=row["m_data"]["TargetUnit"]
        obj=row if field in row else row["m_abil"] if field in row["m_abil"] else snap["m_snapshotPoint"] if field=="z" else snap
        obj[field]+=1
        reject(field,encode_game_events(rows,target_protocol()),ledger)
    return dict(rows=len(expected),source_frames_restored=len(expected),source_link=source,target_link=target,
                stock_sha256=STOCK,stock_mode=current,source_mode=earlier,orders=counts,rejected=rejected,
                target_links={n:labels[n] for n in counts},wire_sha256=digest(wire),ledger_sha256=digest(ledger),
                execution_verified=False,synchronization_verified=False,playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","wells","curve","intervals","parent","branch","stock","observations","output"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    result=audit(args)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result)
