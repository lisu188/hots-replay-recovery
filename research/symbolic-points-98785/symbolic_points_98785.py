"""Test whether TEN's no-issue point/update pairs have a physical current-build command object reference."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from first_sound_timing import verify_manifest
from first_tier_inputs_98785 import ABATHUR
from literal_inputs_98785 import CONTROLS, CURRENT, DRAGON, check, native_row, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import MAP, SOURCE
from symbolic_command_starts import FAMILY, audit, members, relation
from terrain_snapshot_height import SyncTerrain
from verify_command_manager import verify as verify_manager
from lift_protocol_98785 import NEW_PE, OLD_PE
from verify_dispatch_group_native import TEXT

OLD = {
    '7efa1c335816eebe802747ae4b16252ed22fcd8387b09d24b115b2917542b52a',
    '2fca3c78d0e459d4452e3fb1f41ff3fce22b9c1f8f113019389195ff171bf618',
    '8c4fb83989b528ea3227f6c97758293d1f650e33caa3d38c6a2a84d27ab0850d',
}
STOCK='f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f'
PACKAGES={'0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35':2206738,
          'd01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2':2208125}


def height_status(grid,point):
    try:
        z,remainder=grid.sample(point['x'],point['y'])
    except ValueError:
        return 'unsupported'
    return 'exact' if (z,remainder)==(point['z'],0) else 'different'


def current_case(args):
    fingerprint, path, size, grid=args
    proto=target_protocol()
    game,_,_,_=read_case(path,fingerprint,size,CURRENT,proto)
    issuers={}
    previous={}
    unresolved=Counter()
    counts=Counter()
    pairs=Counter()
    relationships=Counter()
    updated=set()
    states=Counter()
    geometry_counts=Counter()
    for i,r in enumerate(proto.decode_replay_game_events(game)):
        k=r['_eventid']
        if k not in FAMILY:
            continue
        user=r['_userid']['m_userId']
        seq=r.get('m_sequence')
        key=(user,seq)
        if k==27:
            count,_=issuers.get(key,(0,None))
            issuers[key]=(count+1,r)
        elif k in (103,104):
            if grid is not None and k==104:
                geometry_counts[height_status(grid,r['m_target'])]+=1
            n,creator=issuers.get(key,(0,None))
            counts[(k,'no_earlier' if n==0 else 'one_earlier' if n==1 else 'multiple_earlier')]+=1
            if n==0:unresolved[(k,key)]+=1
            if k==104 and key not in updated:
                updated.add(key)
                if n==1:
                    prior_kind=next(iter(creator['m_data']))
                    relationships[(prior_kind,relation(creator,r),'explicit' if creator['m_abil'] else 'implicit')]+=1
            if k==103:
                state=r['m_state']
                states[state]+=1
                prev=previous.get(user)
                if prev and prev[0]==104 and prev[1]==r['_gameloop']:
                    eq=prev[2] is not None and seq==prev[2]
                    pairs[(state,'same_numeric' if eq else 'different_or_absent')]+=1
        previous[user]=(k,r['_gameloop'],seq)
    def compact(c):
        return {'/'.join(map(str,k)):v for k,v in sorted(c.items())}
    return dict(sha256=fingerprint,game_sha256=sha256(game).hexdigest(),manager_states=dict(sorted(states.items())),
                prior_same_user_issue=compact(counts),paired_point_manager=compact(pairs),
                events_without_earlier_or_later_issue={str(k):sum(v for (event,key),v in unresolved.items()
                            if event==k and key not in issuers) for k in (103,104)},
                first_points_linked_to_one_earlier_issue=compact(relationships),
                dragon_point_z_compared_with_exact_stock_grid=dict(sorted(geometry_counts.items())))


def old_case(args):
    h,path=args
    entries,report=audit(path,h,41810)
    return dict(sha256=h,game_sha256=report['game_sha256'],
                symbolic_points=sum(row[5]==104 for row in entries),
                paired_numeric_points=report['paired_state2_contexts'],
                later_target_comparison=report['later_issue_target_comparison'],
                all_physical_state2_frames=report['physical_state2_frames'])


def manager(executable,section,new_executable):
    observed=verify_manager(executable,section)
    old=pinned(executable,*OLD_PE)
    new=pinned(new_executable,*NEW_PE)
    code=pinned(section,*TEXT)
    # Exact anchors are controls for distinguishing old verified text from both on-disk files.
    # Absence of such a sequence establishes no behavior for its relocated equivalent.
    anchors={
        'object_lookup_head':'4c8b4110488b410849c1e0044c03c0',
        'object_lookup_loop':'488b084885c9740539515074064883c010ebe8488bc1c333c0c3',
        'state_dispatch':'8b463085c0741a83e801740a83f801751b0fb6d0eb0d488b07b201488bcfff502833d2',
        'state_producer':'8b470c488bd7c1e81383e001ffc0894630',
    }
    counts={}
    for label,hexadecimal in anchors.items():
        pattern=bytes.fromhex(hexadecimal)
        values=[b.count(pattern) for b in (old,code,new)]
        check(values==[0,1,0],'Unexpected exact static anchor count')
        counts[label]={'raw_98348':values[0],'verified_text_98348':values[1],'raw_98785':values[2]}
    return dict(build=observed['build'],new_executable_sha256=NEW_PE[1],old_executable_sha256=OLD_PE[1],
                old_verified_text_sha256=TEXT[1],state_arguments=observed['manager_state_argument_sequences'],
                old_lookup_only_verified=True,new_lookup_implementation_proven=False,exact_anchor_counts=counts)


def geometry(original,stock,custom):
    maps=[(original,MAP,2129774),(stock,STOCK,2228175)]
    for p in custom:
        fingerprint=sha256(p.read_bytes()).hexdigest()
        maps.append((p,fingerprint,PACKAGES[fingerprint]))
    check({h for _,h,_ in maps[2:]}==PACKAGES.keys() and len(custom)==2,'Both custom maps required')
    terrain=[]
    receipts=[]
    for path,h,n in maps:
        pinned(path,n,h)
        with closing(MPQArchive(path)) as arc:
            raw=read_member(arc,'t3SyncHeightMap')
            obj=read_member(arc,'Objects')
        terrain.append(SyncTerrain(raw))
        receipts.append(dict(package_sha256=h,terrain_sha256=sha256(raw).hexdigest(),objects_sha256=sha256(obj).hexdigest(),
                             terrain_bytes=len(raw),grid=[terrain[-1].width,terrain[-1].height]))
    check(all(terrain[0].raw==g.raw for g in terrain[2:]) and
          all(receipts[0]['objects_sha256']==r['objects_sha256'] for r in receipts[2:]),
          'Changed custom terrain or Objects')
    return terrain[0],terrain[1],receipts


def source_case(path,old_terrain,stock_terrain):
    entries,stats=audit(path,SOURCE,41810)
    points=[r for r in entries if r[5]==104]
    wanted={}
    for update,manager,tick,user,seq,_,pt in points:
        check(update not in wanted and manager not in wanted and update<manager,'Repeated or out-of-order pair')
        wanted[update]=(104,tick,user,seq,pt)
        wanted[manager]=(103,tick,user,seq,None)
    p,game,_=members(path,SOURCE,41810)
    target=target_protocol()
    offsets=previous=0
    same_on_wire=Counter()
    xyz=Counter()
    for i,r in enumerate(p.decode_replay_game_events(game)):
        n,rest=divmod(r['_bits'],8)
        check(n>0 and not rest,'Invalid game frame bounds')
        tick=r['_gameloop']
        if i in wanted:
            k,ts,uid,seq,pt=wanted[i]
            check((r['_eventid'],tick,r['_userid']['m_userId'],r['m_sequence'])==(k,ts,uid,seq) and
                  (r['m_target']==pt if k==104 else r['m_state']==2),'Source frame identity differs')
            frame={**r,'_gameloop':tick-previous}
            actual=game[offsets:offsets+n]
            check(encode_game_events([frame],p)==actual,'Old input differs')
            wire=encode_game_events([frame],target)
            model=native_row(r,previous,target)
            check(native_encode([model])==wire and [e.event for e in iter_game_events(wire)]==[model],
                  'Native target codec disagrees')
            parsed,=target.decode_replay_game_events(wire)
            check({k:v for k,v in parsed.items() if k!='_bits'}=={k:v for k,v in frame.items() if k!='_bits'},
                  'Target semantic payload round-trip failed')
            same_on_wire[(k,wire==actual)]+=1
            if pt:
                for which,grid in [('historical_or_custom',old_terrain),('stock',stock_terrain)]:
                    xyz[which+'/'+height_status(grid,pt)]+=1
        offsets+=n
        previous=tick
    check(offsets==len(game) and len(points)==10495 and sum(same_on_wire.values())==len(wanted),'TEN scope differs')
    first=points[0]
    return dict(replay_sha256=SOURCE,game_sha256=stats['game_sha256'],point_pairs=len(points),
                update_and_manager_counts_by_wire_equality={str(k)+'/'+str(eq):v for (k,eq),v in sorted(same_on_wire.items())},
                dual_codec_compatible_frames=len(wanted),lookup_keys_with_any_source_issue=0,
                first=dict(update_ordinal=first[0],manager_ordinal=first[1],loop=first[2],user=first[3],sequence=first[4]),
                later_point_pairs=stats['paired_state2_contexts'].get('point/issued_later',0),
                later_point_target_differs=stats['later_issue_target_comparison'].get('point/changed_point',0),
                recorded_z_compared_with_exact_bilinear_grid=dict(sorted(xyz.items())))


def generate(manifest,source,control_dir,extra_dir,original,stock,executable,section,new_executable,custom):
    paths={h:Path(path) for path,h,build in verify_manifest(json.loads(manifest.read_bytes())) if build==41810}
    orig,current,map_meta=geometry(original,stock,custom)
    managed=manager(executable,section,new_executable)
    jobs=[(h,control_dir/(h+'.StormReplay'),n) for h,n in sorted(CONTROLS.items())]
    jobs.extend((h,extra_dir/(h+'.private.StormReplay'),n) for h,n in sorted({**MORE,ABATHUR:971815}.items()))
    jobs=[(h,path,size,current if h==DRAGON else None) for h,path,size in jobs]
    with ProcessPoolExecutor(max_workers=3) as pool:
        old_rows=pool.map(old_case,[(h,paths[h]) for h in sorted(OLD)])
        current_rows=pool.map(current_case,jobs)
        ten=source_case(source,orig,current)
        return dict(target_build=CURRENT,source=ten,historical_controls=list(old_rows),
                    current_controls=sorted(current_rows,key=lambda r:r['sha256']),maps=map_meta,manager=managed,
                    generated_issues=0,admitted_target_pairs=0,verified_target_sync_records=0)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest','source','control_dir','extra_dir','original','stock','executable','section','new_executable'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('custom',type=Path,nargs=2)
    args=cli.parse_args()
    print(json.dumps(generate(**vars(args)),indent=2))
