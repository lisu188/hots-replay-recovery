"""Recheck previously selected close predictors on physical matches outside their calibration sets."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS, FAMILY, proposed
from closed_point_runs_98858 import ADDITIONAL, PARENT, INDEX
from command_chain_controls_98858 import candidates
from direct_manager_closes_98858 import OLD_FLAG, NEW_FLAG
from first_point_commands import COMMANDS, first_issue
from implicit_point_issues import eligible
from literal_inputs_98785 import SOURCE, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames, encode_physical


def recorded(rows, old, patterns):
    seen = Counter(r["m_sequence"] for _,r,_,_ in rows if r["_eventid"] == 27)
    for i,issuer,anchors,seq,name in candidates(rows,old):
        for group in patterns.get(name, ()):
            yield i, seq, group, name, [issuer,*anchors]
    for i, row, _, _, issuer, seq, labels in proposed(rows,old):
        if "0x80108/following_issue/final_close" in labels:
            yield i,seq,"pending_point","following_issue/final_close",[issuer]
    for (j,a,_,_),(i,b,_,_) in zip(rows, rows[1:]):
        if eligible(a) and a["m_cmdFlags"] == (OLD_FLAG if old else NEW_FLAG) and seen[a["m_sequence"]] == 1:
            if b["_eventid"] == 103 and b["m_state"] == 0 and a["_gameloop"] == b["_gameloop"]:
                yield i,a["m_sequence"],"direct_manager_closes","same_loop",[j]
    seq = 0
    opened = None
    for i,e,_,_ in rows:
        k = e["_eventid"]
        if e["_gameloop"] >= 4000 or k in (101,102):
            break
        if k not in COMMANDS:
            continue
        if opened is None and first_issue(e,41810 if old else 98348) and e["m_sequence"] == seq+1:
            opened,seq = i,seq+1
        elif opened is not None and (k == 104 or k == 103 and e["m_state"] == 0):
            if k == 103:
                yield i,seq,"point","opening",[opened]
                opened = None
        else:
            break


def examine(job):
    key, path, patterns, parent = job
    old = key == SOURCE
    check(digest(path.read_bytes()) == key, "Different physical replay")
    p = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check(v["m_build"] == v["m_baseBuild"] == head["m_dataBuildNum"] == (41810 if old else 98858)
              and (old or head["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Header differs")
        raw = read_member(arc,"replay.game.events")
    by_user = defaultdict(list)
    cancel_orders = 0
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in FAMILY|BREAKS:
            by_user[r["_userid"]["m_userId"]].append((i,r,prev,frame))
        if r["_eventid"] == 27 and (r.get("m_abil") or {}).get("m_abilLink") == (165 if old else 188):
            cancel_orders += 1
    counts = defaultdict(Counter)
    samples = {}
    tested = {}
    physical = bytearray()
    native = []
    baseline = {}
    if parent:
        original = read_parent(parent, PARENT, INDEX, target_protocol())
        baseline = {i:r["m_sequence"] for i,r in original.items() if r["_eventid"] == 103}
    for rows in by_user.values():
        lookup = {i:(r,prev,frame) for i,r,prev,frame in rows}
        checked = set()
        for i,seq,group,name,anchors in recorded(rows,old,patterns):
            label = group+"/"+name
            row,previous,frame = lookup[i]
            check(row["_eventid"] == 103 and row["m_state"] == 0 and max(anchors) < i, "Bad closure")
            if old and i not in baseline:
                continue
            for j in [i,*anchors]:
                if j in checked:
                    continue
                e, prior, data = lookup[j]
                check(encode_physical(p,e,prior) == data, "Enclosing frame differs")
                if not old:
                    native.append(native_row(e,prior,p))
                    physical.extend(data)
                    if len(native) >= 500:
                        check(native_encode(native) == physical, "Native batch differs")
                        native.clear()
                        physical.clear()
                checked.add(j)
            match = baseline[i] == seq if old else row["m_sequence"] == seq
            counts[label]["hits" if match else "misses"] += 1
            if not match:
                samples.setdefault(label, [i,row["_gameloop"],seq,baseline[i] if old else row["m_sequence"],digest(frame)])
            tested.setdefault(i,set()).add(seq)
    if native:
        check(native_encode(native) == physical, "Native tail differs")
    check(all(len(s)==1 for s in tested.values()),"Conflicting close predictions")
    return key, dict(scores=counts,examples=samples,distinct=len(tested),cancel_link_issues=cancel_orders,
                     uncovered_in_parent=len(set(baseline)-tested.keys()))


def measure(paths, source, parent, workers, final_six=None):
    obs = Path(__file__).parent/"observations"
    if not obs.is_dir():
        import command_chain_controls_98858
        obs = Path(command_chain_controls_98858.__file__).parent/"observations"
    patterns = defaultdict(list)
    for title, group, prefix in (("anchored-closes","anchored_closes","one/"),("command-chain","manager_closes","")):
        prior = json.loads((obs/(title+"-98858.json")).read_bytes())
        for test, rule in prior["rules"].items():
            if rule["accepted"]:
                patterns[prefix+test].append(group)
    pinned = (obs/"closed-point-additional-98858.json").read_bytes()
    check(digest(pinned) == ADDITIONAL, "Additional controls changed")
    files = json.loads(paths.read_bytes())
    if final_six is None:
        check(files.keys() == json.loads(pinned)["controls"].keys(), "Different physical cohort")
    else:
        control = final_six.read_bytes()
        check(digest(control) == "c1da2e577e8dfbc60e9fce5fc760c8fb720915bf8397ac766fef03f4b3b9b2fe",
              "Different additional recordings")
        files = {k:files[k] for k in json.loads(control)}
    jobs = [(k, Path(v),patterns,None) for k,v in sorted(files.items())] + [(SOURCE,source,patterns,parent)]
    with ProcessPoolExecutor(workers) as pool:
        cases = dict(pool.map(examine,jobs))
    summary = defaultdict(Counter)
    for k,data in cases.items():
        if k != SOURCE:
            for name, scores in data["scores"].items():
                summary[name].update(scores)
    return dict(control_scores=summary, source=cases.pop(SOURCE), controls=cases)


if __name__ == "__main__":
    cli=ArgumentParser()
    for arg in ("paths","source","parent","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    cli.add_argument("--final-six",type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    result=measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["source"]["distinct"],result["source"]["uncovered_in_parent"],result["source"]["examples"])
    print("New", sum(e["distinct"] for e in result["controls"].values()),
          "Cancel",sum(e["cancel_link_issues"] for e in result["controls"].values()))
    print("Mismatches",{k:dict(v) for k,v in result["control_scores"].items() if v["misses"]})
