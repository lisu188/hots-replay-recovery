"""Bind replay listener objects separately from the local producer. Static files only."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, check, locate, structure
from implicit_wrapper_lifecycle_98858 import inspect as inspect_producer
from pool_unwind_98785 import load
from verify_dispatch_group_native import pinned


SPANS = {
    0xb68350: (0xb683d2, "3afb0c7a3bcd8e5c990297e64d6763a819901898d0b6e996a15738322811f2c8"),
    0x63cd00: (0x63cdc9, "17f4d3ee43f87923ad4f8e05c900c4d6e04eaa0afb22795aa67a9d03c085ab72"),
    0x63dfa0: (0x63e180, "12e4f2dfdf595f4abe9dbe3602fe2b276d2c48568f1f5e30adbbce20469d36a2"),
    0x97a720: (0x97a911, "7585c904d9d620f886a85d6107c922fdb8c45f5b5fe17e67a0094a8917dfe892"),
    0x9d1a50: (0x9d1c60, "82016b7d1da2b4936e243563209ce5f3a0fe3c7def7ea596db37f1a36518d271"),
    0x9d1df0: (0x9d1e00, "9c43d82772dea4eda94e73be4e2b91b20ebee57848eaa918677ba7cabce41d0a"),
    0xb5fcd0: (0xb5feb4, "08f6b6f699b90b1fdeb06ffc23872750eb91bb4b6a1bb739dff37e0c7b834235"),
    0xb60920: (0xb60a7f, "9c212b4a5430e79283f2d28214d6ef853757535d1f363e42a6c984490134c32b"),
    0xb60a80: (0xb60b2b, "8e98b3636f2cfbb4e52fa00c39f6607ab0bc2d636b16561a37210701d4c913a0"),
    0xb60b30: (0xb60bf7, "cfbe715d98d6093a726212ca70db27df2eb302846047fb56044a100b0a70f18a"),
    0xb60c00: (0xb60c89, "78db7ff7067afdb1c8790edd4c8352b2de72c848c419b6ca6b9227a35ea655f4"),
    0xb67890: (0xb67d0c, "de9c258885be77e67e5f0dcecc533f65fba9ce43e2eb7fa1defbfb535f870855"),
    0xb67ef0: (0xb68114, "8a37d676d0b34fc4aed79c6a16d8c0de494be9708acd2c9a47ed0cc2eeb1c552"),
    0xbf5850: (0xbf589d, "c3208ddd39e46e54ad774c88a418ede632d0b03bd2e248cec8ec9dfbc903c202"),
    0xbf58a0: (0xbf5a21, "1b013217d711b335db888baafaa8a636994e202238080a75e13897efcb7ace9d"),
    0xbf5a30: (0xbf5bc1, "9df01db52368b3df789b962ffb3f84d9757d6f08bcf54abe5403ce7f5da1020b"),
    0xbf5bd0: (0xbf5c52, "5e1f291d3a541984958e1bfc31560b8cf95394e0af89152950965cf29cff56a1"),
    0xbf5c60: (0xbf5d1d, "9c798d873ecbff1ddeab3f83956e1d0324a19f24c86e1acad9f0b5ab47611e04"),
    0xbf5d50: (0xbf5d6b, "b632da102e623ad5bec0107e53f1198d8c28be650c0959dac932dd22fba797d5"),
    0xbf5d70: (0xbf5dfc, "88d63f244015d0c5fe163f4fa5a3e471d70c189494f5da87d00657d22282cfbb"),
    0xbf5e00: (0xbf5e74, "87e7f101b9f56bb6c5b8357e1602b6629ec66e658f2de990a5137590d03ef8b3"),
    0xbf5e90: (0xbf61f1, "4ef7d18c04086a30ccef3293783fc2a482ddff25628359d186afdffab77a27e7"),
    0xbf64b0: (0xbf65ff, "bbfae03a534d2b35eaf7dcec04d909e0b36dddd655480bf41fabf23a02989600"),
    0x202a7e0: (0x202aaec, "7555a0df4878d19fa52f900f42728f41afa361f12e0eb674829e60df689bc5aa"),
    0x202afb0: (0x202b56b, "8b8fd338048709db0e4ea2e59eb8f1fbb782d17ed35b1e7b048cf774259d6704"),
    0x2031590: (0x20315ca, "69e4f35e98065652bdb12c5ed08cd0a5937e56f1336f5812db7bcfb82a3a6e80"),
    0x2031620: (0x2031637, "bfc94dd4a37ac8b606744cc8d14228e50ba8c80e71cda0678260f19f7fcac53c"),
    0x2031640: (0x2031736, "88198eab6d8b2dd74ce61d71f44d566913edc64c92ee7d28f4d5ee20a7f13f35"),
}
SITES = dict(issue=0xb60920, access=0x9d1df0, users=0xb67ef0, init=0xb68350, setup=0xb67890, construct=0x9d1a50,
             allocate=0xbf5c60, compact=0xbf58a0, setter=0xbf5850, update=0xbf5e90,
             act=0xbf5bd0, dispatch=0xbf5a30, inspect_command=0xbf64b0, base_set=0x2031620,
             descriptor=0x2031900, constructor=0x2031590, assign=0x20320c0, key_lookup=0x2031bf0, create=0x2031640,
             close=0xb60c00, point=0xb60a80, unit=0xb60b30, gate=0x202afb0, decode=0x202a7e0, write_unit=0x63cd00,
             set_ref=0xbf5d70, read_ref=0xbf5d50, release=0xbf5e00, unit_read=0x63dfa0,
             point_read=0xb5fcd0, submit=0x97a720, predicate=0x2031dd0)
MANAGER = 0x26aa1b8
COMMAND = 0x26edd30
SLOTS = {
    MANAGER: {0x10:"compact", 0x38:"allocate"},
    COMMAND: {0x08:"descriptor", 0x10:"read_ref", 0x18:"set_ref", 0x20:"inspect_command",
              0x28:"setter", 0x30:"update", 0x38:"release"},
}


def validate(code):
    for start, (end, expected) in SPANS.items():
        check(sha256(code[start-TEXT_RVA:end-TEXT_RVA]).hexdigest() == expected,
              f"Changed listener span {start:#x}")

    def relative(end):
        return end + unpack_from("<i", code, end-4-TEXT_RVA)[0]

    check(relative(0x9d1e00) == SITES["users"], "Wrong user resolver")
    check(relative(0xb683b0) == relative(0xb67f09) == 0x3761510 and
          relative(0xb683cd) == relative(0xb67f17) == 0x3761514, "Wrong table storage")
    check(relative(0x9d1a6d) == MANAGER and relative(0xbf5cab) == COMMAND, "Wrong class")
    calls = {
        "init_table": (0xb68366, "setup"), "new": (0xb67a24, "construct"),
        "reuse": (0xb67c1d, "construct"), "base": (0xbf5c9b, "constructor"),
        "gate": (0xb6092f, "gate"), "decode": (0xb60980, "decode"),
        "user": (0xb609c5, "access"), "issue": (0xb609d4, "create"),
        "point": (0xb60aab, "point_read"), "unit": (0xb60b77, "unit_read"),
        "order_unit": (0x202a8f5, "unit_read"),
        "point_user": (0xb60ac8, "access"), "unit_user": (0xb60b94, "access"),
        "close_user": (0xb60c11, "access"), "point_find": (0xb60ae5, "key_lookup"),
        "unit_find": (0xb60bb1, "key_lookup"), "close_find": (0xb60c37, "key_lookup"),
        "set": (0xbf5859, "base_set"), "on_activate": (0xbf587d, "act"),
        "on_target": (0xbf5eae, "assign"), "on_update": (0xbf5f28, "act"),
        "start": (0xbf5c3c, "dispatch"), "repeat": (0xbf61d1, "dispatch"),
        "submit": (0xbf5a81, "submit"), "continue": (0xbf5b3a, "predicate"),
    }
    for label, (site, name) in calls.items():
        check(code[site-TEXT_RVA] == 0xe8 and relative(site+5) == SITES[name], label)
    # Both 16-way manager reads use the same per-index call destinations.
    def readers(table):
        entries = unpack_from("<16I", code, table-TEXT_RVA)
        check(all(code[a-TEXT_RVA+4] == 0xe8 if table==0xb67ccc else
                  code[a-TEXT_RVA+5] == 0xe8 for a in entries), "Changed reader call")
        return [relative(a+(9 if table==0xb67ccc else 10)) for a in entries]
    destinations = readers(0xb67ccc)
    check(readers(0xb680d4) == destinations and len(set(destinations))==16, "User table mismatch")
    return len(calls)


def state_write(active, marked, new, valid, keep):
    """Direct BF5850 writes. Assume stable callbacks. Return active, marked, dispatch count."""
    if active == new:
        return active, marked, 0
    if not new or not valid:
        return bool(new), True, 0
    # BF5A30 dispatches before checking 2031DD0. A failed check sends +28(0).
    return bool(keep), marked or not keep, 1


def manager(active, state, valid=True, keep=True):
    """B60C00 on a found command, before any subsequent events. None denotes removal."""
    check(state in (0, 1, 2, 3), "Expected a two-bit state")
    marked = False
    dispatched = 0
    for value in ((False,), (True,False), (True,), ())[state]:
        active, marked, count = state_write(active, marked, value, valid, keep)
        dispatched += count
    return (None if marked else active), dispatched


def issue(active, installs):
    """Accepted ordinary descriptor, no other-unit change, valid and retained after dispatch."""
    check(active or installs, "New ordinary command requires a successful installation")
    marked = False
    count = 0
    if active and installs:
        active, marked, _ = state_write(True, marked, False, True, True)
        active, marked, count = state_write(active, marked, True, True, True)
    active, marked, final = state_write(active, marked, True, True, True)
    return (None if marked else active), count + final


def inspect(old, prior, latest, text):
    parent = inspect_producer(old, prior, latest, text)
    calls = validate(pinned(text, TEXT))
    inputs = ((old, OLD, 0), (prior, NEW, 0), (latest, LATEST, 0x3000))
    a, b, c = [structure(*args) for args in inputs]
    # The point reader does not have a unique matching unwind neighborhood.
    mapped = {k:v for k,v in SITES.items() if k != "point_read"}
    middle, current = locate(a, b, mapped), locate(a, c, mapped)
    check(locate(b, c, middle) == current, "Ambiguous function map")
    tables = []
    for (path, pin, shift), sites in zip(inputs, (SITES, middle, current), strict=True):
        image = pinned(path, pin)
        opt = unpack_from("<I", image, 60)[0] + 24
        base = unpack_from("<Q", image, opt+24)[0]
        read = load(path, pin)[2]
        for table, offsets in SLOTS.items():
            for offset, name in offsets.items():
                target = unpack_from("<Q", read(table+shift+offset,8))[0]-base
                check(target == sites[name], "Unexpected vtable slot " + name)
        tables.append(dict(manager=hex(MANAGER+shift), command=hex(COMMAND+shift)))
    return dict(images=parent["images"], text98348=TEXT, instruction_builds=[98348],
                metadata_only=[98785,98858], spans=len(SPANS), direct_calls=calls,
                matching_user_reader_slots=16, tables=tables, slot_roles=SLOTS,
                sites={k:[hex(v[k]) for v in (SITES, middle, current)] for k in mapped},
                unmapped={"point_read":hex(SITES["point_read"])},
                ordinary_state_matrix={str(active):[manager(active, state) for state in range(4)]
                                       for active in (False, True)},
                ordinary_issue_matrix={str(active):[issue(active, install) for install in (False, True)
                                                    if active or install] for active in (False, True)},
                callbacks_reconstructed=False, runtime_admission_verified=False,
                historical_manager_verified=False, promoted_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "prior", "latest", "text", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = inspect(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode())
    print(receipt["tables"], receipt["direct_calls"])
