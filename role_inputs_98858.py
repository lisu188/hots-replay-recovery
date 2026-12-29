"""Translate recorded Dragon Knight and Abathur interactions under the explicit historical tag assumption."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import audit_fire_records_98858 as prior
import fire_records_98858 as fire
import role_controls_98858 as roles
from audit_offline_checkpoint_98858 import PIN as BASE
from encoders import encode_game_events
from fire_provenance_98858 import provenance
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at
from native_controls_98858 import ROOT
from offline_checkpoint_98858 import Archive, GAME, INPUT, LEDGER, encoded, record
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from role_controls_98858 import ALTERAC, LINKS, DRAGON, LOCUST, NEST, SYM
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, blend, grid, vertices

EVIDENCE = (17479, "bc2a58b339b64840b087ed7466da8d377d39466350954b3ad50e6b4d198fb880")
PARENT = "baseline-90851-offline.zip"
REPORT = "role-inputs.json"
PROOF = "role-bindings.private.json"
UNIT = "game-inputs.bin"
TRACE = "source-to-output.json"
STATUS = "source-fate.json"


def widen(word):
    slot, generation = divmod(word, 1 << 18)
    check(slot < 1024 and word >= 0 and generation > 0, "Ineligible slot or generation")
    return slot << 22 | generation


def translate_pick(row):
    result = deepcopy(row)
    data = result["m_delta"]
    data["m_addUnitTags"] = [widen(word) for word in data["m_addUnitTags"]]
    for g in data["m_addSubgroups"]:
        check(g["m_unitLink"] in (67, 302), "Mixed or unsupported selection")
        g["m_unitLink"] = 29 if g["m_unitLink"] == 67 else 438
    return result


def same_operand(codec):
    def field(event, name):
        kind = codec.game_event_types[event][0]
        return next(v for k, v, _ in codec.typeinfos[kind][1][0] if k == name)
    branch = codec.typeinfos[field(27, "m_data")][1][1]
    check(branch[2] == ("TargetUnit", field(105, "m_target")), "Target operand differs by use")
    return branch[2][1]


def snapshot(row, name, pair, side):
    old = roles.unit(row)
    check(old["m_snapshotUnitLink"] == LINKS[name][0] and old["m_targetUnitFlags"] == 111 and
          old["m_timer"] == 0 and (old["m_snapshotControlPlayerId"], old["m_snapshotUpkeepPlayerId"]) == pair
          and pair[0] == pair[1], "Different old target")
    change = name == DRAGON and pair[0] in range(1, 11)
    check((side in (11, 12)) if change else side is None, "Missing or unexpected team field")
    return dict(old, m_tag=widen(old["m_tag"]), m_snapshotUnitLink=LINKS[name][1],
                m_snapshotUpkeepPlayerId=side if change else pair[1])


def plane_ok(plane, target):
    x, y, z = [target["m_snapshotPoint"][axis] for axis in "xyz"]
    corners = vertices(plane, x, y)
    return bool(corners and blend(corners, x, y, 31744) == z)


def picks(view, parent, receipt):
    pilots, extras = roles.pilot_selections(view)
    current, actual = receipt["cases"][ALTERAC], receipt["cases"][SOURCE]
    check(not extras and len(pilots) == 4 and actual == roles.observations(SOURCE, view), "Source witnesses")
    wanted = {}
    for idx, delay in pilots.values():
        check(receipt["pilot_selection_delays"].get(str(delay), 0) > 0, "Missing pilot delay")
        wanted[idx] = DRAGON
    pairs = roles.symbiote_pairs(view)
    for begin, end, lag, mask, delay, status in pairs:
        check(status == "current" and current["symbiote_add_delays"].get(str(lag), 0) > 0 and
              current["symbiote_removals"].get(f"{mask}/{delay}/{status}", 0) > 0, "Unobserved return")
        wanted[begin] = wanted[end] = SYM
    changes = {}
    for idx, row, _, _ in view["selections"]:
        if idx in wanted:
            new = translate_pick(row)
            if idx in parent:
                check(new == parent[idx], "Earlier selection disagrees")
            else:
                changes[idx] = new
    check(len(changes) == len(wanted)-1 == 63, "Role selections")
    return changes, pairs


def implicit(row, new, i, histories, view, forms, witnessed):
    user, t = row["_userid"]["m_userId"], row["_gameloop"]
    options = histories[user]
    pos = bisect_left(options, i)
    check(pos > 0, "No prior actor")
    who = view["players"][user]
    holder = next(r for n, r, _, _ in view["selections"] if n == options[pos-1])
    selected, = holder["m_delta"]["m_addUnitTags"]
    tag = divmod(selected, 1 << 18)
    stamp, actor, owner, live = at(view["states"][tag], t)
    check(live and stamp < t and actor.startswith("Hero") and owner == who and
          (who <= 5) != (new["m_snapshotUpkeepPlayerId"] == 11) and row["m_sequence"] is not None,
          "Implicit attack lacks an opposing selected primary")
    form = forms[user, fire.source_descriptor(row)]
    check(form == dict(m_abil=None, m_cmdFlags=524552, m_vector=None, m_unitGroup=None, m_otherUnit=None),
          "Unexpected descriptor translation")
    result = dict(row, **form, m_data={"TargetUnit": new})
    check(witnessed.get(fire.shape(result), {}).get("recordings", 0) > 0, "Unobserved order")
    return result


def qualify(case, view, receipt, plane):
    check(receipt["build"] == 98858 and receipt["root"] == ROOT and receipt["source"] == SOURCE,
          "Role evidence")
    old, parent = case["source"], case["parent"]
    changes, pairs = picks(view, parent, receipt)
    stats, skipped, fields = Counter(), Counter(), {}
    conflicts = prior.position_conflicts(old)
    forms = fire.translations(old, parent)
    previous = defaultdict(list)
    for i, row, _, _ in view["selections"]:
        previous[row["_userid"]["m_userId"]].append(i)
    for i, row, _, _ in view["shots"]+view["clicks"]:
        if i in parent:
            continue
        target = roles.unit(row)
        t, k = row["_gameloop"], row["_eventid"]
        word = target["m_tag"] if target else row["m_unitTag"]
        tag = divmod(word, 1 << 18)
        state = at(view["states"].get(tag, ()), t)
        if not state or state[1] not in {DRAGON, LOCUST, NEST}:
            continue
        check(old[i] == row, "Other source ordinal")
        name, role, owners, active, stamp = roles.classify(view, tag, t)
        if not active or stamp >= t:
            skipped[f"{name}/outside_prior_live"] += 1
            continue
        measurements = receipt["current"]
        if k == 39:
            check(measurements.get(f"{name}/{role}/39/prior_live", 0) > 0, "Unobserved click role")
            changes[i] = dict(row, m_unitTag=widen(word))
            stats[f"{name}/click"] += 1
            continue
        if i in conflicts or not plane_ok(plane, target):
            skipped[f"{name}/"+("position_conflict" if i in conflicts else "terrain")] += 1
            continue
        side = 10+view["cycles"][tag].team if name == DRAGON and role == "player" else None
        new = snapshot(row, name, owners, side)
        check(measurements.get(f"{name}/{role}/27/prior_live", 0) > 0 and
              measurements.get(f"{name}/snapshot_link/{new['m_snapshotUnitLink']}", 0) > 0, "Unseen target type")
        if k == 105:
            check(i not in case["eligible"], "Existing detached target")
            fields[i] = new
            stats[f"{name}/detached"] += 1
        elif (name == DRAGON and role == "player" and row["m_abil"] is None and row["m_cmdFlags"] == 1048840
              and measurements["pilot_implicit_target"] > 0):
            changes[i] = implicit(row, new, i, previous, view, forms, case["witnessed"])
            stats[f"{name}/implicit_order"] += 1
        else:
            skipped[f"{name}/other_order"] += 1
    stats["pilot_selections"] = 3
    stats["paired_symbiote_selections"] = 2*len(pairs)
    check(len(changes) == 224 and len(fields) == 606, "Qualified scope differs")
    return changes, fields, stats, skipped



def expand(case, extra, fields):
    source, initial = case["source"], case["parent"]
    check(set(extra).isdisjoint(initial) and set(fields).isdisjoint(case["eligible"]) and
          all(case["mapping"][i] is None for i in [*extra, *fields]), "Replaced earlier operand")
    parent, eligible = {**initial, **extra}, {**case["eligible"], **fields}
    support = {k: v["recordings"] for k, v in case["witnessed"].items()}
    issued, fate, home, _ = fire.convert(source, parent, eligible, support)
    combined = {**parent, **issued}
    order = sorted(combined)
    positions = {i: k for k, i in enumerate(order)}
    mapping = [positions[home[i]] if i in home else None for i in range(len(source))]
    rows = [combined[i] for i in order]
    labels = case["names"]
    labels_at = [labels.index(fate[i]) for i in range(len(source))]
    undo = {}
    for i, old in enumerate(case["mapping"]):
        if old is not None:
            dest = mapping[i]
            check(dest is not None and undo.setdefault(old, dest) == dest and rows[dest] == case["rows"][old]
                  and case["fate"][i] == labels_at[i], "Earlier command, destination pair or source fate changed")
    reverse = [undo[i] for i in range(len(case["rows"]))]
    check(reverse == sorted(set(reverse)), "Earlier destinations reordered")
    return dict(case, parent=parent, eligible=eligible, rows=rows, mapping=mapping, fate=labels_at), reverse


def dynamic_orders(case, previous, view):
    """Check all additional short orders issued while a translated vehicle or Symbiote is selected."""
    bank, group = {}, {}
    admitted = Counter()
    for i, old in enumerate(case["source"]):
        t, user = old["_gameloop"], old["_userid"]["m_userId"]
        if old["_eventid"] == 28 and i in case["parent"]:
            tags = old["m_delta"]["m_addUnitTags"]
            bank[user] = divmod(tags[-1], 1 << 18) if tags else None
            group[user] = i
        dest = case["mapping"][i]
        if dest is None or previous["mapping"][i] is not None or case["names"][case["fate"][i]] != "order":
            continue
        if group[user] in previous["parent"]:
            continue
        if bank[user] is None:
            admitted["after_return"] += 1
            continue
        tag = bank[user]
        stamp, name, pilot, live = at(view["states"][tag], t)
        check(name in (DRAGON, SYM) and live and stamp < t and pilot == view["players"][user] and
              roles.owner_at(view, tag, t)[1], "Short order outside selected lifetime")
        admitted[name] += 1
    return admitted


def build_case(source, raw, original, case, view, controls, plane):
    check(same_operand(load_protocol(41810)) == 89 and same_operand(target_protocol()) == 91,
          "Unverified unit operand")
    delta, fields, stats, skipped = qualify(case, view, controls, plane)
    current, reverse = expand(case, delta, fields)
    actors = dynamic_orders(current, case, view)
    rows, mapping, names, labels = (current[k] for k in ("rows", "mapping", "names", "fate"))
    with ZipFile(BytesIO(original)) as z:
        old_wire = z.read(UNIT)
        baseline = z.read("baseline-28414.zip")
    codec = target_protocol()
    check(encode_game_events([rows[i] for i in reverse], codec) == old_wire, "Could not restore the 90,851 inputs")
    wire = encode_game_events(rows, codec)
    check([strip(r) for r in codec.decode_replay_game_events(wire)] == rows, "Incomplete output encoding")
    trace, proof = provenance(current)
    check(len(mapping) == 104257 and next(i for i, j in enumerate(mapping) if j is None) == 33 and
          proof["counts"]["represented"] == 93393 and len(rows) == 79236, "Scope changed")
    changed = Counter()
    for before, after in zip(case["fate"], labels, strict=True):
        if before != after:
            changed[names[before]+"/"+names[after]] += 1
    lookup = dict(role_controls=EVIDENCE[1], fire_shapes=fire.SHAPE_PIN[1])
    used = Counter(str(fields[i]["m_snapshotUnitLink"]) for i in fields if mapping[i] is not None)
    ledger = dict(promoted_original_ordinals=sorted(delta), additional_target_ordinals=sorted(fields),
                  retained_output_ordinals=reverse,
                  selected_pilot_tags=[list(tag) for tag in sorted(view["cycles"])],
                  last_symbiote_removal=roles.symbiote_pairs(view)[-1][1])
    files = {PARENT: raw, UNIT: wire, TRACE: fire.compact(mapping),
             STATUS: fire.compact(dict(names=names, rows=labels)), PROOF: fire.compact(ledger), LEDGER: trace}
    info = dict(format="role-inputs-98858-v1", source=SOURCE, root=ROOT, build=98858, evidence=lookup,
                previous_inputs=90851, prior_rows_restored=len(reverse), old_wire=record(old_wire),
                output_rows=len(rows), source_inputs=len(mapping), source_fates=Counter(names[n] for n in labels),
                changes=changed, selected_short_orders=actors, source_commands=proof,
                direct_and_detached=stats, detached_targets_used=used, exclusions=skipped,
                first_missing=dict(ordinal=33, loop=68, event=46),
                changed_revival_windows=fire.changed_revivals(source, baseline, rows),
                command_life=fire.lifecycle(rows), source_sync_preserved=308, target_sync_values=0,
                allocator_verified=False, dynamic_tags="retained_source_slot_and_generation",
                historical_match_timeline_verified_in_target=False, complete_replay=False, native_playback_verified=False,
                files={k: record(v) for k, v in files.items()})
    files[REPORT] = encoded(info)
    return fire.seal(files), info


def build(source, old, wells, controls, shapes):
    raw = pinned(old, *BASE)
    with ZipFile(BytesIO(raw)) as z:
        original = z.read(GAME)
    check((len(original), digest(original)) == INPUT, "Earlier stream changed")
    proof = json.loads(pinned(controls, *EVIDENCE))
    case, _ = prior.load(source, Archive(original), shapes)
    plane = grid(wells, 2240899, WELLS, HISTORICAL_GRID)
    return build_case(source, raw, original, case, roles.collect(source, SOURCE), proof, plane)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "old", "wells", "controls", "shapes", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    check(not dest.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with dest.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), sort_keys=True, indent=2))
