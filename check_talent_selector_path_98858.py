"""Reconstruct the conditional 41 selector path using the receiver's index and tier predicates."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from build_locust_swarm_98785 import ANUB, OLD, Q, plan
from combined_first_purchases import ALIAS
from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import compare, history, load_case, stat
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from source_talent_path_41810 import restore_talent_indices
from talent_inverse_98858 import named_awards, read_report, PROJECTION
from talent_path_98785 import LEVELS, catalogs, stripped, verify_swarm_catalogs
from talent_selector_gate_98858 import EMPTY, purchase

READER = "e3649ded29efbcd3ae43a956cb5f6b003206835231184f473ddac3dbf0e446d7"
WELL = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"


def trees_for(package,manifest,selected,reader,historical):
    pinned(package,2240899,WELL)
    current = selected/"members.private"
    base = current/"mods/heroesdata.stormmod/base.stormdata"
    stock,patched,defined = catalogs(package,manifest,current,base/"triggerlibs/gamelib.galaxy",reader)
    check(all(list(t)==sorted(t,key=lambda row:(row.tier,row.column)) for t in patched.values()),
          "Unexpected flat order")
    anub = base/"gamedata/heroes/anubarakdata/anubarakdata.xml"
    plan(historical,anub)
    with closing(MPQArchive(package)) as arc:
        names = read_member(arc,"(listfile)").decode("utf-8-sig").splitlines()
        xml = ((n,read_member(arc,n)) for n in names
               if n.lower().startswith("base.stormdata\\gamedata\\") and n.lower().endswith(".xml"))
        verify_swarm_catalogs(xml,ET.fromstring(pinned(anub,232462,ANUB)))
    return patched,defined


def historical_choices(source,historical):
    pinned(source,635140,SOURCE)
    p,raw,tracker,events = load_case(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    rows = list(p.decode_replay_game_events(raw))
    selection = {n:stripped(r) for n,r in enumerate(rows) if r["_eventid"]==110}
    masked = [{k:v for k,v in r.items() if k!="m_index"} if r["_eventid"]==110 else r for r in rows]
    rebuilt,path = restore_talent_indices(masked,events,json.loads(pinned(historical,417280,HISTORICAL)))
    check(encode_game_events(rebuilt,p)==raw and len(path)==len(selection)==70,"Source restoration")
    setup,heroes,levels = history(events)
    awards = named_awards(events)
    check(len(awards)==70,"Historical awards")
    identities = {entry["game_event_ordinal"]:entry["catalog_level"] for entry in path}
    decisions,expected = [],[]
    aliases = {**ALIAS,OLD:Q}
    for n,r in selection.items():
        user,tick = r["_userid"]["m_userId"],r["_gameloop"]
        player = setup[user][1]
        hero = heroes[player][1]
        title = awards[tick+1,player]
        expected.append(stat(tick+1,player,title))
        decisions.append((n,tick,user,hero,title,aliases.get(title,title),LEVELS.index(identities[n])+1))
    compare(expected,events,tracker,p)
    return events,decisions,selection


def reconstruct(events,decisions,trees,defined):
    """Predict candidate 98858 ordinals from 41810 awards, then check gate conditions."""
    setup,heroes,levels = history(events)
    wanted = named_awards(events)
    predicted = {}
    named = {}
    diagnostics = Counter()
    held = set()
    states = {}
    for ordinal,tick,user,hero,original,translated,source_tier in decisions:
        check(user in setup and heroes[setup[user][1]][1]==hero,"Different issuing hero")
        owner = setup[user][1]
        level = max((value for loop,value in levels[owner] if loop<=tick),default=0)
        check(wanted[tick+1,owner]==original,"Award changed")
        if owner in held:
            diagnostics["prior_gap"] += 1
            continue
        tree = trees[hero]
        state = states.setdefault(owner,(EMPTY,)*32)
        candidates = [i for i,c in enumerate(tree) if c.talent==translated]
        if len(candidates)!=1 or translated not in defined:
            held.add(owner)
            diagnostics["name_or_definition"] += 1
            continue
        index, = candidates
        item = tree[index]
        if item.tier!=source_tier:
            held.add(owner)
            diagnostics["different_tier"] += 1
            continue
        # At this boundary all seven conventional tiers are assumed enabled.
        opt = dict(level=level,enabled=0xfe,thresholds=tuple(enumerate(LEVELS,1)),exclusions=())
        update = purchase(tree,index,state,**opt)
        if update is None:
            held.add(owner)
            diagnostics["gate"] += 1
            continue
        check(update[item.tier]==index,"Different selected index")
        check(purchase(tree,index,update,**opt) is None,"Occupied tier can be overwritten")
        states[owner] = update
        predicted[ordinal] = index
        named[ordinal] = (owner,tick,item.tier,item.column,item.talent)
        diagnostics["stored"] += 1
    return predicted,named,diagnostics

def reproduce(rows,awards,expected):
    p = target_protocol()
    ordered = sorted(rows.items())
    ledger = [[i,r["_gameloop"],r["_eventid"]] for i,r in ordered]
    events = [r for i,r in ordered]
    wire = encode_game_events(events,p)
    frames = [native_row(r,events[i-1]["_gameloop"] if i else 0,p) for i,r in enumerate(events)]
    check(native_encode(frames)==wire and [frame.event for frame in iter_game_events(wire)]==frames
          and [stripped(r) for r in p.decode_replay_game_events(wire)]==events,"Different target frame")
    tracker = encode_tracker_events(awards,p)
    compare(awards,list(p.decode_replay_tracker_events(tracker)),tracker,p)
    regenerated = {"game-inputs.private.bin":wire,
                   "ordinals.private.json":json.dumps(ledger,separators=(",",":")).encode(),
                   "talent-awards.sparse.private.bin":tracker}
    for path,blob in regenerated.items():
        check(blob==(expected/path).read_bytes(),"Independent artifact differs in "+path)
    return {path:dict(bytes=len(blob),sha256=digest(blob)) for path,blob in regenerated.items()}


def prove(source,historical,package,manifest,selected,reader,prior,bridge,report):
    check(json.loads(reader.read_bytes())["resolved_tree_sha256"]==READER,"Unknown tree report")
    baseline = read_report(report,PROJECTION)
    trees,defined = trees_for(package,manifest,selected,reader,historical)
    events,decisions,selection = historical_choices(source,historical)
    predicted,named,stats = reconstruct(events,decisions,trees,defined)
    keep = {r["source_ordinal"] for r in baseline["purchases"] if r["result"]=="projected"}
    check(len(keep)==28 and keep<predicted.keys() and len(predicted)==41,"Different selection coverage")
    extras = predicted.keys()-keep
    direct = {n for n in extras if named[n][2:4]==(2,4)}
    check(direct=={14242,14854,14911} and all(predicted[i]==6 for i in direct),"Different fourth cell")
    linked = {named[i][0]:named[i][1] for i in direct}
    check(len(linked)==3 and all(linked[named[i][0]]<named[i][1] for i in extras-direct),
          "Unexpected downstream selection")
    output = {}
    for key,ids,reference in (("current",keep,prior),("extended",predicted.keys(),bridge)):
        rows,awards = {},[]
        for n in sorted(ids):
            owner,tick,tier,column,title = named[n]
            rows[n] = dict(selection[n],m_index=predicted[n])
            awards.append(stat(tick+1,owner,title))
        output[key] = reproduce(rows,awards,reference)
    return dict(build=98858,source=SOURCE,map=WELL,trees=READER,physical_source=70,
                admitted=len(predicted),baseline=len(keep),first_store_checks=stats,
                column_four=sorted(direct),dependent=sorted(extras-direct),reproduced=output,
                current_column_four_at_tier_two_observed=False,eligibility_conditional=True,
                current_instructions_verified=False,simulation_verified=False,playback_verified=False,
                added_to_checkpoint=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","historical","package","manifest","selected","reader","prior","bridge","report"):
        cli.add_argument(name,type=Path)
    print(json.dumps(prove(**vars(cli.parse_args())),sort_keys=True,indent=2))
