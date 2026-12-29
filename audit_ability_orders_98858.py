"""Check the orders added by `ability_orders_98858.py` against the recording, without calling the builder.

The audit finds the ability of every open order itself: by its old number, or by the birth of the item that it names. It
translates the flags with a fixed table, which must explain all orders that earlier stages translated. Where current
recordings contain the ability, they must also show this kind of target and the same way of holding the button. Then
`audit_unit_orders_98858.inspect` derives every row that the stage must add and compares it with the result.
"""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from ability_orders_98858 import ABILITIES, BASE, BRANCH, USE
from audit_sparse_extension_98858 import read_checked
from audit_unit_orders_98858 import FEWEST, INTERVALS, World, evidence, form, inspect, split
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from offline_checkpoint_98858 import record
from protocol_loader import load_protocol
from sparse_extension_98858 import baseline

FLAGS = {0x100: 0x100, 0x10A: 0x10A, 0x100100: 0x80100, 0x100108: 0x80108, 0x110108: 0x88108, 0x10100: 0x8100,
         0x80100: 0x40100, 0x200100: 0x100100}
RELEASED = {348: 111, 391: 115}  # mounting and the Hearthstone: their orders are no longer held
HOLD = 0x80000


def descriptors(old, world, table, use):
    """Return pairs of an old and a current order descriptor, the evidence for each order form, and counts."""
    pairs, forms, counts = set(), {}, Counter()
    orders = [(e, k) for e, k in zip(old["source"], old["mapping"], strict=True) if e["_eventid"] == 27]
    known = {form(e) for e, k in orders if k is not None}
    for e, k in orders:
        ability, flags = e["m_abil"], FLAGS[e["m_cmdFlags"]]
        if k is not None:
            row = old["rows"][k]
            plain = row["m_cmdFlags"] == flags
            check(plain or RELEASED[ability["m_abilLink"]] == row["m_abil"]["m_abilLink"] and
                  row["m_cmdFlags"] == flags - HOLD, "The flag table contradicts an earlier translation")
            counts["orders with the same flags" if plain else "orders that are no longer held"] += 1
        if form(e) in known:
            continue
        what = str(ability["m_abilLink"])
        if e["m_otherUnit"] is not None:
            birth = world.past[split(e["m_otherUnit"])][0]
            check(birth["m_controlPlayerId"] == world.players[e["_userid"]["m_userId"]] and birth["_gameloop"] <= e["_gameloop"],
                  "An order with the item of another player")
            what = birth["m_unitTypeName"].decode()
        found = table.get("%s/%d" % (what, ability["m_abilCmdIndex"]))
        if found is None:
            continue
        (kind, _), number = *e["m_data"].items(), found["number"]
        recorded = [seen.split("/") for seen in use["abilities"]["98858"].get("%d/0" % number, {"forms": []})["forms"]]
        check(bool(recorded) == found["recorded"], "Wrong statement about a recorded number")
        check(not recorded or kind in [k for k, _ in recorded] and
              bool(flags & HOLD) in [bool(int(f, 16) & HOLD) for _, f in recorded], "Current recordings use the ability differently")
        name = "%s/%#x" % (kind, flags)
        seen = use["flags"].get(name, [0, 0])[1] if name in found["forms"] else 0
        forms["%#x/%d/0/%s" % (flags, number, kind)] = {"recordings": seen if seen >= FEWEST else 0}
        pairs.add((form(e), form(dict(e, m_cmdFlags=flags, m_abil=dict(m_abilLink=number, m_abilCmdIndex=0, m_abilCmdData=None),
                                      m_vector=None, m_otherUnit=None))))
    return pairs, forms, counts


def audit(source, projection, intervals, observations, result):
    old, raw = baseline(source, projection, BASE), result.read_bytes()
    pinned(source, 635140, SOURCE)
    codec, times, read = load_protocol(41810), intervals.read_bytes(), {}
    check(digest(times) == INTERVALS, "Other revival times")
    for name, pin in (ABILITIES, USE):
        text = (observations/name).read_bytes().replace(b"\r\n", b"\n")
        check((len(text), digest(text)) == pin, "Different evidence")
        read[name] = json.loads(text)
    with closing(MPQArchive(source)) as archive:
        tracker = list(codec.decode_replay_tracker_events(read_member(archive, "replay.tracker.events")))
        lobby = codec.decode_replay_initdata(read_member(archive, "replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
    world, proof = World(tracker, lobby["m_slots"], json.loads(times)), evidence(observations)
    check(len(world.soldiers) == 42 and len(world.hero) == 10, "Another match")
    pairs, forms, counts = descriptors(old, world, read[ABILITIES[0]]["translations"], read[USE[0]])
    check(forms.keys().isdisjoint(k for k, seen in proof["forms"].items() if not seen["recordings"]), "A refused form")
    case = read_checked(raw, old, BRANCH)
    found = inspect(old, world, dict(proof, forms=proof["forms"] | forms), case, pairs)
    check(case["report"]["evidence"] == dict(added=found["added"], left_open=found["left_open"],
                                             references=[ABILITIES[1][1], USE[1][1]]), "Different evidence")
    used = Counter(row["m_abil"]["m_abilLink"] for row in case["extra"].values() if row["_eventid"] == 27 and row["m_abil"])
    return dict(found, archive=record(raw), earlier_flags=dict(sorted(counts.items())), new_descriptors=len(pairs),
                orders_by_number={str(k): n for k, n in sorted(used.items())}, frames_checked_by_two_codecs=case["native_frames"],
                restored_frames=len(old["rows"]), restored_bytes=case["restored_bytes"], represented=case["report"]["represented"],
                unresolved=case["report"]["unresolved"], target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "intervals", "observations", "result"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
