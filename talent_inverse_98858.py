"""Recover physical talent selectors from tracker awards and pinned stock trees."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from initial_talent_tracker import compare, history, stat
from literal_inputs_98785 import check, digest, native_row, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from talent_path_98785 import LEVELS, roster_trees, selections

SHEETS = {
    "6e13b310a3d27631aab4f677366b011783f07eaf2b43f4e8f89a0a1f6690f904": (1122751,27894),
    "67a12e7e26423edd29f5f1281ea678a40cf3e1f43c4ce373d622cf3adc743bb3": (968691,27859),
    "a0c68b9f6131c64d11c129d587693829f8f29a6bca23bb19bd8db2774148ef28": (993835,27843),
}
PINS = {
    "single-prefix-controls-98858.json": "2d918c95f8eb788a605adfac2cb395064d88a3cc2906d32d5190cf756ed7ad5b",
    "december-unit-controls-98858.json": "9d19582ffe3743b5a3a18c41a4192ab08cd4c32ccee1d516aeebb002a34a4c23",
    "talent-evidence-29-98858.json": "4ca7c229fc269a2caa4fbf9fd34a363a88ec5580aaa008a4344c4df6df97588d",
}
PROJECTION = "5c0ecc44c0559fc2a695a628a2899b25b8570a590a81ad241e0bb3ccf7ba1d0a"


def read_report(path,expected):
    raw = path.read_bytes().replace(b"\r\n",b"\n")
    check(digest(raw)==expected,"Different evidence " + path.name)
    return json.loads(raw)


def inputs(observations):
    cohort,dec,earlier = (read_report(observations/file,h) for file,h in PINS.items())
    items = {k:(None,v["game"],None) for k,v in cohort["controls"].items()
             if v["group"] not in ("41810","98785")}
    check(len(items)==57 and len(earlier["captures"])==29 and earlier["captures"].keys()<=items.keys(),
          "Prior sample mismatch")
    for k,item in dec["controls"].items():
        check(k not in items,"Repeated December recording")
        items[k] = (item["bytes"],item["game"],item["sheet"])
    for k,(size,n) in SHEETS.items():
        check(k not in items,"Repeated new recording")
        items[k] = (size,None,n)
    check(len(items)==72,"Different recording count")
    return items,earlier


def flat(tree, tier, name, prior):
    positions = [i for i,row in enumerate(tree) if row.tier==tier and row.talent==name]
    check(len(positions)==1,"Absent or ambiguous tier award")
    i = positions[0]
    choice = tree[i]
    check(len(prior)+1==tier and set(choice.requires)<=set(prior),"Earlier path mismatch")
    return i,choice.column

def installed(folder):
    """Include explicit hero-specific tier overrides, using the stock level table as a base."""
    from xml.etree import ElementTree as ET
    from talent_path_98785 import checked_tree, tree
    from verify_fourth_column_98785 import read_path

    trees = roster_trees([folder],98858)
    levels = {}
    for entry in json.loads((folder/"members.json").read_bytes())["members"]:
        raw = read_path(folder/"members.private"/entry["casc_path"])
        check(digest(raw)==entry["sha256"],"Catalog bytes changed")
        for h in ET.fromstring(raw).findall("CHero"):
            if not h.findall("TalentTreeArray") or not h.findall("TalentTierArray"):
                continue
            unit = h.find("Unit")
            name = unit.get("value") if unit is not None else "Hero"+h.get("id")
            check(name not in trees,"Duplicate hero")
            trees[name] = checked_tree(tree(h))
            schedule = list(LEVELS)
            seen = set()
            for item in h.findall("TalentTierArray"):
                index = int(item.get("index"))
                check(index not in seen and index+1==int(item.get("Tier")),"Ambiguous tier override")
                seen.add(index)
                schedule[index] = int(item.get("Level"))
            levels[name] = tuple(schedule)
    check(levels=={"HeroChromie":(1,2,5,8,11,14,18),"HeroVarian":LEVELS},"Changed hero schedules")
    return trees,levels


def named_awards(events):
    result = {}
    for e in events:
        if e.get("m_eventName")!=b"TalentChosen":
            continue
        owner, = [v["m_value"] for v in e["m_intData"] if v["m_key"]==b"PlayerID"]
        name, = [v["m_value"].decode("ascii") for v in e["m_stringData"] if v["m_key"]==b"PurchaseName"]
        key = (e["_gameloop"],owner)
        check(key not in result,"Duplicate award")
        result[key] = name
    return result


def predict(masked,trees,events,schedules=None):
    setup,heroes,levels = history(events)
    winners = named_awards(events)
    prior = defaultdict(list)
    for ordinal,tick,u in masked:
        if u not in setup:
            continue
        who = setup[u][1]
        if who not in heroes or heroes[who][1] not in trees:
            continue
        actor = heroes[who][1]
        name = winners.get((tick+1,who))
        check(name is not None,"Award missing at next loop")
        previous = prior[who]
        tier = len(previous)+1
        schedule = (schedules or {}).get(actor,LEVELS)
        check(max((level for t,level in levels[who] if t<=tick),default=0)>=schedule[tier-1],
              "Level unavailable at selection")
        i,col = flat(trees[actor],tier,name,previous)
        previous.append(name)
        yield ordinal,who,(actor,i,tier,col,name)


def scan(job):
    key,path,size,game,sheet,trees,schedules = job
    size = path.stat().st_size if size is None else size
    p = target_protocol()
    raw,_,_,_ = read_case(path,key,size,98858,p)
    check(game is None or digest(raw)==game,"Game member changed")
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Content root differs")
        tracker = read_member(arc,"replay.tracker.events")
    events = list(p.decode_replay_tracker_events(tracker))
    physical = {n:(r,prev,frame) for n,r,prev,frame in selections(p,raw)}
    masked = [(n,r["_gameloop"],r["_userid"]["m_userId"]) for n,(r,_,_) in physical.items()]
    predicted = list(predict(masked,trees,events,schedules))
    expected,picks = [],[]
    for n,who,item in predicted:
        original,prev,wire = physical[n]
        r = dict(original,m_index=item[1])
        check(r==original and native_encode([native_row(r,prev,p)])==wire,"Selector prediction differs")
        expected.append(stat(r["_gameloop"]+1,who,item[4]))
        picks.append(item)
    compare(expected,events,tracker,p)
    return key,dict(bytes=size,game=digest(raw),sheet=sheet,physical_pairs=len(picks),
                    override_pairs=Counter(v[0] for v in picks if v[0] in schedules),
                    excluded=len(physical)-len(picks)),picks


def combine(rows,observations,earlier,projection):
    tallies = Counter()
    witnesses = defaultdict(Counter)
    cells = Counter()
    strict = Counter()
    games = set()
    for key,proof,picks in rows:
        check(key in observations and key not in strict and proof["game"] not in games,"Duplicate control")
        games.add(proof["game"])
        check(proof["excluded"]==0 and proof["physical_pairs"]==len(picks)>0,"Empty or partial recording")
        if key in earlier["captures"]:
            expected = earlier["captures"][key]
            check(proof["bytes"]==expected["bytes"] and proof["physical_pairs"]-sum(proof["override_pairs"].values())
                  ==expected["physical_pairs"],"Previous result differs")
        strict[key] = proof["physical_pairs"]
        for item in picks:
            hero,i,t,c,name = item
            tallies[item] += 1
            witnesses[item][key] += 1
            cells[f"{t}/{c}/{i}"] += 1
    check(strict.keys()==observations.keys(),"Missing reference")
    exact = {}
    open_cases = []
    for row in projection["purchases"]:
        ordinal = row["source_ordinal"]
        if row["result"]=="no_physical_tier_column_reference":
            open_cases.append(ordinal)
        if row["result"]!="projected":
            continue
        combo = tuple(row[k] for k in ("hero","target_index","target_tier","target_column","target_talent"))
        if witnesses.get(combo):
            exact[ordinal] = dict(purchase=combo,witnesses=witnesses[combo])
    check(open_cases==[14242,14854,14911],"Different frontier")
    for item in earlier["exact_matches"]:
        check(all(exact[item["source_ordinal"]]["witnesses"][k]==n for k,n in item["witnesses"].items()),
              "Missing old witness")
    return dict(pairs=tallies.total(),distinct_choices=len(tallies),coordinates=cells,exact=exact,
                hero_count=len({k[0] for k in tallies}),recordings=len(strict),open_source_ordinals=open_cases,
                fourth_column=sum(n for (_,_,_,c,_),n in tallies.items() if c==4),
                tier_two=sum(n for (_,_,t,_,_),n in tallies.items() if t==2),
                tier_two_fourth=sum(n for (_,_,t,c,_),n in tallies.items() if (t,c)==(2,4)),
                tier_two_six=sum(n for (_,i,t,_,_),n in tallies.items() if (t,i)==(2,6)))


def analyze(roster,observations,projection,refs,workers):
    ten = read_report(projection,PROJECTION)
    items,earlier = inputs(observations)
    trees,schedules = installed(roster)
    paths = {digest(f.read_bytes()):f for f in refs}
    check(len(paths)==len(refs) and paths.keys()==items.keys(),"Missing, repeated or unknown reference")
    jobs = [(k,paths[k],*items[k],trees,schedules) for k in sorted(items)]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(scan,jobs))
    summary = combine(results,items,earlier,ten)
    return dict(build=98858,root=ROOT,projection=PROJECTION,inventory=PINS,summary=summary,
                captures={k:o for k,o,_ in results},added_inputs=0,synchronization_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster","observations","projection"):
        cli.add_argument(name,type=Path)
    cli.add_argument("refs",nargs="+",type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    cli.add_argument("--output",type=Path,required=True)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = analyze(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in result["summary"].items() if k not in ("coordinates","exact")}))
