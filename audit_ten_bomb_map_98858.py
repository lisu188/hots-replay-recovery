"""Independent readback of TEN's Verdant Spheres variant and its limited cost model."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from verify_attackable_wells_98785 import archive

OLD = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
HERO = "39cf6954288e32edd73dfed13f82e45ab5f944a54f9f3fa9adaf2aacc7ffc13b"
RECORDER = "c02f2201bb2519c0d8ca1eec686671d120bb6c4e73f0053642c2c17a238eb77b"
EFFECTS = r"Base.StormData\GameData\EffectData.xml"
MODEL = "KaelthasVerdantSpheresDeactivateLivingBombModifyPlayer"


def diff(before, after):
    """Undo a single compact catalog extension and retain its two field positions."""
    check(before.keys() == after.keys() and [n for n in before if before[n] != after[n]] == [EFFECTS],
          "Unrelated map change")
    a, b = before[EFFECTS], after[EFFECTS]
    closing_tag = b"</Catalog>\r\n"
    check(a.endswith(closing_tag) and b.startswith(a[:-len(closing_tag)]) and b.endswith(closing_tag),
          "Original catalog not a prefix")
    delta = b[len(a)-len(closing_tag):-len(closing_tag)]
    check(not any(bad in delta for bad in (b"<!", b"<?", b"&")), "Unexpected catalog tokens")
    old, new = ET.fromstring(a), ET.fromstring(b)
    check(len(new) == len(old)+1, "Expected exactly one override")
    overlay = ET.fromstring(delta)
    check(old.tag == new.tag == "Catalog" and not any(v.get("id") == MODEL for v in old) and
          overlay.tag == "CEffectModifyPlayer" and overlay.attrib == {"id": MODEL} and
          not (overlay.text or "").strip() and len(overlay) == 2, "Wrong effect")
    check(all(v.tag == "EffectArray" and not len(v) and not (v.tail or "").strip() and not (v.text or "").strip()
              and v.attrib == {"index": str(i), "Value": ("0", "0.000")[i]}
              for i, v in enumerate(overlay)), "Changed array operation")
    return overlay


def resolve(tree, overlay):
    """Resolve the target paths from the stock EffectArray, never from a filename or order count."""
    effect, = [e for e in tree if e.tag == overlay.tag and e.get("id") == overlay.get("id")]
    check(effect.find("WhichPlayer").get("Value") == "Caster", "Another player")
    effects = effect.findall("EffectArray")
    values = {}
    check(len(effects) == len(overlay) == 2, "Unexpected number of writes")
    for patch in overlay:
        operation = effects[int(patch.get("index"))]
        kind, ability, path = operation.get("Reference").split(",")
        check((kind, ability, operation.get("Operation")) == ("Abil", "KaelthasLivingBomb", "Set"),
              "Another target")
        values[path] = [operation.get("Value"), patch.get("Value")]
    check(values == {"Cost[0].Vital[Energy]": ["50", "0"], "Cost[0].Cooldown.TimeUse": ["10", "0.000"]},
          "Wrong effective changes")
    return values


def cost_schedule(ticks, ready_time):
    """Count separated attempts backwards, independent of the forward scan."""
    cutoff = None
    n = 0
    for t in reversed(ticks):
        if cutoff is None or t <= cutoff:
            n += 1
            cutoff = t-ready_time
    return n


def walk(game, tracker, mapped, chosen, counters):
    players = {r["m_playerId"]: r["m_userId"] for r in tracker if r["_eventid"] == 9}
    heroes = [(e["m_controlPlayerId"], e["m_unitTagIndex"], e["m_unitTagRecycle"]) for e in tracker
              if e.get("m_unitTypeName") == b"HeroKaelthas" and e["_eventid"] == 1]
    check(sorted(p for p, _, _ in heroes) == [4, 7], "Unexpected protagonists")
    results = []
    for p, slot, generation in sorted(heroes):
        who = players[p]
        history = [(e["_eventid"], e["_gameloop"]) for e in tracker if
                   (e.get("m_unitTagIndex"), e.get("m_unitTagRecycle")) == (slot, generation)
                   and e["_eventid"] in (1, 2, 12)]
        check([q for q, _ in history[:3]] == [1, 2, 12], "Different life transitions")
        birth, death, revival = [t for _, t in history[:3]]
        by_user = [(j, e) for j, e in enumerate(game) if e["_userid"]["m_userId"] == who]
        uses, times, late, unresolved = [], [], [], []
        prior, passed = None, 0
        for pos, (j, e) in enumerate(by_user):
            k, t = e["_eventid"], e["_gameloop"]
            if k == 27:
                prior = (e["m_abil"] or {}).get("m_abilLink")
            elif k != 103 or e["m_state"] == 0:
                continue
            if prior is not None and t <= revival:
                check(prior == 577, "Other explicit order before returning")
            if prior not in (572, 577):
                continue
            if prior == 577:
                uses.append(t)
                check(k == 27 and e["m_data"] == {"None": None}, "Different trait")
            else:
                times.append(t)
                target = e["m_data"]["TargetUnit"] if k == 27 else by_user[pos-1][1]["m_target"]
                if k != 27:
                    before = by_user[pos-1][1]
                    check(before["_eventid"] == 105 and before["m_sequence"] == e["m_sequence"] and
                          before["_gameloop"] == t and mapped[by_user[pos-1][0]] == mapped[j], "Broken pair")
            dest = mapped[j]
            if dest is None:
                check(prior == 572, "Missing trait")
                old_tag = target["m_tag"]
                born, = [r for r in tracker if r["_eventid"] == 1 and
                         old_tag == (r["m_unitTagIndex"]*262144+r["m_unitTagRecycle"])]
                unresolved.append(born["m_unitTypeName"].decode("ascii"))
                late.append((t, born["_gameloop"]))
                continue
            check(dest in chosen, "Missing current issue")
            row = chosen.pop(dest)
            expected = 393 if prior == 577 else 387
            check((row["_userid"]["m_userId"], row["_gameloop"], row["m_sequence"], row["m_abil"]) ==
                  (who, t, e["m_sequence"], dict(m_abilLink=expected, m_abilCmdIndex=0, m_abilCmdData=None)),
                  "Different issue")
            if prior == 572:
                passed += 1
                operand = row["m_data"]["TargetUnit"]
                index, recycle = divmod(target["m_tag"], 262144)
                check(operand["m_tag"] == index*4194304 + recycle and
                      operand["m_snapshotPoint"] == target["m_snapshotPoint"], "Different operand")
        check(len(uses) == 1 and birth < uses[0] < death < revival < min(times), "Unexpected chronology")
        counts = dict(Counter(unresolved))
        row = dict(player=p, born=birth, activated_order=uses[0], first_death=death, first_revival=revival,
                   first_bomb_order=times[0], attempts=len(times), represented_bombs=passed,
                   omitted_targets=counts, opportunities_under_cooldown_only={
                       "stock_160": cost_schedule(times, 160), "adapted_0": cost_schedule(times, 0)})
        check(all(counters[p][k] == v for k, v in row.items()), "Disagreement with map builder")
        results.append(dict(row, omitted_birth_ticks=Counter(str(b) for _, b in late)))
    check(not chosen, "Unexplained projected issue")
    return results


def damage_tests(before, after):
    """Use the actual affected member and change one detail at a time."""
    raw, a = after[EFFECTS], before[EFFECTS]
    offset = len(a)-len(b"</Catalog>\r\n")
    first, tail = raw[:offset], raw[offset:]
    corrupt = [a, first.replace(b'Value="60"', b'Value="59"', 1)+tail]
    for old, new in ((b'index="0"', b'index="1"'), (b'index="1"', b'index="2"'),
                     (b'Value="0"', b'Value="50"'), (b'Value="0.000"', b'Value="10"'),
                     (b'Deactivate', b'Activate'), (b'index="1"', b'Operation="Add" index="1"'),
                     (b'index="0"', b'index="0" removed="1"')):
        check(tail.count(old) == 1, "Mutation did not find one field")
        corrupt.append(first+tail.replace(old, new))
    cases = [{**after, EFFECTS: v} for v in corrupt]
    cases += [{**after, "MapScript.galaxy": b""}, {**after, "Unexpected.xml": b""}]
    for modified in cases:
        try:
            diff(before, modified)
        except (ValueError, ET.ParseError):
            continue
        raise ValueError("Missed altered map")
    return len(cases)


def audit(source, recorder, parent, catalog, child, receipt):
    report = json.loads(receipt.read_bytes())
    pinned(parent, 2240899, OLD)
    pinned(source, 635140, SOURCE)
    image = pinned(child, report["candidate_bytes"], report["candidate_sha256"])
    check(report["parent_sha256"] == OLD and report["target_build"] == 98858 and
          report["stock_catalog_sha256"] == HERO and report["source_scope"]["recorder"] == RECORDER and
          report["source_scope"]["source"] == SOURCE, "Different evidence")
    a, b = archive(parent), archive(child)
    overlay = diff(a, b)
    check(report["member"] == EFFECTS and digest(b[EFFECTS]) == report["after_member_sha256"] and
          digest(a[EFFECTS]) == report["before_member_sha256"], "Other effect receipt")
    values = resolve(ET.fromstring(pinned(catalog, 276044, HERO)), overlay)
    invalid = damage_tests(a, b)
    with closing(MPQArchive(source)) as arc:
        old = load_protocol(41810)
        game = list(old.decode_replay_game_events(read_member(arc, "replay.game.events")))
        tracker = list(old.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
    with ZipFile(BytesIO(pinned(recorder, 14165209, RECORDER))) as z:
        current, mapped = z.read("game-inputs.bin"), json.loads(z.read("source-to-output.json"))
    chosen, prior = {}, 0
    p = target_protocol()
    named = p.decode_replay_game_events(current)
    for i, (row, frame) in enumerate(zip(named, iter_game_events(current), strict=True)):
        if row["_eventid"] == 27 and (row["m_abil"] or {}).get("m_abilLink") in (387, 393):
            check(native_row(row, prior, p) == frame.event, "Different numeric decoding")
            chosen[i] = row
        prior = row["_gameloop"]
    check(i+1 == 80823 and len(chosen) == 887 and len(mapped) == len(game) == 104257, "Other projection")
    results = walk(game, tracker, mapped, chosen, {q["player"]: q for q in report["source_scope"]["spells"]})
    check(sum(v["represented_bombs"] for v in results) == 885, "Different spell projection")
    return dict(format="ten-bomb-map-audit-v1", map_sha256=digest(image), effects=values,
                checked_current_frames=i+1, current_issues_checked_numerically=887,
                unchanged_content_members=len(a)-1, checks=results, map_mutations_rejected=invalid,
                native_playback_verified=False, target_sync_values=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "recorder", "parent", "catalog", "child", "receipt"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
