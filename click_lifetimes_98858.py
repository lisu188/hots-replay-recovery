"""Measure type-39 clicks relative to recorded births, deaths and slot reuse on Dragon Shire."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from command_snapshot_owners import OwnerHistory
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from merc_laner_births_98858 import MAP, STOCK
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical
from target_clicks_98858 import CONTROL_RECEIPT
from unit_click_inputs import clicks


def births(events):
    by_index=defaultdict(list)
    for r in events:
        if r["_eventid"] in (1,6):
            by_index[r["m_unitTagIndex"]].append((r["_gameloop"],r["m_unitTagRecycle"]))
    return by_index


def next_generation(history,tag,t):
    idx,gen=tag
    seq=history[idx]
    end=bisect_right(seq,t,key=lambda e:e[0])
    if not end:
        return "unknown"
    if seq[end-1][1]!=gen:
        return "reused"
    return "current"


def case(path,key,control):
    modern=key!=SOURCE
    pinned(path,EXPECTED[key] if modern else 635140,key)
    codec=target_protocol() if modern else load_protocol(41810)
    build,bits=(98858,22) if modern else (41810,18)
    with closing(MPQArchive(path)) as arc:
        head=codec.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        details=codec.decode_replay_details(read_member(arc,"replay.details"))
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3,"Replay build")
        if modern:
            check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Current root")
        check(details["m_cacheHandles"][-1][8:].hex()==(STOCK if modern else MAP),"Wrong map")
        raw=read_member(arc,"replay.game.events")
        tracker=read_member(arc,"replay.tracker.events")
    if not modern:
        check(digest(raw)==SOURCE_GAME_SHA256,"Source input mismatch")
    events=list(codec.decode_replay_tracker_events(tracker))
    index=births(events)
    ends={(r["m_unitTagIndex"],r["m_unitTagRecycle"],r["_gameloop"]) for r in events if r["_eventid"]==2}
    confirmed=Counter()
    state=timeline(events)
    owners=OwnerHistory(events)
    counts,live,dead,owners_seen=Counter(),Counter(),Counter(),Counter()
    for i,prev,row,frame in clicks(codec,raw):
        t=row["_gameloop"]
        tag=divmod(row["m_unitTag"],1<<bits)
        note=at(state.get(tag,()),t)
        check(encode_physical(codec,row,prev)==frame,"Source frame")
        if modern:
            check(native_encode([native_row(strip(row),prev,codec)])==frame,"Current native click shape")
        counts["total"]+=1
        if not note:
            counts["absent"]+=1
            continue
        tick,name,who,alive=note
        stage=next_generation(index,tag,t)
        if not alive:
            check((*tag,tick) in ends,"Last inactive state is not a recorded death")
            dead[f"{name}/{t-tick}/{stage}"]+=1
            pair,reason=owners.lookup(row["m_unitTag"],t,bits)
            earlier=at(state[tag],tick-1)
            if (stage=="current" and earlier and earlier[1:]==(name,who,True)
                    and pair==(who,who) and reason in ("constant_lifetime_role_transition_loop",
                                                       "constant_lifetime_role_dead")):
                confirmed[f"{name}/{who}/{t-tick}"]+=1
            counts["death_tick" if t==tick else "after_death"]+=1
        elif tick==t:
            counts["other_transition"]+=1
        else:
            live[name]+=1
            counts["prior_live"]+=1
            pair,reason=owners.lookup(row["m_unitTag"],t,bits)
            if pair and pair==(who,who) and reason in ("alive","revived") and stage=="current":
                owners_seen[f"{name}/{who}"]+=1
    if modern:
        check(counts["total"]==control["clicks"] and live==control["strict_prior_live_clicks_by_type"],
              "Different earlier click cohort")
    return dict(build=build,game=digest(raw),tracker=digest(tracker),counts=counts,live=live,
                after_or_on_death=dead,current_with_both_owners=owners_seen,
                death_with_both_owners=confirmed)


def score(source,paths,reference):
    locations=json.loads(paths.read_bytes())
    raw=reference.read_bytes()
    check(digest(raw)==CONTROL_RECEIPT,"Different click controls")
    lookup={r["sha256"]:r for r in json.loads(raw)["controls"]}
    cases={}
    for key in [SOURCE,*sorted(EXPECTED)]:
        path=source if key==SOURCE else Path(locations[key])
        cases[key]=case(path,key,lookup.get(key))
        print(key[:8],cases[key]["counts"],flush=True)
    check(len({c["game"] for c in cases.values()})==6,"Duplicate case")
    return dict(build=98858,root=ROOT,source=SOURCE,control_receipt=CONTROL_RECEIPT,
                cases=cases,allocation_verified=False,inputs_added=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","paths","reference","output"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    receipt=score(a.source,a.paths,a.reference)
    with a.output.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
