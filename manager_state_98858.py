"""Compare the recorded manager transitions and adjacent target updates in TEN and six 98858 controls."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from mod_word_98858 import NEW, ROOTS, require
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from verify_command_manager import verify as verify_98348


LEDGER = "67a9874dfbe6a410020f7ee74b8e22a8175450a43c95c24dc84b823672bfe8ab"
KINDS = {25, 27, 103, 104, 105}


def audit(case):
    build, path, digest, kept = case
    expected_size = 635140 if build == 41810 else NEW[digest]
    require(path.stat().st_size == expected_size and sha256(path.read_bytes()).hexdigest() == digest,
            "Recording identity differs")
    p = load_protocol(41810) if build == 41810 else target_protocol()
    manager_fields = {n:p.typeinfos[t] for n,t,_ in p.typeinfos[p.game_event_types[103][0]][1][0]}
    require(manager_fields["m_state"] == ("_int",[(0,2)]) and manager_fields["m_sequence"][0] == "_optional",
            "Manager state or sequence declaration changed")
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = head["m_version"]
        require((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"]) == (build,)*3, "Wrong build")
        if build == 98858:
            require(head["m_ngdpRootKey"]["m_data"].hex() == ROOTS[build], "Wrong root")
        raw = read_member(arc,"replay.game.events")
    counts = Counter()
    recorded = Counter()
    missing = Counter()
    missing_rows = []
    by_state_and_sequence = Counter()
    pairs = Counter()
    examples = {}
    prior = {}
    issued = {}
    offset = previous_loop = 0
    for i, e in enumerate(p.decode_replay_game_events(raw)):
        size, remainder = divmod(e["_bits"],8)
        require(size > 0 and not remainder, "Bad frame boundary")
        at, tick, kind = offset, e["_gameloop"], e["_eventid"]
        delta = tick - previous_loop
        previous_loop = tick
        offset += size
        if kind not in KINDS:
            continue
        uid = e["_userid"]["m_userId"]
        seq = e.get("m_sequence")
        key = (uid,seq)
        if kind == 27 and seq is not None:
            issued[key] = i
        if kind == 103:
            state = e["m_state"]
            recorded[state] += 1
            if kept is not None and i not in kept:
                missing[state] += 1
                missing_rows.append([i,tick,state])
            by_state_and_sequence[f"state_{state}_" + ("absent" if seq is None else "explicit")] += 1
            if seq is None:
                counts["absent_manager_sequence"] += 1
            elif key in issued:
                counts["manager_has_earlier_same_user_issue"] += 1
            else:
                counts["explicit_manager_without_earlier_same_user_issue"] += 1
            parent = prior.get(uid)
            if parent and parent["kind"] in (104,105) and parent["tick"] == tick:
                same = parent["seq"] == seq
                pairs[f"{parent['kind']}_to_103_state_{state}_" + ("equal" if same else "different")] += 1
                label = ("different_issued_keys" if not same and parent["earlier_issue"] is not None and
                         key in issued else "historical_active_pair" if same and state in (1,2) and
                         seq is not None and key not in issued else None)
                if label and label not in examples:
                    old_event = parent["event"]
                    update_frame = encode_game_events([dict(old_event,_gameloop=parent["delta"])],p)
                    manager_frame = encode_game_events([dict(e,_gameloop=delta)],p)
                    require(update_frame == raw[parent["at"]:parent["at"]+parent["size"]] and
                            manager_frame == raw[at:offset],"Counterexample wire differs")
                    examples[label] = dict(tick=tick, user=uid, update_kind=parent["kind"],
                                           update_ordinal=parent["ordinal"], update_key=parent["seq"],
                                           update_prior_issue=parent["earlier_issue"], manager_ordinal=i,
                                           manager_state=state, manager_key=seq, manager_prior_issue=issued.get(key))
        prior[uid] = dict(kind=kind, tick=tick, seq=seq, ordinal=i, earlier_issue=issued.get(key),
                          event=e, at=at, size=size, delta=delta)
    require(offset == len(raw), "Incomplete game input stream")
    return dict(build=build,replay_sha256=digest,game_sha256=sha256(raw).hexdigest(),
                state=dict(recorded), missing=dict(missing), adjacent=dict(pairs),references=dict(counts),
                state_and_key=dict(by_state_and_sequence),examples=examples), missing_rows


def compare(prior_pe, prior_text, source, ledger, controls, private_missing=None):
    verify_98348(prior_pe,prior_text)
    data = ledger.read_bytes()
    require(sha256(data).hexdigest() == LEDGER, "Wrong partial target ledger")
    ordinals = {i for i,_,k in json.loads(data) if k == 103}
    require(len(ordinals) == 9, "Unexpected partial manager coverage")
    found = {sha256(path.read_bytes()).hexdigest():path for path in controls}
    require(found.keys() == NEW.keys(), "Incorrect contemporary cohort")
    cases = [(41810,source,SOURCE,ordinals)] + [(98858,found[h],h,None) for h in sorted(found)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        first,*following = pool.map(audit,cases)
    original,missing_rows = first
    current = [r for r,_ in following]
    packed = (json.dumps(missing_rows,separators=(",",":"))+"\n").encode()
    original["missing_ordinal_loop_state_sha256"] = sha256(packed).hexdigest()
    def totals(field):
        return dict(sum((Counter(row[field]) for row in current),Counter()))
    require(sum(original["state"].values()) - sum(original["missing"].values()) == 9,
            "Ledger indices conflict with actual source")
    if private_missing is not None:
        with private_missing.open("xb") as target:
            target.write(packed)
    return dict(original=original, ledger_sha256=LEDGER, current=current, current_states=totals("state"),
                current_references=totals("references"), current_adjacent=totals("adjacent"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("prior_pe","prior_text","source","ledger"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",nargs=6,type=Path)
    cli.add_argument("--private-missing",type=Path,help="New private JSON file of source ordinal, loop and state")
    print(json.dumps(compare(**vars(cli.parse_args())),indent=2))
