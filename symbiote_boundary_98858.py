"""One selected Spike Burst input on the death loop. No assumption of ability execution."""
from argparse import ArgumentParser
import json
from pathlib import Path

from abathur_orders_98858 import (BURST, HERO, REFERENCE, SOURCE, at, check, delete_zero_bit,
    digest, encode_game_events, encode_physical, iter_frames, iter_game_events, native_encode,
    native_row, observe, pinned, read_match, remove_items, simple, strip, tag, timeline)


def inspect(path, modern):
    actions, _, _, stats = observe(path, modern)
    link = stats["links"][BURST]
    flags = stats["flags"][BURST]
    check((link, flags, len(actions[BURST])) == ((201, 524544, 109) if modern else (171, 1048832, 95)),
          "Ordinary Spike Burst evidence changed")
    codec, raw, user, owner, lives, hero, identities, until, _, _ = read_match(path, modern)
    bits = 22 if modern else 18
    hero_word = tag(hero)[0] << bits | tag(hero)[1]
    selected = set()
    windows = []
    waiting = None
    for i, (row, prev, frame) in enumerate(iter_frames(codec, raw)):
        t, kind = row["_gameloop"], row["_eventid"]
        if t >= until:
            break
        if row["_userid"]["m_userId"] != user or kind not in (27, 28, 29):
            continue
        check(kind != 29 and encode_physical(codec, row, prev) == frame, "Physical selection/order")
        if kind == 28:
            check(row["m_controlGroupId"] == 10, "Selection bank")
            delta = row["m_delta"]
            selected = set(remove_items(sorted(selected), delta["m_removeMask"])) | set(delta["m_addUnitTags"])
            if waiting is not None:
                issue, event = waiting
                if selected == {hero_word} and t == event["_gameloop"] + 1:
                    windows.append((issue, event))
            waiting = None
            continue
        waiting = None
        if not simple(row) or row["m_cmdFlags"] != flags:
            continue
        active = [life for life in lives if life.born < t <= life.died]
        if len(active) != 1 or active[0].died != t or active[0].killer_reported:
            continue
        index, generation = active[0].key
        if selected != {hero_word, index << bits | generation}:
            continue
        state = at(identities[tag(hero)], t)
        check(state and state[0] < t and state[1:] == (HERO, owner, True), "Primary hero")
        if modern:
            check(native_encode([native_row(row, prev, codec)]) == frame, "Native boundary frame")
        waiting = i, strip(row)
    expected = [(29654, 3256, 188), (101073, 10591, 188)] if modern else [(6148, 1207, 171)]
    check([(i, r["_gameloop"], r["m_abil"]["m_abilLink"]) for i, r in windows] == expected,
          "Selection and release witnesses")
    return codec, windows, actions[BURST]


def generate(source, reference, parent, out):
    base = json.loads(pinned(parent/"ordinals.private.json", 400877,
        "5ac38c9e408436fc7238bad26b8748b05de212c64a80cc281f319e75749b97cb"))
    _, [(i, old)], ordinary = inspect(source, False)
    p, controls, current = inspect(reference, True)
    occupied = {j for j, _, _ in base}
    check(i not in occupied and {j for j, _ in ordinary} <= occupied, "Prior coverage")
    check(old["m_abil"] == dict(m_abilLink=171, m_abilCmdIndex=0, m_abilCmdData=None)
          and 1 <= old["m_sequence"] <= 2**32, "Command payload")
    check({delete_zero_bit(old["m_cmdFlags"], b) for b in range(9, 15)} == {524544}, "Flag map")
    new = {**old, "m_abil": {**old["m_abil"], "m_abilLink": 201}, "m_cmdFlags": 524544, "m_vector": None}
    for _, order in current:
        check(all(new[k] == order[k] for k in ("m_abil", "m_cmdFlags", "m_data", "m_unitGroup",
              "m_otherUnit", "m_vector")), "Unwitnessed native order shape")
    wire = encode_game_events([new], p)
    native = native_row(new, 0, p)
    check(native_encode([native]) == wire and [f.event for f in iter_game_events(wire)] == [native]
          and [strip(r) for r in p.decode_replay_game_events(wire)] == [new], "Target codecs")
    ledger = json.dumps([[i, old["_gameloop"], 27]], separators=(",", ":")).encode()
    report = dict(source=SOURCE, reference=REFERENCE, ordinal=i, loop=old["_gameloop"],
                  ordinary_examples=[len(ordinary), len(current)], release_controls=[j for j, _ in controls],
                  release_control_ability="Cancel Symbiote", cast_verified=False, playback_verified=False,
                  wire_sha256=digest(wire), ledger_sha256=digest(ledger))
    out.mkdir()
    (out/"game-inputs.private.bin").write_bytes(wire)
    (out/"ordinals.private.json").write_bytes(ledger)
    (out/"receipt.json").write_text(json.dumps(report, indent=2)+"\n")
    return report


if __name__ == "__main__":
    parser = ArgumentParser()
    for name in ("source", "reference", "parent", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(generate(args.source, args.reference, args.parent, args.output))
