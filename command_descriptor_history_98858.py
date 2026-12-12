"""Audit possible old command-template reuse. No issue or target is synthesized."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members, references


def digest(b):
    return sha256(b).hexdigest()


def receipt(name, expected):
    raw = (Path(__file__).resolve().parent / "observations" / name).read_bytes()
    if digest(raw.replace(b"\r\n", b"\n")) != expected:
        raise ValueError(f"Unrecognized reference receipt: {name}")
    return json.loads(raw)


def descriptor(e):
    return (e["m_cmdFlags"], e["m_abil"], e["m_otherUnit"], e["m_unitGroup"], e.get("m_vector"))


def score(rows, bit, counts):
    issues = defaultdict(list)
    for i, e in enumerate(rows):
        if e["_eventid"] == 27:
            issues[e["m_sequence"]].append(i)
    prior = None
    by_key = {}
    for i, e in enumerate(rows):
        kind, seq = e["_eventid"], e["m_sequence"]
        if kind == 27:
            if prior is not None:
                counts["adjacent_orders"] += 1
                if prior["m_cmdFlags"] == e["m_cmdFlags"]:
                    counts["flags_equal"] += 1
                    if descriptor(prior) == descriptor(e):
                        counts["descriptor_equal"] += 1
                        if prior["m_sequence"] != seq:
                            counts["descriptor_equal_new_key"] += 1
            by_key[seq] = prior = e
            continue
        if kind == 105 and seq is not None and i >= 3:
            # The full intervening creator is hidden for prediction, then scored.
            a, close, hidden = rows[i-3:i]
            if (a["_eventid"] == 27 and a["m_sequence"] == seq - 1
                    and close.get("m_state") == 0 and hidden["_eventid"] == 27
                    and hidden["m_sequence"] == seq and len(issues[seq]) == 1
                    and a["m_data"].get("TargetUnit") == e["m_target"]):
                counts["masked_unit_repeat"] += 1
                if hidden["m_data"].get("TargetUnit", {}).get("m_tag") != e["m_target"]["m_tag"]:
                    counts["masked_unit_wrong_tag_or_kind"] += 1
        if kind != 103 or e["m_state"] not in (1, 2):
            continue
        state = e["m_state"]
        counts[f"state_{state}"] += 1
        if prior is None:
            counts["no_prior_order"] += 1
            continue
        flag = prior["m_cmdFlags"]
        counts[f"state_{state}_prior_{hex(flag)}"] += 1
        if state != 1 + ((flag >> bit) & 1):
            counts["wrong_state_from_physical_prior"] += 1
        if seq is None:
            counts["unkeyed"] += 1
            continue
        previous = next((by_key[k] for k in range(seq - 1, 0, -1) if k in by_key), None)
        if previous is None:
            counts["no_earlier_smaller_key"] += 1
        elif state != 1 + ((previous["m_cmdFlags"] >> bit) & 1):
            counts["wrong_state_from_earlier_smaller_key"] += 1
        if not issues[seq]:
            counts["key_never_issued"] += 1
            if prior["m_abil"] is not None:
                counts[f"state_{state}_prior_explicit_never_issued"] += 1
        elif len(issues[seq]) == 1 and issues[seq][0] > i:
            later = rows[issues[seq][0]]
            counts["unique_later_order"] += 1
            for field in ("m_cmdFlags", "m_abil", "m_otherUnit", "m_unitGroup", "m_vector", "m_data"):
                if prior.get(field) != later.get(field):
                    counts[f"later_different_{field}"] += 1
            if descriptor(prior) == descriptor(later):
                counts["later_equal_descriptor"] += 1
            if prior["m_abil"] is not None or later["m_abil"] is not None:
                counts["later_either_explicit"] += 1
        else:
            counts["other_key_history"] += 1


def analyze(case):
    path, group, b, replay, game, schema = case
    if schema is None:
        p, raw, _ = members(path, replay, b)
    else:
        if digest(path.read_bytes()) != replay:
            raise ValueError("Unexpected transition replay")
        p = load_protocol(b)
        if digest(Path(p.__file__).read_bytes().replace(b"\r\n", b"\n")) != schema:
            raise ValueError("Unexpected transition protocol")
        with closing(MPQArchive(path)) as arc:
            h = p.decode_replay_header(arc.header["user_data_header"]["content"])
            if (h["m_version"]["m_build"], h["m_version"]["m_baseBuild"], h["m_dataBuildNum"]) != (b, b, b):
                raise ValueError("Unexpected transition header")
            raw = arc.read_file("replay.game.events")
    if digest(raw) != game:
        raise ValueError("Unexpected game member")
    users, bits = defaultdict(list), 0
    for e in p.decode_replay_game_events(raw):
        bits += e["_bits"]
        if e["_eventid"] in (27, 103, 104, 105):
            users[e["_userid"]["m_userId"]].append(e)
    if bits != len(raw) * 8:
        raise ValueError("Partial decode")
    counts = Counter(recordings=1)
    for rows in users.values():
        score(rows, 20 if b in (41810, 42178) else 19, counts)
    return group, counts


def cases(ten, controls, public):
    old = receipt("symbolic-command-starts.json", "ab2b1a11c3cc1ec1860d8c32d74fc437a90bb07a4ca470950e339429a0536190")
    later = receipt("public-sequence-transition.json", "f1e5a15ab36c095a6ed4a3c3abf9fb6f8ebec702346a4680b61b828f99627795")
    games = {r["replay_sha256"]: r["game_sha256"] for r in old["controls"]}
    source = old["source"]
    result = [(ten, "TEN", 41810, source["replay_sha256"], source["game_sha256"], None)]
    for path, key, b in references(json.loads(controls.read_text(encoding="utf-8"))):
        if b in (41810, 42178):
            result.append((path, str(b), b, key, games[key], None))
    for r in later:
        b = r["physical_build"]
        path = public / (r["git_blob_sha1"] + ".private.StormReplay")
        result.append((path, str(b), b, r["replay_sha256"], r["game_member_sha256"], r["protocol_git_lf_sha256"]))
    if len(result) != 36 or len({r[4] for r in result}) != len(result):
        raise ValueError("Expected 36 independent game members")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ten", "controls", "public"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    totals = defaultdict(Counter)
    with ProcessPoolExecutor(args.workers) as pool:
        for group, counts in pool.map(analyze, cases(args.ten, args.controls, args.public)):
            totals[group].update(counts)
    print(json.dumps(totals, sort_keys=True, indent=2))
