"""Read back the decoy inputs without asking the order translator to recreate them."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from audit_recorder_form_98858 import audit as check_recorder
from audit_sparse_extension_98858 import read_checked
from audit_ten_bomb_map_98858 import walk
from fire_records_98858 import commands
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from nova_decoy_inputs_98858 import BASE, BRANCH, MEASURED
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from recorder_form_98858 import PROJECTIONS, RULES, STATUS, STREAM, TRACE
from sparse_extension_98858 import baseline
from ten_bomb_cost_98858 import projected

BOMB = (1409, "ac5c873ddbf86d8ab9f02f7e64752390d50a180623d8ae4f6a38fd9c18407a12")
FLAGS = {1048840: 524552, 2097408: 1048832}
SKILLS = {None: None, 261: 261, 572: 387}


def translate_operand(operand, t, expected):
    tag = divmod(operand["m_tag"], 262144)
    check(tag in expected and expected[tag][0] < t < expected[tag][1] and
          (operand["m_snapshotUnitLink"], operand["m_timer"], operand["m_targetUnitFlags"],
           operand["m_snapshotControlPlayerId"], operand["m_snapshotUpkeepPlayerId"]) == (207, 0, 111, 5, 5),
          "No live historical decoy")
    return dict(operand, m_snapshotUnitLink=743, m_tag=tag[0]*4194304 + tag[1])


def generations(events, tracker, mapping, rows):
    """Match forward from the two recorded casts. Refuse another generation at the same time and point."""
    result = {}
    for i, t in ((80250, 14566), (86786, 16234)):
        cast = events[i]
        check(cast["_userid"]["m_userId"] == 4 and cast["_gameloop"] == t and
              cast["m_abil"] == dict(m_abilLink=244, m_abilCmdIndex=0, m_abilCmdData=None) and
              mapping[i] is not None and
              rows[mapping[i]] == dict(cast, m_abil=dict(cast["m_abil"], m_abilLink=521), m_vector=None),
              "Decoy creator changed")
        point = cast["m_data"]["TargetPoint"]
        born, = [e for e in tracker if e["_eventid"] == 1 and e["_gameloop"] == t and
                 e["m_unitTypeName"].startswith(b"NovaHoloClone") and e["m_controlPlayerId"] == 5 and
                 (e["m_x"], e["m_y"]) == (point["x"]//4096, point["y"]//4096)]
        tag = born["m_unitTagIndex"], born["m_unitTagRecycle"]
        changes = [(e["_eventid"], e["_gameloop"]) for e in tracker if
                   (e.get("m_unitTagIndex"), e.get("m_unitTagRecycle")) == tag]
        check(changes == [(1, t), (2, t+81)] and born["m_unitTypeName"] == b"NovaHoloCloneCloaked"
              and tag not in result, "Different decoy lifetime")
        result[tag] = t, t+81
    return result


def compare(events, groups, life, delta):
    """Create the expected 45 rows directly from the 41810 grammar and compare every field."""
    expected, pairs, touched, skills, actors = {}, [], set(), Counter(), Counter()
    for c in groups:
        j = c.issue if c.target is None else c.target
        q = events[j]
        operand = q["m_data"].get("TargetUnit") if q["_eventid"] == 27 else q.get("m_target")
        if not isinstance(operand, dict) or operand.get("m_snapshotUnitLink") != 207:
            continue
        issue, base = events[c.issue], events[c.template]
        check(c.key is not None and base["_userid"] == issue["_userid"] == q["_userid"] and
              issue["_gameloop"] == q["_gameloop"] and issue["m_sequence"] == q["m_sequence"] == c.key,
              "Mixed command")
        if c.target is not None:
            check(j+1 == c.issue and issue["_eventid"] == 103 and q["_eventid"] == 105 and
                  issue["m_state"] == 1 + c.hold, "Not a compressed pair")
            pairs.append([c.issue, j])
        else:
            check(c.issue == c.template and issue["_eventid"] == 27, "Unexpected command source")
        before = base["m_abil"]
        skill = SKILLS[before["m_abilLink"] if before else None]
        skills[str(skill)] += 1
        actors[str(c.user+1)] += 1
        current = translate_operand(operand, q["_gameloop"], life)
        expected[j] = dict(base, m_cmdFlags=FLAGS[base["m_cmdFlags"]], m_sequence=c.key, m_vector=None,
                           _gameloop=q["_gameloop"], m_data=dict(TargetUnit=current),
                           m_abil=dict(before, m_abilLink=skill) if before else None)
        touched.update((j, c.issue))
        for index in c.followers:
            row = events[index]
            check(row["m_sequence"] is None and row["_userid"] == q["_userid"] and
                  row["_eventid"] in (103, 104, 105), "Unrelated follower")
            expected[index] = dict(row, m_sequence=c.key)
            if row["_eventid"] == 105:
                expected[index]["m_target"] = translate_operand(row["m_target"], row["_gameloop"], life)
            touched.add(index)
    check(delta["extra"] == expected and delta["pairs"] == pairs and
          [i for i, _, _ in delta["changes"]] == sorted(touched), "Incomplete or excessive extension")
    check((len(touched), len(expected), len(pairs)) == (56, 45, 11) and
          skills == {"None": 12, "261": 2, "387": 2} and actors == {"7": 2, "10": 14}, "Order totals")
    return touched, dict(new_rows=len(expected), changed_inputs=len(touched), compressed_pairs=len(pairs),
                         orders_by_actor=actors, orders_by_skill=skills)

def spells(events, groups, tracker, mapping, rows, evidence):
    """Check all 897 recorded attempts and the two trait orders by both command walks."""
    raw = evidence.read_bytes().replace(b"\r\n", b"\n")
    check((len(raw), digest(raw)) == BOMB, "Other spell baseline")
    expected = {q["player"]: q for q in json.loads(raw)["spells"]}
    expected[7]["represented_bombs"] += expected[7]["omitted_targets"].pop("NovaHoloCloneCloaked")
    actors = {e["m_playerId"]: e["m_userId"] for e in tracker if e["_eventid"] == 9}
    selected, absent = {}, 0
    for c in groups:
        if c.user not in (actors[4], actors[7]):
            continue
        if (events[c.template]["m_abil"] or {}).get("m_abilLink") not in (572, 577):
            continue
        tag = projected(c, c.user, events, mapping, rows)
        if tag is not None:
            absent += 1
        else:
            idx = mapping[c.issue]
            check(idx not in selected, "Overlapping explicit orders")
            selected[idx] = rows[idx]
    check(set(selected) == {j for j, r in enumerate(rows)
          if (r.get("m_abil") or {}).get("m_abilLink") in (387, 393)} and
          (len(selected), absent) == (889, 10), "Unexpected omissions")
    return walk(events, tracker, mapping, selected, expected)


def audit(source, prior, projection, recorder, observations):
    pinned(source, 635140, SOURCE)
    old = baseline(source, prior, BASE)
    blob = pinned(projection, *PROJECTIONS[101922])
    delta = read_checked(blob, old, BRANCH)
    check(delta["report"]["evidence"]["controls"] == MEASURED[1], "Different control evidence")
    with closing(MPQArchive(source)) as arc:
        tracker = list(load_protocol(41810).decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
    events = old["source"]
    groups = commands(events)
    life = generations(events, tracker, delta["mapping"], delta["rows"])
    touched, summary = compare(events, groups, life, delta)
    checks = check_recorder(source, projection, recorder, observations/RULES)
    with ZipFile(BytesIO(recorder.read_bytes())) as z:
        rows = list(target_protocol().decode_replay_game_events(z.read(STREAM)))
        mapping, fates = json.loads(z.read(TRACE)), json.loads(z.read(STATUS))
    retained = Counter(fates["names"][fates["rows"][i]] for i in touched)
    check(set(retained) <= {"order", "merged", "follower", "parent", "unchanged_target"},
          "Newly unresolved input")
    count = sum(1 for i in touched if mapping[i] is not None)
    check(count+retained["unchanged_target"] == 56, "Unexplained decoy fate")
    results = spells(events, groups, tracker, mapping, rows, observations/"ten-bomb-cost-98858.json")
    return dict(translated=summary, patch_fates=retained, archive=record(blob), controls=MEASURED[1],
                physical_records_checked=delta["native_frames"], restored_prior_bytes=delta["restored_bytes"],
                recorder=checks, bomb_checks=results, retained_original_sync=308, target_sync_values=0,
                allocation_verified=False, cloak_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "prior", "projection", "recorder", "observations"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
