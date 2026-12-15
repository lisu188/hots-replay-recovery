"""Build a removable, conditional activation projection for TEN from the 27,034-input base."""
from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from activation_boundaries_98858 import intervals
from activation_bound_inputs_98858 import evidence, MORE
from command_descriptor_history_98858 import descriptor
from first_sync_game import game
from historical_point_delta_98858 import RADIUS, distance2
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from opening_birth_wire import target_protocol
from paired_checkpoint_98858 import compact, encode
from paired_followers_98858 import rule, validate
from paired_point_starts_98858 import MODERN, candidates, history, reconstruct
from paired_unit_starts_98858 import references, translate
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from talent_inverse_98858 import read_report
from unit_target_fields_98858 import TargetField

BASE = (4014754,"7b3b96d0a36dd2d439ac7cbba4d2354bfb3238c543b2ab8555de500a2bf24002")
PARENT = "4dcb42e582a0e92e75afbb92acbcfa71eb55b9178624ec5aba17556365093406"
TURN = "6b70f6d3c2e4bae5636e56d72ff8b1d04337a5b50fffaa7d171b4377a48ca415"


def controls(folder):
    more = folder/"december-interval-check-98858.json"
    evidence(folder/"activation-boundaries-98858.json",folder/"ordinary-interval-controls-98858.json",more)
    validate(folder/"repeated-order-development-98858.json",folder/"repeated-order-validation-98858.json")
    labels = references(folder/"paired-unit-links-98858.json",folder/"repeated-unit-controls-98858-tags.json",
                        folder/"unit-target-equality-98858.json")
    extra = read_report(more,MORE)
    check(all(not any(v[2:]) for key,v in extra["points"].items() if not key.startswith("1/"))
          and extra["units"]["2/1/Z"]==[9641]+[0]*8,"New reference mismatch")
    old = json.loads((folder/"paired-unit-links-98858.json").read_bytes())["controls"]
    check(len({c["game"] for c in [*old.values(),*extra["controls"].values()]})==69,"Repeated control")
    for hero,link in (("HeroFaerieDragon",470),("HeroBarbarian",542)):
        counts = [v["links"].get(str(link),0) for v in extra["controls"].values()]
        check(sum(v>0 for v in counts)>=2 and extra["links"][str(link)]["orders"]==sum(counts),
              "Missing current order shape")
        labels[hero] = link
    return labels


def read_base(baseline,source,p):
    from heroprotocol.decoders import BitPackedDecoder
    with ZipFile(BytesIO(baseline)) as z:
        check(z.read("original/41810.StormReplay")==source.read_bytes(),"Source archive mismatch")
        index = json.loads(z.read("game/source-ordinals.json"))
        raw = z.read("game/sparse-game-inputs.bin")
        payload = z.read("game/unit-targets/fields.bin")
        locs = z.read("game/unit-targets/source-index.jsonl").splitlines()
    parent = {i:strip(r) for (i,t,k),r in zip(index,p.decode_replay_game_events(raw),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(parent)==27034 and digest(raw)==PARENT,"Different base stream")
    field = TargetField()
    fields = {}
    off = 0
    for line in locs:
        loc = json.loads(line)
        check(loc["offset"]==off and loc["ordinal"] not in fields,"Field index differs")
        size = (loc["bits"]+7)//8
        data = payload[off:off+size]
        unit = BitPackedDecoder(data,field.p.typeinfos).instance(field.target)
        check(field.encode(unit)[:2]==(data,loc["bits"]),"Different unit field")
        fields[loc["ordinal"]] = loc,unit
        off += size
    check(off==len(payload) and len(fields)==4786,"Incomplete units")
    return parent,fields


def starts(histories,parent,frames,fields,labels):
    converted,links,rejections = {},{},Counter()
    for uid,items in histories.items():
        for kind in (104,105):
            for i,event,end,state,(prev,old) in candidates(items,parent,rejections,kind):
                current = parent[prev]
                check(descriptor(current)==MODERN and old["_userid"]==current["_userid"]==event["_userid"]
                      and old["_gameloop"]==current["_gameloop"] and old["m_sequence"]==current["m_sequence"]
                      and prev<i and end==i+1,"Changed physical issuer")
                original_link = None
                if kind==104:
                    row = reconstruct(current,event,state)
                else:
                    if i not in fields:
                        rejections["unit_without_field"] += 1
                        continue
                    target = translate(i,event,frames,fields,labels)
                    if target is None:
                        rejections["unit_without_reference"] += 1
                        continue
                    original_link = event["m_target"]["m_snapshotUnitLink"]
                    row = dict(current,_gameloop=event["_gameloop"],m_sequence=event["m_sequence"],
                               m_data={"TargetUnit":target})
                check(i not in converted and i not in parent and end not in parent,"Duplicate input")
                converted[i] = row
                links[i] = [i,prev,original_link]
    return converted,links,rejections

def continuations(items,orders):
    """Keep unit observations unresolved even when every field matches the previous target."""
    rows = [dict(r,i=i) for i,r in items]
    edges = {}
    for x,i,y,j,left,right,relation in intervals(rows,41810):
        sid = rows[x]["i"]
        if left=="issue" or sid not in orders:
            continue
        pending = rows[i+1:y]
        check(pending and pending[-1].get("m_state")==0 and all(
            e["_eventid"] in (104,105) and e["m_sequence"] is None for e in pending[:-1]),
            "Unexpected historical interval")
        if pending[-1]["_gameloop"]>=rows[y]["_gameloop"]:
            continue
        edges[sid] = (y-1,j,relation)
    for pos,(i,r) in enumerate(items):
        if i not in orders:
            continue
        end = pos+2
        while end<len(rows) and rows[end]["_eventid"] in (104,105) and rows[end]["m_sequence"] is None:
            end += 1
        if end+1>=len(rows) or rows[end].get("m_state")!=0 or rows[end]["m_sequence"] is not None:
            continue
        nxt = rows[end+1]
        if nxt["_gameloop"]<=rows[end]["_gameloop"]:
            continue
        only_points = all(e["_eventid"]==104 for e in rows[pos+2:end])
        q = r["m_sequence"]
        gap = r["_gameloop"]-rows[pos-1]["_gameloop"]
        supports = rule(gap,end-pos-2)
        if (r["_eventid"]==104 and only_points and supports and nxt.get("m_sequence")==q+1
                and (nxt["_eventid"]==27 or nxt["i"] in orders)):
            method,boundary,add = "point_"+supports,nxt["i"],True
        elif i in edges:
            z,j,method = edges[i]
            check(z==end,"Different close")
            boundary,add = rows[j]["i"],only_points and method=="jump"
        else:
            continue
        if add:
            previous = orders[i]["m_data"].get("TargetPoint")
            for n,event in items[pos+2:end]:
                if previous is not None:
                    check(distance2(previous,event["m_target"])>RADIUS**2,"Short movement")
                previous = event["m_target"]
        followers = items[pos+2:end+1] if add else items[end:end+1]
        yield i,followers,boundary,method


def apply_children(histories,orders,links):
    children = {}
    counts = Counter()
    for items in histories.values():
        for i,run,boundary,method in continuations(items,orders):
            row = orders[i]
            children_for_order = []
            for n,event in run:
                check(event["m_sequence"] is None and event["_userid"]==row["_userid"]
                      and n not in children and n not in orders,"Child collision")
                check(event["_eventid"]==104 or event.get("m_state")==0,"Invalid child event")
                children[n] = dict(event,m_sequence=row["m_sequence"])
                children_for_order.append(n)
            links[i].extend((method,boundary,children_for_order))
            counts[method] += 1
    return children,counts


def build(source,base,gate,wells,observations):
    verify_map(gate,wells)
    labels = controls(observations)
    p = target_protocol()
    baseline = pinned(base,*BASE)
    parent,fields = read_base(baseline,source,p)
    old,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source")
    users,frames = history(old,raw)
    orders,links,excluded = starts(users,parent,frames,fields,labels)
    children,methods = apply_children(users,orders,links)
    check(digest(encode([orders[17512],children[17530],children[17531]],p))==TURN,
          "Movement case did not reproduce")
    aliases = {i+1:i for i in orders}
    merged = {**parent,**orders,**children}
    check(len(merged)==len(parent)+len(orders)+len(children) and
          merged.keys().isdisjoint(aliases),"Duplicate destinations")
    ids = sorted(merged)
    where = {n:k for k,n in enumerate(ids)}
    where.update({n:where[a] for n,a in aliases.items()})
    mapping = [where.get(i) for i in range(104257)]
    wire = encode([merged[i] for i in ids],p)
    with ZipFile(BytesIO(baseline)) as z:
        check(encode([merged[i] for i in sorted(parent)],p)==z.read("game/sparse-game-inputs.bin"),
              "Parent restoration failed")
    files = {"baseline-27034.zip":baseline,"links.json":compact([links[i] for i in sorted(links)]),
             "source-to-output.json":compact(mapping),"conditional-game-inputs.bin":wire}
    report = dict(status="conditional",source=SOURCE,build=98858,source_rows=len(mapping),
                  original_parent_rows=len(parent),target_input_rows=len(ids),
                  alternative_source_rows=len(where),missing=mapping.count(None),
                  point_pairs=sum("TargetPoint" in r["m_data"] for r in orders.values()),
                  unit_pairs=sum("TargetUnit" in r["m_data"] for r in orders.values()),
                  closes=sum(r["_eventid"]==103 for r in children.values()),
                  point_updates=sum(r["_eventid"]==104 for r in children.values()),
                  repeated_unit_aliases=0,methods=methods,start_exclusions=excluded,
                  original_sync_preserved=308,verified_target_sync=0,promoted_inputs=0,
                  creation_verified=False,dispatch_verified=False,playback_verified=False,
                  files={k:dict(bytes=len(v),sha256=digest(v)) for k,v in files.items()})
    files["conditional.json"] = compact(report)
    return files,report


def archive(files):
    stream = BytesIO()
    with ZipFile(stream,"w") as z:
        for name,value in files.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o600<<16
            z.writestr(info,value,compress_type=ZIP_STORED if name.endswith(".zip") else ZIP_DEFLATED)
    return stream.getvalue()


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","base","gate","wells","observations"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--private-output",type=Path)
    args = vars(cli.parse_args())
    out = args.pop("private_output")
    parts,summary = build(**args)
    if out:
        with out.open("xb") as file:
            file.write(archive(parts))
    print(json.dumps(summary,indent=2,sort_keys=True))
