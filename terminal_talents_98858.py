"""Rebuild terminal Dragon Shire talent digests from hero lifetimes and qualified purchases."""
import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from clocked_objective_stats import item, stat, teams
from encoders import encode_tracker_events
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_end_score_98858 import TALENTS, DEAD
from match_objectives_98858 import HELD_OUT, inspect_recording, number, scripts
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from verify_signed_tracker import frames
from well_resources_98785 import WELLS


TALENT_REPORT="2059692d00e7530eb76f9f452186c25fc13709e0f57666af159134654358a0ec"
DISPATCH_REPORT="071506664509ed4907b682964fd3aecdbecb3d00dbce7805046001bf42afc719"
EXTENDED_REPORT="e24152e26d889c2a8b320ada4397c86dd41bfb588a293882d046767f9be27dc7"


def json_bytes(value):
    return (json.dumps(value,indent=2,sort_keys=True)+"\n").encode()


def map_name(package):
    pinned(package,2240899,WELLS)
    with closing(MPQArchive(package)) as archive:
        script=read_member(archive,"MapScript.galaxy").decode("utf-8-sig")
    assignments=[line.strip() for line in script.splitlines() if "libCore_gv_mAPMapStringID =" in line]
    check(assignments==['libCore_gv_mAPMapStringID = "DragonShire";'],"Different map identifier")
    return b"DragonShire"


def check_producer(library):
    support=scripts(library)["supportlib.galaxy"]
    body=support.split('StatEventCreate("EndOfGameTalentChoices");',1)[1].split('StatEventSend(StatEventLastCreated());',1)[0]
    expressions=['"PlayerID", lv_player','"Hero", (UnitGetType(libGame_gv_players[lv_player].lv_heroUnit))',
                 '"Level", libGame_gv_teams[libGame_gf_TeamNumberOfPlayer(lv_player)].lv_teamLevel',
                 'libGame_gf_TeamNumberOfPlayer(lv_player) == lp_team','"Win/Loss", "Win"','"Win/Loss", "Loss"',
                 '"Map", libCore_gv_mAPMapStringID','lv_itTalentTier = 1;',
                 '.lv_selection].lv_talentCatalogLink != null','("Tier " + IntToString(lv_itTalentTier) + " Choice")','break;']
    offsets=[body.index(value) for value in expressions]
    check(offsets==sorted(offsets),"Different terminal talent producer")


def match_context(path, protocol, records, tick):
    at_or_before=[r for r in records if r["_gameloop"]<=tick]
    _,heroes,levels=history(at_or_before)
    roster=teams(path,protocol,at_or_before)
    states=timeline(at_or_before)
    units={}
    for player,(born,name) in heroes.items():
        matches=[seq for seq in states.values() if seq[0][:3]==(born,name,player)]
        check(len(matches)==1,"Ambiguous primary hero at the physical spawn")
        state=at(matches[0],tick)
        check(state[2]==player,"Primary hero ownership changed")
        units[player]=state[1]
    core_deaths=[(t,owner) for seq in states.values() for t,name,owner,alive in seq
                 if name=="KingsCore" and not alive]
    check(len(core_deaths)==1 and core_deaths[0][0]+113==tick and core_deaths[0][1] in (11,12),
          "Unexpected core death or terminal digest clock")
    loser=core_deaths[0][1]-10
    check(set(units)==set(roster) and len(units)==10,"Missing player identities")
    team_levels={}
    for team in set(roster.values()):
        values={levels[n][-1][1] for n in roster if roster[n]==team}
        check(len(values)==1,"Ambiguous terminal team level")
        team_levels[team]=values.pop()
    return {n:(units[n],team_levels[roster[n]],"Loss" if roster[n]==loser else "Win") for n in sorted(units)}


def terminal_frame(player,context,map_id,choices,tick):
    hero,level,outcome=context[player]
    strings=[item(b"Hero",hero.encode()),item(b"Win/Loss",outcome.encode()),item(b"Map",map_id)]
    strings.extend(item(f"Tier {i} Choice".encode(),name.encode()) for i,name in enumerate(choices,1))
    return stat(tick,TALENTS,[item(b"PlayerID",player),item(b"Level",level)],None,strings)


def physical_case(path,key,map_id):
    protocol,_,raw=inspect_recording(path,98858,key)
    physical=frames(raw,protocol)
    records=[r for r,*_ in physical]
    anchor={r["_gameloop"] for r in records if r.get("m_eventName")==DEAD}
    check(len(anchor)==1,"Missing terminal batch")
    tick=anchor.pop()
    context=match_context(path,protocol,records,tick)
    choices=defaultdict(list)
    for r in records:
        if r["_gameloop"]<=tick and r.get("m_eventName")==b"TalentChosen":
            player=number(r,"m_intData",b"PlayerID")
            purchase,=[v["m_value"] for v in r["m_stringData"] if v["m_key"]==b"PurchaseName"]
            choices[player].append(purchase.decode())
    expected=[terminal_frame(n,context,map_id,choices[n],tick) for n in context]
    observed=[row for row in physical if row[0].get("m_eventName")==TALENTS]
    for predicted,(actual,prev,start,length) in zip(expected,observed,strict=True):
        check(actual==predicted,"Native end digest differs from its purchase history or hero identity")
        encoded=encode_tracker_events([{**predicted,"_gameloop":tick-prev}],protocol)
        check(encoded==raw[start:start+length],"Different physical digest bytes")
    return dict(replay=key,digests=len(observed),talent_fields=sum(map(len,choices.values())),
                wire_bytes=sum(row[3] for row in observed))


def qualified_awards(report,directory):
    raw=report.read_bytes()
    from talent_inverse_98858 import PROJECTION
    fingerprint=digest(raw.replace(b"\r\n",b"\n"))
    check(digest(raw)==TALENT_REPORT or fingerprint in (PROJECTION,EXTENDED_REPORT),
          "Different projected talent report")
    data=json.loads(raw)
    check(data["target_build"]==98858 and data["map_sha256"]==WELLS,"Different talent scenario")
    award="talent-awards.sparse.private.bin"
    pin=data["files"][award]
    encoded=pinned(directory/award,pin["bytes"],pin["sha256"])
    projected=[r for r in data["purchases"] if r["result"]=="projected"]
    choices=defaultdict(list)
    for detail,row in zip(projected,target_protocol().decode_replay_tracker_events(encoded),strict=True):
        n=number(row,"m_intData",b"PlayerID")
        value,=[v["m_value"].decode() for v in row["m_stringData"] if v["m_key"]==b"PurchaseName"]
        check(row["m_eventName"]==b"TalentChosen" and len(choices[n])+1==detail["target_tier"]
              and detail["target_talent"]==value,"Discontinuous or mismatched target awards")
        choices[n].append(value)
    check(sum(map(len,choices.values()))==(41 if fingerprint==EXTENDED_REPORT else 28),
          "Incomplete terminal talent set")
    return choices


def generate(original,package,library,talents,awards,dispatch,output,controls):
    check(not output.exists(),"Choose a fresh output directory")
    map_id=map_name(package)
    check_producer(library)
    check(digest(dispatch.read_bytes())==DISPATCH_REPORT,"Different dispatch evidence")
    tick=json.loads(dispatch.read_bytes())["conditional_terminal_dispatch_loop"]
    known=qualified_awards(talents,awards)
    paths={digest(path.read_bytes()):path for path in controls}
    check(len(paths)==len(controls) and paths.keys()==EXPECTED.keys()|HELD_OUT,"Different native cohort")
    observed=[physical_case(path,key,map_id) for key,path in sorted(paths.items())]
    p,_,raw=inspect_recording(original,41810,SOURCE)
    original_rows=[r for r,*_ in frames(raw,p)]
    check(not any(r.get("m_eventName")==TALENTS for r in original_rows),"Source already has terminal talent digests")
    context=match_context(original,p,original_rows,tick)
    partial=[]
    complete=[]
    for n,(hero,level,outcome) in context.items():
        choices=known[n]
        check(level>=20 and 0<=len(choices)<=7,"Not a full seven-tier opportunity")
        if len(choices)==7:
            complete.append(terminal_frame(n,context,map_id,choices,tick))
        else:
            partial.append(dict(player=n,hero=hero,team_level=level,outcome=outcome,map=map_id.decode(),
                                assigned_tiers=choices,unresolved_tiers=list(range(len(choices)+1,8))))
    wire=encode_tracker_events(complete,target_protocol())
    decoded=[{k:v for k,v in r.items() if k!="_bits"} for r in target_protocol().decode_replay_tracker_events(wire)]
    check(decoded==complete,"Terminal talent wire readback differs")
    withheld=json_bytes(partial)
    info=dict(build=98858,root=ROOT,original=SOURCE,map=WELLS,conditional_loop=tick,
              complete_players=[number(r,"m_intData",b"PlayerID") for r in complete],partial_players=len(partial),
              qualified_tier_fields=sum(map(len,known.values())),unresolved_tier_fields=sum(len(r["unresolved_tiers"]) for r in partial),
              controls=observed,wire_bytes=len(wire),wire_sha256=digest(wire),partial_sha256=digest(withheld),
              target_timeline_verified=False,additional_verified_syncs=0)
    if sum(map(len,known.values()))==41:
        info["extended_purchases"]=EXTENDED_REPORT
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"talents"
        stage.mkdir()
        (stage/"terminal-talents.private.bin").write_bytes(wire)
        (stage/"partial.private.json").write_bytes(withheld)
        (stage/"receipt.json").write_bytes(json_bytes(info))
        stage.rename(output)
    return info


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","package","library","talents","awards","dispatch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),sort_keys=True))
