"""Recover source-bound Seismic Slam orders with exact two-stage fixed-point ground heights."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from literal_inputs_98785 import SOURCE,check,digest,pinned
from point_sessions_98785 import strip
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit,SNAPSHOTS
from sonya_slam_98785 import observe
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from target_clicks_98858 import CONTROL_RECEIPT
from unit_updates_98858 import geometry, at, OWNER_FIELDS, pack, components


def report_file(path,sha):
    raw = path.read_bytes().replace(b"\r\n",b"\n")
    check(sha in (digest(raw),digest(raw.replace(b"\n",b"\r\n"))),"Different control evidence")
    return json.loads(raw)


def generate(a):
    parent = json.loads(pinned(a.parent/"ordinals.private.json",392563,
        "798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b"))
    used = {i for i,t,k in parent}
    check(len(used)==23790,"Wrong projection")
    targets = report_file(a.snapshots,SNAPSHOTS)["targets"]
    lives = report_file(a.clicks,CONTROL_RECEIPT)["controls"]
    binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,links,reverse,selections,_,_,heroes,cut,plane = geo
    original,counts = observe(a.source,SOURCE,635140,41810)
    check(counts["signatures"]=={str((2097408,111,0)):182},"Wrong Slam family")
    added = []
    audit = []
    withheld = Counter()
    with closing(MPQArchive(a.source)) as arc:
        raw = read_member(arc,"replay.game.events")
    for i,r in enumerate(load_protocol(41810).decode_replay_game_events(raw)):
        if i in used or i not in original:
            continue
        name = original[i][0]
        key = components(r["m_data"]["TargetUnit"]["m_tag"],18)
        if key not in heroes:
            continue
        tick,user = r["_gameloop"],r["_userid"]["m_userId"]
        expected_name,pair,predicted,physical = heroes[key]
        life = at(predicted,tick)
        if expected_name!=name or not life or not life[1] or life[0]>=tick or life!=at(physical,tick) or tick>cut:
            continue
        if not any(c["exact_ordinary_lives"].get(name) for c in lives) or any(c["different_ordinary_lives"].get(name) for c in lives):
            continue
        ref = targets.get(name)
        if not ref or not ref["roles"].get("updates") or not ref["roles"].get("explicit_flags111_timer0"):
            continue
        t = r["m_data"]["TargetUnit"]
        xyz = tuple(t["m_snapshotPoint"][k] for k in "xyz")
        other = {pt for u,points in peers[key,tick].items() if u!=user for pt in points}
        if other and other!={xyz}:
            continue
        x,y,z = xyz
        xy,base,yx,rem = heights(plane,x,y)
        if not rem or xy!=z:
            withheld["not_on_fractional_ground"]+=1
            continue
        old, = links[name]
        check(reverse[old]=={name} and selections[name]=={old},"Type alias")
        current,state = owners.lookup(t["m_tag"],tick,18)
        check(current==pair and state in ("alive","revived") and
              t==dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*key,18),m_snapshotUnitLink=old,
                      **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz))),"Different source target")
        snap = dict(t,m_tag=pack(*key,22),m_snapshotUnitLink=ref["link"])
        converted = dict(strip(r),m_cmdFlags=1048832,m_vector=None,m_data={"TargetUnit":snap})
        added.append((i,converted))
        audit.append(dict(ordinal=i,hero=name,single_error=base-z,vertical_first_error=yx-z))
    check(added,"No fractional ground targets")
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        receipt = emit(added,stage)
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return dict(build=98858,source=SOURCE,map=binding["map_sha256"],parent=23790,fields=receipt,
                orders=audit,withheld=withheld,simulated_positions_verified=False,target_sync_records=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","parent","gate","wells","curve","catalogs","snapshots","clicks","output","report"):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    result=generate(a)
    a.report.write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["fields"])
