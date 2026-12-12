"""Reconstruct original primary-Nova type-39 clicks using the existing opening allocation."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from click_controls_98858 import LIBS, catalog_files
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from hero_camera_lifetimes import timers
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from nova_selection_98858 import NOVA, REF, GAME, MAP, observe, selection_delta
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical
from target_clicks_98858 import map_binding
from unit_click_inputs import ID, clicks, generate as historical_clicks

BASE = (275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX = (436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")


def subject(row,bits,tag,owner,states,owners,blocked):
    word,t = row["m_unitTag"], row["_gameloop"]
    if row["_eventid"] != ID or divmod(word,1 << bits) != tag:
        return None
    state = at(states[tag],t)
    if not state or state[0] >= t or state[1:] != (NOVA,owner,True):
        return None
    if any(lo <= t <= hi for lo,hi,*_ in blocked):
        return None
    pair,status = owners.lookup(word,t,bits)
    return status if pair == (owner,owner) and status in ("alive","revived") else None


def evidence(path,stock,catalogs):
    p = target_protocol()
    _,tag,player,_,exact,different = observe(path,stock,catalogs)
    check(exact[NOVA] == 1 and not different[NOVA], "Unverified native Nova life")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    check(digest(raw) == GAME, "Different control stream")
    states,owners = timeline(tracker),OwnerHistory(tracker)
    counts = Counter()
    for i,prev,row,frame in clicks(p,raw):
        phase = subject(row,22,tag,player,states,owners,())
        if phase:
            check(native_encode([native_row(strip(row),prev,p)]) == frame and
                  encode_physical(p,row,prev) == frame, "Native click frame")
            counts[phase] += 1
    check(counts.total() == 5, "Unexpected Nova control coverage")
    return counts


def project(source,gate,wells,curve,catalogs,intervals,baseline,control,stock,output):
    check(not output.exists(), "Use a fresh destination")
    witnesses = evidence(control,stock,catalogs)
    files = catalog_files(catalogs)
    lib = files[LIBS+"/mapmechanicslib.galaxy"]
    timer = timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    binding = map_binding(gate,wells,lib,curve,timer)
    candidates,_,summary = historical_clicks(source,gate,lib,curve)
    check(len(candidates) == 1702 and summary["source"]["frames"] == 2756, "Opening model")
    (anchor,selection),tag,owner,_,_,_ = observe(source)
    word = (tag[0] << 22) | tag[1]
    p = target_protocol()
    parent = read_parent(baseline,BASE,INDEX,p)
    check(len(parent) == 26365 and parent[anchor] == dict(selection,m_delta=selection_delta(112,word)),
          "Different projected primary selection")
    old,raw,_,_,conflicts = windows(source,intervals)
    check(digest(raw) == SOURCE_GAME_SHA256, "Different source member")
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,owners = timeline(tr),OwnerHistory(tr)
    ordinals,rows,phases = [],[],Counter()
    for i,prev,r,frame in clicks(old,raw):
        phase = subject(r,18,tag,owner,states,owners,conflicts.get(tag,()))
        if not phase:
            continue
        result = dict(strip(r),m_unitTag=word)
        check(i in candidates and strip(candidates[i]) == result and i not in parent, "Allocation or overlap")
        check(encode_physical(old,r,prev) == frame, "Different original click")
        rows.append(result)
        ordinals.append([i,r["_gameloop"],ID])
        phases[phase] += 1
    check(phases == {"alive":16,"revived":34}, "Different historical coverage")
    raw = encode_game_events(rows,p)
    physical = delta_rows(rows,p)
    check(native_encode(physical) == raw and [f.event for f in iter_game_events(raw)] == physical
          and [strip(r) for r in p.decode_replay_game_events(raw)] == rows, "Click codec")
    ledger = json.dumps(ordinals,separators=(",",":")).encode()
    report = dict(source=SOURCE,baseline=len(parent),build=98858,root=ROOT,map_sha256=binding["map_sha256"],
                  control=REF,control_game=GAME,control_map=MAP,control_clicks=witnesses,
                  source_clicks=2756,opening_candidates=len(candidates),primary_nova=phases,rows=len(rows),
                  wire_bytes=len(raw),wire_sha256=digest(raw),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                  sync_added=0,playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(raw)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","intervals","baseline","control","stock","output"):
        cli.add_argument(key,type=Path)
    print(json.dumps(project(**vars(cli.parse_args())),sort_keys=True,indent=2))
