"""Cross-check masked close predictions on later public recordings outside the calibration set."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from literal_inputs_98785 import check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import MODERN, TRACKED
from point_sessions_98785 import strip
from single_prefix_98858 import REPORT


def predict(rows):
    """Walk backwards. Input omits every update payload and every non-issue key."""
    high,maximum,uses = [],0,Counter()
    for _,kind,q,_,_ in rows:
        high.append(maximum)
        if kind==27:
            uses[q] += 1
            maximum = max(maximum,q or 0)
    for end,(tick,k,q,role,_) in enumerate(rows):
        if k!=27 or not role or not q or uses[q]!=1 or end<4:
            continue
        close = end-1
        if rows[close][1]!=103 or rows[close][4]!=0 or rows[close][0]>=tick:
            continue
        start = close-1
        while start>0 and rows[start][1]==105:
            start -= 1
        t,kind,key,target,_ = rows[start]
        if (start==close-1 or not start or kind!=27 or target!="TargetUnit" or key!=q-1
                or uses[key]!=1 or key<=high[start]):
            continue
        yield start,close,end,key,t-rows[start-1][0]


def score(full):
    masked = []
    for _,_,r in full:
        k,t = r["_eventid"],r["_gameloop"]
        role = None
        if k==27 and descriptor(r)==MODERN and set(r["m_data"]) in ({"TargetPoint"},{"TargetUnit"}):
            role = next(iter(r["m_data"]))
        masked.append((t,k,r["m_sequence"] if k==27 else None,role,r.get("m_state")))
    counts = Counter()
    spans = []
    for start,close,end,key,gap in predict(masked):
        spans.extend(range(start,end+1))
        issue = full[start][2]["m_data"]["TargetUnit"]
        updates = [r for _,_,r in full[start+1:close]]
        for prefix in (("all","spaced") if gap>=3 else ("all",)):
            counts[prefix+"_runs"] += 1
            if full[close][2]["m_sequence"]!=key:
                counts[prefix+"_wrong_close"] += 1
            previous = issue
            for r in updates:
                counts[prefix+"_unit"] += 1
                if r["m_sequence"]!=key:
                    counts[prefix+"_wrong_update"] += 1
                unit = r["m_target"]
                if 0<unit["m_tag"]<0xffffffff:
                    if issue["m_tag"]==unit["m_tag"]:
                        counts[prefix+"_same_valid_tag_as_order"] += 1
                    if previous["m_tag"]==unit["m_tag"]:
                        counts[prefix+"_consecutive_valid_tag"] += 1
                previous = unit
    return counts,set(spans)


def examine(job):
    key,root,expected = job
    path = root/(key+".private.StormReplay")
    blob = path.read_bytes()
    check(len(blob)==expected["bytes"] and digest(blob)==key,"Wrong public replay")
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check(v["m_build"]==v["m_baseBuild"]==head["m_dataBuildNum"]==98858
              and head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong build or content")
        raw = read_member(arc,"replay.game.events")
    histories = defaultdict(list)
    offset = prior = 0
    for event in p.decode_replay_game_events(raw):
        n,residue = divmod(event["_bits"],8)
        check(not residue and n>0,"Invalid physical alignment")
        if event["_eventid"] in TRACKED:
            histories[event["_userid"]["m_userId"]].append((prior,raw[offset:offset+n],strip(event)))
        offset += n
        prior = event["_gameloop"]
    check(offset==len(raw),"Incomplete decode")
    counts = Counter()
    for rows in histories.values():
        part,spans = score(rows)
        counts.update(part)
        for i in spans:
            tick,frame,r = rows[i]
            check(encode_game_events([dict(r,_gameloop=r["_gameloop"]-tick)],p)==frame,
                  "Changed 98858 physical frame")
    return key,dict(expected,game=digest(raw),counts=counts)


def measure(directory,manifest,inventory,workers):
    proof = inventory.read_bytes()
    check(digest(proof)==REPORT,"Different calibration receipt")
    before = json.loads(proof)["controls"]
    previous = {o["game"] for o in before.values()}
    data = json.loads(manifest.read_bytes())
    controls = data.get("controls",data)
    check(controls and not controls.keys()&before.keys(),"Recording overlap")
    items = [(k,directory,dict(sheet=o["sheet"],bytes=o["bytes"])) for k,o in sorted(controls.items())]
    with ProcessPoolExecutor(workers) as pool:
        results = dict(pool.map(examine,items))
    games = {r["game"] for r in results.values()}
    check(not previous&games and len(games)==len(results),"Repeated game member")
    totals = Counter()
    for k,item in results.items():
        check(all(item[field]==v for field,v in controls[k].items()),"Control row changed")
        totals.update(item["counts"])
    return dict(build=98858,recordings=len(games),series=len({r["sheet"] for r in results.values()}),
                calibration_sha256=REPORT,counts=totals,controls=results)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("directory","manifest","inventory"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    print(json.dumps(measure(**vars(cli.parse_args())),indent=2,sort_keys=True))
