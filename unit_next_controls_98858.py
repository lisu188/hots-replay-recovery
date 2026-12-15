"""Measure masked closures after unit orders across 75 labelled controls."""
from argparse import ArgumentParser
from functools import partial
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from order_exposure_98858 import target
from ordinary_transition_98858 import receipt, load_protocol, SCHEMAS, GAME, REPLAY, EXAMPLE
from paired_point_starts_98858 import TRACKED
from single_prefix_98858 import REPORT


def windows(masked):
    """Only ticks, kinds, issue keys, manager states. No update or close keys."""
    uses = Counter(q for t,k,q,state in masked if k == 27)
    high = 0
    for i,(t,k,q,state) in enumerate(masked):
        if k != 27:
            continue
        fresh = q and q > high
        high = max(q or 0,high)
        if not i or not fresh or uses[q] != 1 or uses[q+1] != 1:
            continue
        c, units = i+1, 0
        while c < len(masked) and masked[c][1] in (104,105):
            units += masked[c][1] == 105
            c += 1
        if not units or c+1 >= len(masked) or masked[c][1:] != (103,None,0):
            continue
        if masked[c+1][1:3] == (27,q+1) and masked[c+1][0] > masked[c][0]:
            yield i,c,q,t-masked[i-1][0]


def score(rows, read, close, *, endings=False):
    result = Counter()
    masked = [(t,k,q if k==27 else None,s if k==103 else None) for _,t,k,q,_,s,*_ in rows]
    for i,c,q,gap in windows(masked):
        start, end = read(rows[i]),read(rows[c+1])
        if not start or start[0] != "U" or not end:
            continue
        close(rows[c])
        updates = [read(row) for row in rows[i+1:c]]
        roles = ["all"] + (["spaced"] if gap >= 3 else [])
        if endings and all(r[2]==105 for r in rows[i+1:c]):
            roles += ["only105"]
            if gap>=3:
                roles += ["only105_spaced"]
            if masked[i-1][1:]==(103,None,0):
                roles += ["only105_after_close"]
                if gap>=3:
                    roles += ["only105_spaced_after_close"]
        for role in roles:
            result[role+"_runs"] += 1
            if endings:
                actual = rows[c][3]
                if actual is None:
                    result[role+"_unlabelled_close"] += 1
                else:
                    result[role+"_labelled_close"] += 1
                    if actual!=q:
                        result[role+"_wrong_close"] += 1
                if any(row[3]!=q for row in rows[i+1:c]):
                    result[role+"_foreign_runs"] += 1
                    if actual is not None and actual!=q:
                        result[role+"_wrong_after_foreign"] += 1
            prev = start
            for event,update in zip(rows[i+1:c],updates,strict=True):
                suffix = "unit" if update[0] == "U" else "point"
                result[role+"_"+suffix] += 1
                if event[3] != q:
                    result[role+"_wrong_"+suffix] += 1
                if prev[0] == update[0] == "U" and prev[2][2] == update[2][2]:
                    tag = update[2][2]
                    result[role+"_same_tag"] += 1
                    if 0 < tag < 0xffffffff:
                        result[role+"_same_valid_tag"] += 1
                    if update == prev:
                        result[role+"_identical"] += 1
                prev = update
    return result


def modern(job,*,endings=False):
    key,path,idx,proof = job
    meta,users,h = table(idx)
    build = 98785 if proof['group'] == '98785' else 98858
    check(meta['build']==build and digest(path.read_bytes())==key==meta['replay']
          and meta['size']==path.stat().st_size and proof["index"]==h,"Wrong control or index")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,'replay.game.events')
    check(digest(raw)==proof['game']==meta['game'],"Wrong control game member")
    counts = Counter()
    for u,rows in users.items():
        counts.update(score(rows,lambda r:target(raw,r,int(u)),lambda r:physical(raw,r,int(u),False),endings=endings))
    return build,key,counts


def transition(job,*,endings=False):
    build,path,key,member = job
    check(digest(path.read_bytes())==key,"Wrong transition control")
    p = load_protocol(build)
    check(digest(Path(p.__file__).read_bytes().replace(b"\r\n",b"\n"))==SCHEMAS[68509 if build==67679 else build],
          "Wrong transition schema")
    with closing(MPQArchive(path)) as arc:
        raw = arc.read_file('replay.game.events')
    check(digest(raw)==member,"Wrong transition game member")
    users,bits = defaultdict(list),0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        bits += r['_bits']
        k = r['_eventid']
        if k not in TRACKED:
            continue
        shape = None
        ordinary = k==27 and r['m_cmdFlags']==0x80108 and all(r.get(s) is None for s in
                                                             ('m_abil','m_vector','m_otherUnit','m_unitGroup'))
        if k == 105 or (ordinary and "TargetUnit" in r['m_data']):
            t = r['m_target'] if k==105 else r['m_data']['TargetUnit']
            shape = ('U',t['m_snapshotPoint'],tuple(t[s] for s in ('m_targetUnitFlags','m_timer','m_tag',
                       'm_snapshotUnitLink','m_snapshotControlPlayerId','m_snapshotUpkeepPlayerId')))
        elif k==104 or (ordinary and 'TargetPoint' in r['m_data']):
            shape = ('P',)
        users[r['_userid']['m_userId']].append((i,r['_gameloop'],k,r.get('m_sequence'),shape,r.get('m_state')))
    check(bits==8*len(raw),"Incomplete transition decode")
    counts = Counter()
    for rows in users.values():
        counts.update(score(rows,lambda row:row[4],lambda row:None,endings=endings))
    return build,key,counts


def measure(a):
    files = json.loads(a.paths.read_bytes())
    proof = a.inventory.read_bytes()
    check(digest(proof)==REPORT,"Different inventory")
    records = json.loads(proof)['controls']
    check(records.keys()|{SOURCE}==files.keys() and SOURCE not in records,"Unexpected inventory")
    dirs = {'holdout':a.holdout,'final6':a.fresh,'additional10':a.additional}
    jobs = [(h,Path(files[h]),dirs.get(r['group'],a.original)/(h+'.private.z'),r) for h,r in records.items()
            if r['group']!='41810']
    cases = receipt('public-sequence-transition.json','f1e5a15ab36c095a6ed4a3c3abf9fb6f8ebec702346a4680b61b828f99627795')
    others = [(67679,a.hanamura/(EXAMPLE[2]+'.private.StormReplay'),REPLAY,GAME)]
    for r in cases:
        if r['physical_build'] in (66488,68509,75589):
            others.append((r['physical_build'],a.public/(r['git_blob_sha1']+'.private.StormReplay'),
                           r['replay_sha256'],r['game_member_sha256']))
    summary, checks, by_build = defaultdict(Counter),{},Counter()
    with ProcessPoolExecutor(a.workers) as pool:
        for runner,controls in ((transition,others),(modern,jobs)):
            for build,key,counts in pool.map(partial(runner,endings=getattr(a,"endings",False)),controls):
                summary[build].update(counts)
                checks[key] = dict(build=build,counts=counts)
                by_build[build] += 1
    check(by_build=={66488:1,67679:1,68509:1,75589:1,98785:14,98858:57} and len(checks)==75,
          "Unexpected build split")
    return dict(inventory=REPORT,summary=summary,checks=checks)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('paths','original','additional','fresh','holdout','inventory','public','hanamura','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--workers',type=int,choices=(1,2,3),default=2)
    cli.add_argument("--endings",action="store_true",help="Also score closing keys, including unit-only runs")
    args = cli.parse_args()
    result = measure(args)
    with args.output.open('xb') as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(result['summary']))
