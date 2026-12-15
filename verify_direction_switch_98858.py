"""Audit one observed change of direction in each build against four physical points."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames

CONTROL = "ba45a78b31631b1ef1e5ef6f318786e87c73a3feea8565e9231517f09847aa3d"
CONTROL_GAME = "32476369c84e00f9fda50c322d8f8fecb53fb9b6e3fb3b7d5dc9a59621733a86"
OLD_OBSERVATIONS = (17505,17514,17522,17532)
NEW_OBSERVATIONS = (37075,37094,37118,37130)
OLD_EVENTS = (17479,17486,17512,17513,17530,17531,17542,17543)
NEW_EVENTS = (37042,37069,37087,37112,37127,37148)
IMPLICIT = (0x80108,None,None,None,None)


def read(path,old):
    sha,n,version,expected = ((SOURCE,635140,41810,SOURCE_GAME_SHA256) if old else
                              (CONTROL,1056436,98858,CONTROL_GAME))
    pinned(path,n,sha)
    p = load_protocol(version) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check(v["m_build"]==v["m_baseBuild"]==head["m_dataBuildNum"]==version,"Bad header")
        check(old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Unknown content root")
        tracker = read_member(arc,"replay.tracker.events")
        game = read_member(arc,"replay.game.events")
    check(digest(game)==expected,"Different game member")
    return p,game,list(p.decode_replay_tracker_events(tracker))


def turn(start,end,destination):
    """Use projection on the perpendicular and a forward-ray test. No trigonometry."""
    dx,dy = end[0]-start[0],end[1]-start[1]
    x,y = destination[0]-start[0],destination[1]-start[1]
    dot = dx*x+dy*y
    norm = (dx*dx+dy*dy)*(x*x+y*y)
    check(norm>0,"Stationary or empty comparison")
    # Cauchy identity over integers, independent of the survey's signed cross product.
    sine2 = norm-dot*dot
    if dot<=0 or 256*sine2>=norm:
        return "far"
    return "near" if 16384*sine2<=norm else "between"


def verify(path,old):
    p,game,tracker = read(path,old)
    points = OLD_EVENTS if old else NEW_EVENTS
    samples = OLD_OBSERVATIONS if old else NEW_OBSERVATIONS
    actor,hero,tag,width = ((9,b"HeroBarbarian",47185921,18) if old else
                            (7,b"HeroDeckard",872415233,22))
    pid, = [e["m_playerId"] for e in tracker if e["_eventid"]==9 and e["m_userId"]==actor]
    birth, = [e for e in tracker if e["_eventid"]==1 and
              (e["m_unitTagIndex"],e["m_unitTagRecycle"])==divmod(tag,1<<width)]
    check((birth["m_controlPlayerId"],birth["m_unitTypeName"])==(pid,hero),"Different birth")
    data = {}
    evidence = {}
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        if i>points[-1]:
            break
        own = r["_userid"]["m_userId"]==actor
        if old and own and 17382<i<points[0]:
            check(r["_eventid"] not in (25,27,101,102),"Different prior descriptor")
        if not (i in samples or (points[0]<=i and r["_eventid"] in FILTER and own) or (old and i==17382)):
            continue
        check(encode_physical(p,r,prev)==frame,"Source frame does not reproduce")
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Current frame mismatch")
        data[i] = strip(r)
        evidence[i] = digest(frame)
    check(set(data)==set(points)|set(samples)|({17382} if old else set()),"Different local history")
    chain = [data[i] for i in points]
    if old:
        expected = [(104,None,None),(103,None,0),(104,438,None),(103,438,2),
                    (104,None,None),(103,None,0),(104,439,None),(103,439,2)]
        check(data[17382]["_userid"]==chain[0]["_userid"] and
              descriptor(data[17382])==(0x100108,None,None,None,None),"Wrong prior issue")
        choices = [chain[j] for j in (0,2,4,6)]
    else:
        expected = [(27,910,None),(103,910,0),(27,911,None),(104,911,None),(103,911,0),(27,912,None)]
        check(all(descriptor(r)==IMPLICIT for r in chain if r["_eventid"]==27),"Not implicit")
        choices = [chain[j] for j in (0,2,3,5)]
    check([(r["_eventid"],r["m_sequence"],r.get("m_state")) for r in chain]==expected,"Changed roles")
    tick = choices[1]["_gameloop"]
    check([r["_gameloop"]-tick for r in chain]==([-6,-5,0,0,2,2,3,3] if old else [-4,-1,0,1,2,3]),
          "Different delays")
    observers = {data[i]["_userid"]["m_userId"] for i in samples}
    check(len(observers)==1 and actor not in observers,"Same user or changing observer")
    observed = []
    for offset,i in enumerate(samples):
        r = data[i]
        check(r["_gameloop"]==tick+offset and r["_eventid"]==(105 if old else 27),"Wrong sample")
        target = r["m_target"] if old else r["m_data"]["TargetUnit"]
        check((target["m_tag"],target["m_timer"],target["m_targetUnitFlags"],
               target["m_snapshotControlPlayerId"],target["m_snapshotUpkeepPlayerId"])==
              (tag,0,111,pid,pid),"Different unit or owners")
        snap = target["m_snapshotPoint"]
        observed.append((snap["x"],snap["y"]))
    # Check there was no death, revival, owner or type change during the samples.
    life = [e for e in tracker if e["_eventid"] in (1,2,3,4,6,12) and
            (e["m_unitTagIndex"],e["m_unitTagRecycle"])==divmod(tag,1<<width)
            and e["_gameloop"]<=tick+3]
    live = False
    for e in life:
        check(e["_gameloop"]<tick and e["_eventid"] in (1,2,12),"Unstable actor")
        live = e["_eventid"]!=2
    check(live,"Not living")
    targets = [r["m_target"] if r["_eventid"]==104 else r["m_data"]["TargetPoint"] for r in choices]
    result = [[turn(start,end,(dest["x"],dest["y"])) for dest in targets]
              for start,end in zip(observed,observed[1:])]
    check(result==[["near","far","far","far"]]*2+[["far","near","far","far"]],"Direction differs")
    if old:
        # Solely from the earlier historical descriptor, its known mapping, and the pair itself.
        issuer = dict(data[17382],m_cmdFlags=0x80108,m_sequence=chain[3]["m_sequence"],
                      _gameloop=tick,m_data={"TargetPoint":targets[1]},m_vector=None)
        follow = [dict(e,m_sequence=issuer["m_sequence"]) for e in chain[4:6]]
        projected = [issuer,*follow]
    else:
        projected = chain[2:5]
    check(descriptor(projected[0])==IMPLICIT and
          all(v["m_sequence"]==projected[0]["m_sequence"] for v in projected),"Other command")
    modern = target_protocol()
    payload = encode_game_events(projected,modern)
    frames = [native_row(r,projected[i-1]["_gameloop"] if i else 0,modern) for i,r in enumerate(projected)]
    check([strip(r) for r in modern.decode_replay_game_events(payload)]==projected and
          [r.event for r in iter_game_events(payload)]==frames and native_encode(frames)==payload,
          "Three-frame representation differs")
    return dict(build=41810 if old else 98858,recording=SOURCE if old else CONTROL,
                source_points=points,observations=samples,alignment=result,
                roles=[v["_eventid"] for v in projected],frame_digests=evidence,
                detached_size=len(payload),detached_digest=digest(payload),conditional=old)


def compare(source,modern):
    first = verify(source,True)
    second = verify(modern,False)
    check(first["roles"]==second["roles"]==[27,104,103] and
          first["alignment"]==second["alignment"],"Different turn structure")
    return dict(legacy=first,reference=second,inputs_added=0,dispatch_proven=False,
                exact_destination_proven=False,playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("modern",type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.source,args.modern),sort_keys=True,indent=2))
