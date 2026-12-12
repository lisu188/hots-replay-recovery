"""Invert 98858 Brightwing attacks to their exact physical 41810 frames."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json

from audit_hero_snapshot_orders_98858 import height
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


def reverse(event, before, game, old, grid):
    r=deepcopy(event)
    check(r.pop("m_vector") is None and r["m_cmdFlags"]==256,"Order mode")
    a=r["m_abil"]
    check(a==dict(m_abilLink=26,m_abilCmdIndex=0,m_abilCmdData=None),"Unexpected ability")
    a["m_abilLink"]=31
    unit=r["m_data"]["TargetUnit"]
    check(unit["m_snapshotUnitLink"]==470,"Target link")
    idx,gen=divmod(unit["m_tag"],1<<22)
    check(idx<1024 and 0<gen<1<<18,"Unrepresentable generation")
    unit["m_tag"]=(idx<<18)|gen
    unit["m_snapshotUnitLink"]=64
    xyz=unit["m_snapshotPoint"]
    check(height(grid,xyz["x"],xyz["y"])==xyz["z"]-4096,"Different ground")
    r["_gameloop"]-=before
    check(encode_game_events([r],old)==game,"Original frame differs")


def audit(source,wells,branch):
    pinned(source,635140,SOURCE)
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    old,new=load_protocol(41810),target_protocol()
    candidates={}
    keys=Counter()
    offset=before=0
    for i,r in enumerate(old.decode_replay_game_events(raw)):
        size,rem=divmod(r["_bits"],8)
        check(not rem,"Alignment")
        if r["_eventid"]==27:
            u=r["_userid"]["m_userId"]
            key=(u,r["m_sequence"])
            keys[key]+=1
            if ((r["m_abil"] or {}).get("m_abilLink")==31
                    and r["m_data"].get("TargetUnit",{}).get("m_snapshotUnitLink")==64):
                candidates[i]=(before,raw[offset:offset+size],key)
        offset+=size
        before=r["_gameloop"]
    check(offset==len(raw) and i+1==104257 and len(candidates)==12,"Source population")
    wire=(branch/"game-inputs.private.bin").read_bytes()
    ledger=(branch/"ordinals.private.json").read_bytes()
    rows=[strip(r) for r in new.decode_replay_game_events(wire)]
    check(encode_game_events(rows,new)==wire,"Noncanonical stream")
    run=b""
    for (n,(prior,original,key)),row,idx in zip(candidates.items(),rows,json.loads(ledger),strict=True):
        check(keys[key]==1 and idx==[n,row["_gameloop"],27],"Ambiguous issue or ordinal")
        reverse(row,prior,original,old,grid)
        run+=original
    rejected=0
    for kind in ("ability","flags","owner","height","generation","index","key"):
        changed=deepcopy(row)
        s=changed["m_data"]["TargetUnit"]
        if kind=="ability": changed["m_abil"]["m_abilLink"]+=1
        if kind=="flags": changed["m_cmdFlags"]^=1
        if kind=="owner": s["m_snapshotControlPlayerId"]+=1
        if kind=="height": s["m_snapshotPoint"]["z"]+=1
        if kind=="generation": s["m_tag"]+=1<<18
        if kind=="index": s["m_tag"]+=1<<22
        if kind=="key": changed["m_sequence"]+=1
        try:
            reverse(changed,prior,original,old,grid)
        except ValueError:
            rejected+=1
    check(rejected==7,"Corruption accepted")
    return dict(source=SOURCE,orders=len(rows),original_bytes=len(run),original_frames_sha256=digest(run),
                wire_bytes=len(wire),wire_sha256=digest(wire),index_sha256=digest(ledger),
                mutations_rejected=rejected,simulation_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","wells","branch"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
