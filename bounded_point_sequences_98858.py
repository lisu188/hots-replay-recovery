"""Reconstruct TEN command references from uninterrupted per-user point gestures."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_game_events
from implicit_point_issues import LEGACY_FLAGS, eligible
from literal_inputs_98785 import ROOT_KEY, SOURCE, check, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames

EXTRA = {"efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892",
         "d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c"}
# A selection, group update, reset, departure or join ends an epoch of command observations.
BREAKS = {25, 28, 29, 101, 102}
FAMILY = {27, 103, 104, 105}
BASE_GAME = (178501, "addaeac409843e0ade3a2fb30a1b579ef3da8190d20ff5eef55b34b92feafec9")
BASE_LEDGER = "9502352a3c6fda64899c75cbb121773c2cc00f08c5c4cee21d65cac7429b47ba"


def delta_rows(rows, target):
    previous = 0
    result = []
    for row in rows:
        result.append(native_row(row, previous, target))
        previous = row["_gameloop"]
    return result


def proposed(commands, old):
    starts = [i for i, (_,r,_,_) in enumerate(commands) if r["_eventid"] == 27 or r["_eventid"] in BREAKS]
    tick_counts = Counter(r["_gameloop"] for _,r,_,_ in commands)
    for j,(left,right) in enumerate(zip(starts, starts[1:])):
        issuer, issue, _, _ = commands[left]
        after = commands[right][1]
        if (not eligible(issue) or after["_eventid"] != 27 or issue["m_sequence"] is None or
                not left+1 < right):
            continue
        flag = LEGACY_FLAGS.get(issue["m_cmdFlags"]) if old else issue["m_cmdFlags"]
        if flag not in LEGACY_FLAGS.values():
            continue
        seq, tick = issue["m_sequence"], issue["_gameloop"]
        first = commands[left+1][1]
        if (first["_eventid"] != 104 or first["_gameloop"] != tick or tick_counts[tick] != 2 or
                first["m_target"] == issue["m_data"]["TargetPoint"]):
            continue
        next_consecutive = after["m_sequence"] == seq+1
        previous_closed = False
        if j:
            previous = commands[starts[j-1]][1]
            prior_rows = commands[starts[j-1]+1:left]
            previous_closed = (eligible(previous) and previous["m_sequence"] == seq-1 and bool(prior_rows) and
                               prior_rows[-1][1]["_eventid"] == 103 and prior_rows[-1][1]["m_state"] == 0 and
                               all(r["_eventid"] == 104 for _,r,_,_ in prior_rows[:-1]) and
                               prior_rows[-1][1]["_gameloop"] < tick)
        anchors = []
        if next_consecutive:
            anchors.append("following_issue")
        if previous_closed:
            anchors.append("closed_previous_issue")
        if previous_closed and next_consecutive:
            anchors.append("both")
        if not anchors:
            continue
        for index in range(left+1, right):
            i, row, prev, frame = commands[index]
            kind, now = row["_eventid"], row["_gameloop"]
            if index == left+1:
                position = "first"
            elif kind == 104 and tick_counts[now] == 1:
                position = "continuation"
            elif kind == 103 and row["m_state"] == 0 and index == right-1 and tick_counts[now] == 1:
                position = "final_close"
            else:
                break
            labels = [f"{flag:#x}/{a}/{position}" for a in anchors]
            yield i, row, prev, frame, issuer, seq, labels


def scan(case, predictor=proposed):
    path, key, build = case
    check(sha256(path.read_bytes()).hexdigest() == key, "Replay fingerprint differs")
    old = build == 41810
    codec = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header = codec.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (build,)*3,
              "Build fields disagree")
        if not old:
            check(header["m_ngdpRootKey"]["m_data"].hex() == {98785:ROOT_KEY,98858:ROOT}[build],
                  "Content root differs")
        data = read_member(arc, "replay.game.events")
    commands = defaultdict(list)
    for i, (row, prev, frame) in enumerate(iter_frames(codec, data)):
        if row["_eventid"] in FAMILY | BREAKS:
            commands[row["_userid"]["m_userId"]].append((i,row,prev,frame))
    scores = defaultdict(Counter)
    combinations = defaultdict(Counter)
    originals = {}
    for items in commands.values():
        for i,row,prev,wire,issuer,seq,labels in predictor(items,old):
            truth = row["m_sequence"]
            outcome = "absent" if truth is None else "match" if seq == truth else "different"
            check(encode_game_events([{**row, "_gameloop":row["_gameloop"]-prev}], codec) == wire,
                  "Original physical input differs")
            if not old:
                check(native_encode([native_row(row,prev,codec)]) == wire, "Modern physical input differs")
            for label in labels:
                scores[label][outcome] += 1
            combinations[tuple(sorted(labels))][outcome] += 1
            if old:
                check(i not in originals, "Duplicate source update")
                originals[i] = (issuer, seq, labels, row)
    counts = [dict(labels=labels, counts=values) for labels,values in sorted(combinations.items())]
    return dict(build=build, sha256=key, scores=dict(scores), combinations=counts), originals


def summarize(refs, key):
    counts = Counter()
    witnesses = 0
    for r in refs:
        subset = r["scores"].get(key, {})
        counts.update(subset)
        witnesses += subset.get("match",0) > 0
    return dict(matches=counts["match"], differences=counts["different"], absent=counts["absent"],
                witnesses=witnesses)


def policy(original, refs):
    result = {}
    for key in sorted(original["scores"]):
        source = original["scores"][key]
        groups = [summarize(group,key) for group in refs]
        accepted = (not source.get("different") and
                    all(s["witnesses"]>=required and not s["differences"] and not s["absent"]
                        for s,required in zip(groups,(2,2,1),strict=True)))
        result[key] = dict(source=source, previous=groups[0], current_dragon=groups[1],
                           current_heldout=groups[2], accepted=accepted)
    return result


def generate(source, baseline, previous_receipt, paths, output, jobs):
    check(not output.exists(), "Use a fresh destination")
    old_text = previous_receipt.read_text(encoding="utf-8-sig")
    check(sha256(old_text.encode()).hexdigest()=="79b5cfa3d77b9069a5c8d2a111b04275855e8b7f06eb364f92417379cb63d478",
          "Prior control receipt differs")
    old_measure = json.loads(old_text)
    old_keys = {h for g in old_measure["groups"] for h in g["replay_sha256"]}
    check(old_measure["target_build"]==98785 and len(old_keys)==14, "Wrong prior cohort")
    cases = []
    for path in paths:
        key = sha256(path.read_bytes()).hexdigest()
        build = 98785 if key in old_keys else 98858
        cases.append((path,key,build))
    expected = old_keys | set(EXPECTED) | EXTRA
    check(len(cases)==len(expected) and {c[1] for c in cases}==expected, "Control cohort differs")
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        refs = sorted((r for r,_ in pool.map(scan,cases)),key=lambda r:r["sha256"])
    origin, originals = scan((source,SOURCE,41810))
    controls = [[r for r in refs if r["sha256"] in keys] for keys in (old_keys,EXPECTED,EXTRA)]
    rules = policy(origin,controls)
    admitted = {key for key, result in rules.items() if result["accepted"]}
    independent_counts = []
    for group in controls:
        counts = Counter()
        for ref in group:
            for record in ref["combinations"]:
                if admitted.intersection(record["labels"]):
                    counts.update(record["counts"])
        independent_counts.append(dict(recordings=len(group), counts=dict(counts)))
    target = target_protocol()
    prior = pinned(baseline/"game-inputs.private.bin", *BASE_GAME)
    index = (baseline/"ordinals.private.json").read_bytes()
    check(sha256(index).hexdigest()==BASE_LEDGER,"Different baseline ordinals")
    parents = {i:r for (i,t,k),r in zip(json.loads(index),target.decode_replay_game_events(prior),strict=True)
               if t==r["_gameloop"] and k==r["_eventid"]}
    check(len(parents)==20545,"Bad parent row or ordinal")
    additions, overlap, withheld = {}, 0, Counter()
    for i,(issuer,seq,labels,row) in sorted(originals.items()):
        labels = [k for k in labels if rules[k]["accepted"]]
        if not labels or row["m_sequence"] not in (None,seq):
            withheld["unsupported_pattern"] += 1
            continue
        if issuer not in parents:
            withheld["issuer_outside_parent"] += 1
            continue
        command = parents[issuer]
        check(command["_eventid"]==27 and command["m_sequence"]==seq and command["_userid"]==row["_userid"]
              and eligible(command), "Wrong projected issuer")
        projected = {k:v for k,v in row.items() if k != "_bits"}
        projected["m_sequence"] = seq
        if i in parents:
            check(projected=={k:v for k,v in parents[i].items() if k!="_bits"}, "Existing projection disagrees")
            overlap += 1
        else:
            additions[i] = (projected,issuer,labels)
    rows = [r for r,_,_ in additions.values()]
    wire = encode_game_events(rows,target)
    native = delta_rows(rows,target)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [{k:v for k,v in r.items() if k!="_bits"} for r in target.decode_replay_game_events(wire)]==rows,
          "Generated update frames differ")
    ledger = json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,(r,_,_) in additions.items()],
                        separators=(",",":")).encode()
    receipts = [[i,j,labels] for i,(_,j,labels) in additions.items()]
    result = dict(build=98858, root=ROOT, source=SOURCE, original_candidates=len(originals),
                  overlap=overlap, withheld=dict(withheld), new=len(rows),
                  new_by_kind=dict(Counter(r["_eventid"] for r in rows)), rules=rules,
                  refs=refs, unique_control_rows=independent_counts, wire_bytes=len(wire), wire_sha256=sha256(wire).hexdigest(),
                  ledger_bytes=len(ledger), ledger_sha256=sha256(ledger).hexdigest(),
                  target_sync_records_verified=0)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issuer-links.private.json").write_text(json.dumps(receipts,separators=(",",":")),encoding="utf-8")
        (stage/"receipt.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
        stage.rename(output)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("source","baseline","previous_receipt","output"):
        cli.add_argument(field,type=Path)
    cli.add_argument("paths",type=Path,nargs="+")
    cli.add_argument("--jobs",type=int,choices=(1,2,3,4),default=3)
    report=generate(**vars(cli.parse_args()))
    print(json.dumps({k:report[k] for k in ("new","new_by_kind","overlap","withheld","wire_sha256","ledger_sha256")}))
