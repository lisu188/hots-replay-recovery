"""Build reversible unit-order hypotheses separately from the verified sparse inputs."""
from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from opening_birth_wire import target_protocol
from paired_checkpoint_98858 import BASE, NAMES, compact, encode
from paired_point_starts_98858 import MODERN, candidates, descriptor, history
from paired_unit_links_98858 import eligible, targets
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical
from unit_target_equality_98858 import same_tag

POINTS = (4407898, "ec22204720a0aa113fc5638789fea296e2f5a3e65787a53682eec207b654a69a")
TYPES = (23784, "bbe919e0cdb7750c432b63037de39ad91b49d91ddbfa42a74e1bdd81cac47710")
CONTROLS = (343722, "20110e47b87b5cf35762f80a60bc6d781ee6b657501d24e09e390a6cfa967926")
EQUALITY = "128323f94cbbc88dbd0a03883f10b72324e2636548f3f0015b2364fb2e1c7216"


def references(links, controls, equality):
    types = json.loads(pinned(links, *TYPES))
    evidence = json.loads(pinned(controls, *CONTROLS))
    check(digest(equality.read_bytes()) == EQUALITY, "Wrong static evidence")
    check(types["inventory"] == evidence["inventory"] and types["build"] == 98858, "Wrong control inventory")
    for group, n in (("development",44436), ("validation",8745)):
        check(evidence[group]["summary"]["2/1/Z"] == [n]+[0]*8, "Different masked close results")
    return {k:v["link"] for k,v in types["types"].items() if v["files"] >= 2}


def existing(points, p):
    with ZipFile(BytesIO(pinned(points, *POINTS))) as z:
        parent = z.read(NAMES[0])
        begins = {r[0] for r in json.loads(z.read(NAMES[1]))}
        occupied = {i for i,n in enumerate(json.loads(z.read("source-to-output.json"))) if n is not None}
    check((len(parent),digest(parent)) == BASE, "Different previous parent")
    with ZipFile(BytesIO(parent)) as z:
        fields = targets(z.read("game/unit-targets/fields.bin"),z.read("game/unit-targets/source-index.jsonl"))
        raw = z.read("game/sparse-game-inputs.bin")
        ledger = json.loads(z.read("game/source-ordinals.json"))
    parent = {i:strip(r) for (i,t,k),r in zip(ledger,p.decode_replay_game_events(raw),strict=True)
              if (t,k) == (r["_gameloop"],r["_eventid"])}
    check(len(parent) == 25038 and len(occupied) == 49272 and len(begins) == 8287, "Wrong point coverage")
    return parent, fields, begins, occupied


def translate(i, event, frames, fields, links):
    loc,snap = fields[i]
    check((loc["loop"],loc["user"],loc["source_frame_sha256"]) ==
          (event["_gameloop"], event["_userid"]["m_userId"], digest(frames[i][1])), "Wrong unit frame")
    old = event["m_target"]
    idx, generation = divmod(old["m_tag"], 1<<18)
    check(snap == dict(old, m_tag=(idx<<22)|generation, m_snapshotUnitLink=snap["m_snapshotUnitLink"]),
          "Unit field drift")
    if eligible(snap) and links.get(loc["unit"]) == snap["m_snapshotUnitLink"]:
        return snap
    return None


def invert(order, old, old_link, tick, keyed):
    snap = order["m_data"]["TargetUnit"]
    idx, generation = divmod(snap["m_tag"], 1<<22)
    check(generation < 1<<18 and eligible(snap) and descriptor(order) == MODERN and order["_eventid"] == 27,
          "Unexpected unit order")
    target = dict(snap,m_snapshotUnitLink=old_link,m_tag=(idx<<18)|generation)
    return dict(_event=old.game_event_types[105][1],_eventid=105,_userid=order["_userid"],
                _gameloop=tick,m_sequence=order["m_sequence"] if keyed else None,m_target=target)


def suffix(items, j, starts, point_starts):
    i,event = items[j]
    if event["_gameloop"] - items[j-1][1]["_gameloop"] < 2:
        return
    k = j+2
    while k < len(items):
        _,r = items[k]
        if r["_eventid"] != 105 or r["m_sequence"] is not None:
            break
        if r["m_target"] != event["m_target"]:
            return
        k += 1
    if k+1 >= len(items):
        return
    stop, close = items[k]
    other, after = items[k+1]
    if (close["_eventid"] != 103 or close["m_state"] != 0 or close["m_sequence"] is not None or
            after["_gameloop"] <= close["_gameloop"] or
            (after["_eventid"] != 27 and other not in starts and other not in point_starts) or
            after["m_sequence"] != event["m_sequence"]+1):
        return
    return items[j+2:k],stop,close,other


def generate(source, points, links, controls, equality, output):
    labels = references(links, controls, equality)
    p = target_protocol()
    parent, fields, point_starts, occupied = existing(points,p)
    old, raw = game(source,SOURCE,41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Wrong source")
    users, frames = history(old, raw)
    rows, records, rejected, counts = {}, {}, Counter(), Counter()
    recovered = set()

    def compare(i, back):
        delta, data = frames[i]
        check(i not in recovered and i not in occupied and encode_physical(old,back,delta) == data,
              "Overlap or different source bytes")
        recovered.add(i)

    for uid,items in users.items():
        for i,event,end,state,(idx,original) in candidates(items,parent,rejected,kind=105):
            if i not in fields:
                rejected["missing_field"] += 1
                continue
            snap = translate(i,event,frames,fields,labels)
            if snap is None:
                rejected["unsupported_shape_or_link"] += 1
                continue
            actor = parent[idx]
            check(descriptor(actor) == MODERN and actor["_userid"] == event["_userid"] == original["_userid"]
                  and actor["_gameloop"] == original["_gameloop"] and idx < i and
                  actor["m_sequence"] == original["m_sequence"], "Order provenance changed")
            key,tick = event["m_sequence"],event["_gameloop"]
            old_link = event["m_target"]["m_snapshotUnitLink"]
            row = dict(actor,m_data={"TargetUnit":snap},m_sequence=key,_gameloop=tick)
            compare(i,invert(row,old,old_link,tick,True))
            compare(end,dict(_event=old.game_event_types[103][1],_eventid=103,_userid=row["_userid"],
                             _gameloop=tick,m_state=2,m_sequence=key))
            rows[i] = row
            records[i] = [i,end,idx,key,uid,tick,old_link,[],None,None]
            counts[fields[i][0]["unit"]] += 1
    for items in users.values():
        for j,(i,event) in enumerate(items):
            if i not in records:
                continue
            run = suffix(items,j,records,point_starts)
            if run is None:
                continue
            repeats,stop,close,other = run
            row = rows[i]
            first = row["m_data"]["TargetUnit"]
            if any(n not in fields for n,r in repeats):
                continue
            for n,r in repeats:
                snap = translate(n,r,frames,fields,labels)
                check(snap == first and same_tag(snap,first) is True, "Changed unit snapshot")
                compare(n,invert(row,old,records[i][6],r["_gameloop"],False))
                records[i][7].append([n,r["_gameloop"]])
            rows[stop] = dict(close,m_sequence=row["m_sequence"])
            compare(stop,dict(rows[stop],m_sequence=None))
            records[i][8:] = [stop,other]
    pairs = [records[i] for i in sorted(records)]
    repeats = sum(len(r[7]) for r in pairs)
    closes = len(rows)-len(pairs)
    check(len(recovered) == 2*len(pairs)+repeats+closes, "Lost source records")
    data = encode([rows[i] for i in sorted(rows)],p)
    buf = compact(pairs)
    report = dict(source=SOURCE, build=98858, hypothesis="paired_unit_start_and_exact_repetitions",
                  pairs=len(pairs), repeats=repeats, closes=closes, excluded_pairs=rejected, units=counts,
                  source_frames_recovered=len(recovered), source_bytes_recovered=sum(len(frames[n][1]) for n in recovered),
                  wire_bytes=len(data),wire_sha256=digest(data), links_bytes=len(buf),links_sha256=digest(buf),
                  promoted_inputs=0,sync_added=0,playback_verified=False)
    output.mkdir()
    (output/"unit-links.private.json").write_bytes(buf)
    (output/"game-inputs.private.bin").write_bytes(data)
    (output/"ordinals.private.json").write_bytes(compact([[i,r["_gameloop"],r["_eventid"]] for i,r in sorted(rows.items())]))
    (output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","points","links","controls","equality","output"):
        cli.add_argument(name,type=Path)
    print(generate(**vars(cli.parse_args())))
