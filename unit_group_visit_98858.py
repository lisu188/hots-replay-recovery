"""Check the ordinary null-region group path and distinguish script removal from list order."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from struct import unpack

from active_order_98348 import reuse_batch, validate
from blocker_death_wire import BLOCKERS
from blocker_reuse_turn_98858 import SOURCE, inspect, possible_cuts
from convert_historical_pings import placements
from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_native_signatures_98858 import native as signatures
from galaxy_script_load_98858 import ROOT, catalog, norm
from lift_protocol_98785 import Image, OLD_PE, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import WELLS, load_sources
from verify_unit_retirement import MANAGER, TEXT_RVA, verify as retirement

WINDOWS = {
    (0x992f50, 0x992fa0): "30ec0d0655fe06e0a697a4f141df13def4df6dd944335339eacb8af904783123",
    (0x20c5420, 0x20c5568): "c1be1e0b9271fd7da63078ce26dab0a383ffbd3effd81945e06e8c33f2860ec2",
    (0x20c59c0, 0x20c5de7): "7f5d54efffe8dd5b877a36e9cdd9bbc98475dd22a14575303e77d4eb0a943b9e",
    (0x20c7f40, 0x20c812e): "15869ee030c9e4c055592cbf2870f1686d67bdc137c1b1c3aff701bf24abe874",
    (0x20c69e0, 0x20c6a9f): "61259c27690de64602732c453a5538684506dac888c8e753a543191e02ae1dac",
    (0x20c8170, 0x20c8374): "117b908a4220e91a91f311aa580cb07dab3ac0e76af96f2c9bfacddd5394bea6",
    (0x20cabf0, 0x20cacf9): "e9b8ecd652489fe0cd120b3dff98387fa9b32dc59b595dedfd8f4b717e939df6",
    (0x20cad00, 0x20cae0a): "1170f4d7841052a8d8d53e7d9143d2cf133c254d2edddb75dc9c8e3fa722bb21",
    (0x64e870, 0x64e9ac): "b4bd37e88e861535fe532ed595689ffc710741ab54e201af373fc630cb9c8f7c",
    (0x2007e2e, 0x2007e6f): "46f90410a3fb10324b69bca750cdf7987a62eb08cfdb03918cf4e139154efb51",
    (0x200816b, 0x20081b0): "d634f28fa236032424c8793a91822bd27f634dc09c477e340ce17188d2243c22",
    (0x239b6a, 0x239b97): "75b5c595aa01c299ad7cfaa007486431d5eaf6b5a9ce8d33bc1b0983fc3726ef",
    (0x239e72, 0x239ecb): "7374b2cc2843a4b596478d7e1df8534acda4a1589bc3db8c53084ceff96f0c5b",
    (0xaeea40, 0xaeea98): "15828dc9e5e60939f5ca9752346692300bb1d71ad1f4e8fceb11e6a9ef03642d",
    (0xaf1ea2, 0xaf1eb5): "da2e7331617b0634c4dbc6dd3ba337bf6d7512f7a5cd29ce34db168e7baaad46",
    (0xaf08c3, 0xaf08d8): "3a25a6b9bc414c19f480281d119e6f8306540c41e9015c88e2bd751a39e1542a",
    (0xafbbba, 0xafbbcf): "0491377418f676244ee4e43afa466b9989a14929f1ba5422b9e250436d765ac7",
    (0xafb919, 0xafb92d): "1d8b2a33f2c3c6f96b67613af71904da2450cb98c427b148359b9f9dcc3e2f44",
    (0xafbb60, 0xafbb75): "60016b50c7c86b484d75c1aea17056b6f1a0cb289d30b44beb7e8e5902cb51f6",
    (0x63fc20, 0x63fd8e): "2458e47a0714294fc243a3822fab623ef8b2de60cb90fafee6a33f525cff4c18",
    (0x201a360, 0x201a393): "e61c424b303e864a776d94e82d9d16af7f1021a2b7e1da63fb92112d5f3215e7",
    (0x200f380, 0x200f45c): "a156093d2eeabcec7951de304c1ca39dbc27b3345ce90f6548eb8c113eeb09ab",
}
CONSTANTS = {
    # (name reference, registration call, spelling in .rdata, integer argument)
    "c_unitCountAll": (0xaf1ea5, 0xaf1eb0, 0x26b97b0, 0),
    "c_playerAny": (0xaf08c8, 0xaf08d3, 0x26b7b90, 16),
    "c_targetFilterMissile": (0xafb91e, 0xafb928, 0x26c9750, 21),
    "c_targetFilterDead": (0xafbb65, 0xafbb70, 0x26c9b00, 34),
    "c_targetFilterHidden": (0xafbbbf, 0xafbbca, 0x26c9b70, 36),
}
ENTRY = {
    1799: ("UnitGroup", "u", "s4rf4", 0x2007e2e, 0x2007e43, 0x20c69e0),
    1818: ("UnitGroupCount", "4", "u4", 0x200816b, 0x2008171, 0x20c8170),
    1819: ("UnitGroupUnit", "U", "u4", 0x2008182, 0x2008188, 0x20cabf0),
    1820: ("UnitGroupUnitFromEnd", "U", "u4", 0x2008199, 0x200819f, 0x20cad00),
    1459: ("UnitRemove", "-", "U", 0x2004dd4, 0x2004de4, 0x2055420),
}
SCRIPTS = (
    ("MapScript.galaxy", 22, 55, "cfc79b0ca427ac1627aaa19992a8c8c4fc611012fdc183dc54dd4fab668850b2"),
    ("MapScript.galaxy", 862, 867, "215394d07fbc11b155c0d6c2c5a1eec2ef2851fc86ae0c75279f8f1892b15e80"),
    ("gamelib.galaxy", 16360, 16373, "49911ceeed4884029fd685acb7c8f00487ec93601351e47fd3bef7a5bc0951d2"),
    ("nativelib.galaxy", 1817, 1847, "bb3e1dfa3502700f16d0929fe8585168c8e85ae4931063fd584a41c8720602f5"),
)
SITES = (0x992f50, 0x20c5420, 0x20c59c0, 0x20c7f40, 0x20c69e0, 0x20c8170, 0x20cabf0,
         0x20cad00, 0x64e870, 0x20c5c66, 0x20c5d5c, 0x2007e43, 0x200819f, 0xaeea40, 0x200f380)


def native(old, path, current):
    reference, text, latest = pinned(old, OLD_PE), pinned(path, TEXT), pinned(current, LATEST)
    older, newer = Image(reference), Image(latest)
    retirement(old, path)
    declared, jump, *_ = signatures(old, path, current)

    def read(address, n):
        base = address - TEXT_RVA
        return text[base:base + n]

    def opcode(site, data):
        expected = bytes.fromhex(data)
        check(read(site, len(expected)) == expected, f"Operand at {site:#x}")

    def relative(site, data, target):
        opcode(site, data)
        disp = site + len(bytes.fromhex(data))
        check(disp + 4 + unpack("<i", read(disp, 4))[0] == target, f"Reference at {site:#x}")

    for (a, b), identity in WINDOWS.items():
        check(digest(read(a, b - a)) == identity, f"Window at {a:#x}")
    for idx, (name, ret, args, entry, site, target) in ENTRY.items():
        check(declared[idx] == (name, ret, args) and jump[idx] == entry, "Native signature or dispatch")
        relative(site, "e8", target)
    for name, (place, call, literal, number) in CONSTANTS.items():
        encoded = name.encode() + b"\0"
        check(older.read(literal, len(encoded)) == encoded == newer.read(literal + 0x3000, len(encoded)),
              "Constant name")
        relative(place, "488d0d", literal)
        relative(call, "e8", 0xaeea40)
        # Reconstruct the length and value from each local argument sequence.
        if place == 0xaf1ea5:
            opcode(place - 3, "4533c0")
            opcode(place + 7, "418d500e")
            length, value = read(place + 10, 1)[0], 0
        else:
            opcode(place - 5, "ba")
            length, = unpack("<I", read(place - 4, 4))
            if call - place == 10:
                opcode(place + 7, "448bc2")
                value = length
            else:
                opcode(place + 7, "448d42")
                value = length + unpack("<b", read(place + 10, 1))[0]
        check((length, value) == (len(name), number), "Group constant value")
    relative(0xaeea93, "e9", 0x200f380)
    opcode(0x200f3b8, "897328")
    for site, target in ((0x20c6a77, 0x20c59c0), (0x20c59e8, 0x20c7f40),
                         (0x20c5c66, 0x992f50), (0x20c5ce3, 0x201a360), (0x20c5d4d, 0x63fc20),
                         (0x20c5d5c, 0x20c5420), (0x20c545e, 0x64e870)):
        relative(site, "e8", target)
    relative(0x992f50, "0fb705", MANAGER)
    relative(0x20c5a4f, "0f84", 0x20c5c66)
    relative(0x20c5dbb, "0f85", 0x20c5ca0)
    opcode(0x20c5ca0, "4585f6740a")
    opcode(0x20c5cb8, "83fe0f770a")
    opcode(0x20c5d61, "0fb7431466413bc4743c")
    opcode(0x20c5441, "8b5a10")
    opcode(0x20c5470, "488b452848c1ea16895c88fc")
    opcode(0x20c81a5, "418b411885d20f84ba010000")
    opcode(0x20cad2a, "418b49188bc12bc2")
    opcode(0x20cad42, "498b41288b0488")
    find = fingerprints(old, current, OLD_PE, LATEST)
    locations = {}
    for site in SITES:
        target, match = find(site)
        locations[hex(site)] = dict(address=hex(target), via=match["location"])
    return dict(reference=OLD_PE, text=TEXT, latest=LATEST, checked_windows=len(WINDOWS),
                reference_window_bytes=sum(b - a for a, b in WINDOWS),
                signatures={name: idx for idx, (name, *_) in ENTRY.items()},
                constants={name: v[-1] for name, v in CONSTANTS.items()}, unwind_candidates=locations,
                current_instructions_verified=False)


def scripts(root, index, wells, xml, source):
    main, libraries = load_sources(root, index, wells)
    additions, _ = catalog(index, xml, source, root)
    corpus = {ROOT: main, **libraries, **{k: norm(v) for k, v in additions.items()}}
    for name, start, end, fingerprint in SCRIPTS:
        region = "\n".join(corpus[name].splitlines()[start - 1:end])
        check(digest(region.encode()) == fingerprint, "Query or sorting script changed")
    old, stock = main.splitlines(), libraries["gamelib.galaxy"].splitlines()
    for a, b in ((863, 16360), (865, 16367)):
        check(old[a - 1].strip() == stock[b - 1].strip(), "Different null-region filter")
    check("gt_HistoricalGatesOpen_Func" in old[784] and "gt_HistoricalGatesOpen_Func" in old[883]
          and "TriggerAddEventTimer" in old[884] and "gf_HistoricalGatesOpenInit();" in old[949],
          "Adapted timer route")
    setters = [(k, i, match[1]) for k, text in corpus.items()
               for i, line in enumerate(text.splitlines(), 1)
               for match in re.finditer(r"\b(GameSetSeed(?:Locked)?)\b", line)]
    check(setters == [("nativelib.galaxy", n, "GameSetSeedLocked") for n in (1830, 1845)],
          "Different script setter references")
    return dict(map_sha256=WELLS, files_examined=len(corpus), checked_regions=len(SCRIPTS),
                same_group_expressions=2, seed_resets=0, seed_lock_mentions=len(setters),
                runtime_inclusion_verified=False)


def from_end(group, position):
    """Ordinary positive positions. Script null is represented as None."""
    if type(position) is not int or not 1 <= position <= len(group):
        return None
    return group[len(group) - position]


def removal_order(visits, layout, adapted):
    """Stable group membership and passing unit filters are explicit inputs to this test."""
    visits = validate(visits)
    check(set(visits) == layout.keys(), "Incomplete group membership")
    result = []
    for family in BLOCKERS:
        units = [i for i in visits if layout[i][0] == family]
        positions = [layout[i][1:] for i in units]
        check(len(set(positions)) == len(units), "Tied authored positions")
        if not adapted:
            result.extend(from_end(units, n) for n in range(len(units), 0, -1))
            continue
        while units:
            chosen = None
            for n in range(len(units), 0, -1):
                slot = from_end(units, n)
                _, x, y = layout[slot]
                if chosen is None or y < best_y or (y == best_y and x < best_x):
                    chosen, best_x, best_y = slot, x, y
            units.remove(chosen)
            result.append(chosen)
    check(len(result) == len(visits), "Unexpected group type")
    return tuple(result)


def invert_pass(output, flags):
    """Fix flags by visit position. Compute the unique projected input permutation."""
    output = validate(output)
    bits = tuple(flags)
    check(len(output) == len(bits) and all(type(b) is bool for b in bits), "Decision count")
    split = sum(bits)
    chosen = iter(reversed(output[:split]))
    kept = iter(output[split:])
    return tuple(next(chosen) if flag else next(kept) for flag in bits)


def demonstrate(layout, deaths, visible):
    """Construct counterexamples to treating the sorted death ranks as traversal ranks."""
    deaths, visible = validate(deaths), validate(visible)
    check(set(deaths) == layout.keys() and set(visible) <= layout.keys() and visible, "Bad visits")
    reference = tuple(sorted(layout, key=lambda i: (BLOCKERS.index(layout[i][0]), layout[i][2], layout[i][1])))
    check(reference == deaths, "Chronology differs from authored sort")
    complete = visible + tuple(sorted(set(deaths) - set(visible)))
    # These synthetic schedules illustrate non-uniqueness. None is a proposed game state.
    count = same = stock_matches = 0
    for flags in ((False,) * len(deaths), (True,) * len(deaths),
                  tuple(i % 2 == 0 for i in range(len(deaths)))):
        firsts = set()
        for first in deaths:
            output = (first,) + tuple(i for i in complete if i != first)
            order = invert_pass(output, flags)
            check(removal_order(order, layout, True) == deaths, "Adapted sort failed")
            ordinary = removal_order(order, layout, False)
            check(ordinary == tuple(i for k in BLOCKERS for i in order if layout[i][0] == k),
                  "Group order disagrees with visitation")
            tags = reuse_batch(order, flags)
            check(tags == tuple((i, 2) for i in output), "Batch permutation failed")
            firsts.add(tags[0][0])
            count += 1
            if first == visible[0]:
                check(tuple(i for i, _ in tags[:len(visible)]) == visible, "Missing visible reuse")
                same += 1
                stock_matches += int(ordinary == deaths)
        check(firsts == layout.keys(), "Missing first-slot alternatives")
    return dict(visible=len(visible), unobserved=len(deaths) - len(visible),
                fixed_schedules=3, constructive_cases=count, first_slot_alternatives_per_schedule=len(deaths),
                same_visible_order_cases=same, also_match_unsorted_death_order=stock_matches,
                first_target_slot=None, actual_active_order=None, actual_pass_count=None)


def audit(old, text, current, root, index, wells, xml, source):
    data = native(old, text, current)
    script = scripts(root, index, wells, xml, source)
    objects = placements(wells, WELLS)
    layout = {i: (o.unit_type, o.x, o.y) for i, o in enumerate(objects) if o.unit_type in BLOCKERS}
    _, build, _, initial, removed, ledger, checked = inspect((SOURCE, source), return_orders=True)
    check(build == 41810 and len(objects) == 165 and len(layout) == len(removed) == 54 and
          all(x % 1 == y % 1 == 0 for _, x, y in layout.values()) and
          {i: BLOCKERS.index(item[0]) for i, item in layout.items()} == initial, "Opening geometry")
    check(not possible_cuts(ledger), "Historical direct-order counterexample changed")
    result = demonstrate(layout, sorted(removed, key=removed.get), [item[3] for item in ledger])
    check(result["same_visible_order_cases"] == 3 and not result["also_match_unsorted_death_order"],
          "Source matches the unsorted route unexpectedly")
    return dict(static=data, script=script, source=SOURCE, checked_source_frames=checked,
                adapted_order=result, new_tracker_rows=0, new_current_sync_markers=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "text", "current", "root", "index", "wells", "xml", "source", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    receipt = audit(**args)
    with output.open("xb") as stream:
        stream.write((json.dumps(receipt, indent=2) + "\n").encode())
    print(receipt["adapted_order"])
