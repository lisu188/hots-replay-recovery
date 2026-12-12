"""Bound the 98348 implicit-command reuse and manager branches without executing game code."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from struct import unpack_from

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, check, locate, structure
from implicit_command_path_98858 import inspect as inspect_producer, step
from pool_unwind_98785 import load
from verify_dispatch_group_native import pinned


SPANS = {
    0x6d405f: (0x6d4085, "01aead9213305b30d670e7050da7fa843d0b0752de0d5d39053dbf636fd16d24"),
    0x6d18b0: (0x6d1965, "3a60f362bc4c3acf818aedf19632eea05cd7a7a47cdc4f08a738bed5833599c4"),
    0x6d3d00: (0x6d3de9, "1177353855b7cafde309a9cb26c16b13d921b3fd8bbfc6b271afc8189f8db33e"),
    0x6d4116: (0x6d4126, "ac5105dbfcaac1dcf5507540d545688fe6d7a1b3a4db58a99a500ce84e90174f"),
    0x6d48b0: (0x6d4a1f, "41e16cee6801d1e43c3805dd686f42a23ca139096141aef1bf4775dbd71a2c2c"),
    0x6d4bc0: (0x6d4c57, "93d62b62fbf4450a8f5c66d34f241238d5dea35599a4aff9f874421382a23c6a"),
    0x6d4c60: (0x6d4ccd, "651e9f3e890eaf5caa6728d31b1d465dadd0c696f9c1c969476f0499366e979e"),
    0x6d5520: (0x6d561b, "5ba9b9e536e45266813efb3be48b49ac5faf3318e3822d1dea9985dbfb7ca189"),
    0x6d5620: (0x6d57a3, "a970fcebf9b7f5e706cbdbb386e635682bd9096769ad4c3208ca163494d8d085"),
    0x2031dd0: (0x2031e97, "592c0ca0ea80e1246e9f4acbc0c9b11de0ec9019f76fb01cb1cd52db82f2877e"),
    0x6d1d4b: (0x6d1d6c, "f3ed97e3cfa21534d6e9e709058967f03228e528b01bbfbbf449febcbff34330"),
}
SITES = dict(activate=0x6d18b0, create=0x6d3d00, cleanup=0x6d4116, replace=0x6d48b0,
             reuse_gate=0x6d4bc0, reset_target=0x6d4c60, finish=0x6d5520,
             reuse=0x6d5620, predicate=0x2031dd0, finish_gate=0x6d1d4b)
ORDINARY = 0x80108
REQUIRED = 0x80008
FIXED = 0x15c29fd


def validate(code):
    for start, (end, expected) in SPANS.items():
        check(sha256(code[start-TEXT_RVA:end-TEXT_RVA]).hexdigest() == expected,
              f"Wrong wrapper code at {start:#x}")
    check(unpack_from("<I", code, 0x202b5ed-TEXT_RVA)[0] == FIXED, "Changed comparison mask")
    return 0x6d56a6 + unpack_from("<i", code, 0x6d56a2-TEXT_RVA)[0]


def reuse_gate(d4, target):
    return bool(d4 and target & 0x30)


def compatible(left, right):
    """202B5EC only. A matching flag subset is necessary but insufficient for reuse."""
    return ((left ^ right) & FIXED) == 0


def replace(wrapper, primary, incoming, target):
    """Effects on the two flag fields at 6D48B0 after successful comparison."""
    check(compatible(primary, incoming), "Different fixed flags")
    check(target in (0x10, 0x20), "Expected point or unit")
    copy = 2 | 0x8000 | 0x800000
    flags = (primary & ~(copy | 0x600)) | (incoming & copy)
    return wrapper | (8 if target == 0x10 else 0), flags


def finish(wrapper, flags, accepted):
    """Direct flag writes on a successful 6D57B0 guard. Excludes callback side effects."""
    if wrapper & 1:
        return wrapper
    wrapper |= 2
    if accepted and not flags & REQUIRED:
        wrapper |= 4
    return wrapper


def closure():
    """Overapproximate the observed direct writes. Ignore control-flow ordering."""
    check(FIXED & REQUIRED == REQUIRED, "Missing class discriminator")
    reached = {0}
    pending = [0]
    while pending:
        state = pending.pop()
        # Set or clear bit 4, cleanup, post-reuse return 2, both predicate outcomes.
        new = {state | 16, state & ~16, state | 1, (state & ~2) | 16,
               finish(state, ORDINARY, True), finish(state, ORDINARY, False)}
        for mask in (16, 32):
            changed, flags = replace(state, ORDINARY, ORDINARY, mask)
            check(flags == ORDINARY, "Changed ordinary flags")
            new.add(changed)
        pending.extend(new - reached)
        reached.update(new)
    check(all(not state & 4 for state in reached), "Unexpected bypass")
    shapes = set()
    for w, active, primary, shadow in product(reached, (False, True), (16, 32), (0, 16, 32)):
        for equal in ([False, True] if primary == shadow else [False]):
            result = step(w, active, primary, shadow, equal)
            check(103 not in result, "State two on covered path")
            shapes.add(result)
    return sorted(reached), sorted(shapes)


def inspect(old, prior, latest, text):
    parent = inspect_producer(old, prior, latest, text)
    code = pinned(text, TEXT)
    mask_rva = validate(code)
    check(mask_rva == 0x2f36d2c, "Unexpected comparison configuration")
    immediate = unpack_from("<I", code, 0x6d56ac-TEXT_RVA)[0]
    check(immediate == 0xffffff17, "Unexpected selector")
    inputs = ((old, OLD, 0), (prior, NEW, 0), (latest, LATEST, 0x3000))
    a, b, c = [structure(*args) for args in inputs]
    middle, current = locate(a, b, SITES), locate(a, c, SITES)
    check(locate(b, c, middle) == current, "Ambiguous wrapper metadata")
    config = []
    for path, pin, shift in inputs:
        rva = mask_rva + shift
        view = load(path, pin)[2](rva-32, 68)
        check(pinned(path, pin).count(view) == 1, "Ambiguous data context")
        mask = unpack_from("<I", view, 32)[0]
        check(mask == 0xe9, "Different on-disk mask")
        config.append(dict(rva=hex(rva), on_disk=mask, context_sha256=sha256(view).hexdigest()))
    states, shapes = closure()
    return dict(images=parent["images"], text98348=TEXT, instruction_builds=[98348],
                metadata_and_data_only=[98785, 98858], spans=len(SPANS), config=config,
                sites={k:[hex(v[k]) for v in (SITES, middle, current)] for k in SITES},
                selector98348_if_unchanged=config[0]["on_disk"] & immediate,
                direct_write_closure=states, ordinary_shapes=shapes, all_writers_known=False,
                historical_creator_verified=False, promoted_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "prior", "latest", "text", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = inspect(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode())
    print(receipt["direct_write_closure"], receipt["ordinary_shapes"])
