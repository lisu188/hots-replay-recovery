"""Verify the paired target and order writers and their comparison on pinned static inputs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, check, locate, structure, verify_code
from pool_unwind_98785 import load
from verify_dispatch_group_native import pinned

SITES = dict(decide=0x6d1b00, issue=0x6d1b6d, compare=0x6d1c21, update=0x6d1c4e,
             state=0x6d1cc8, shadow_active=0x6d1d9c, emit_issue=0x6d4385,
             emit_point=0x6d4789, emit_unit=0x6d4839, shadow_target=0x6d4866,
             retain=0x6d55f0, descriptor=0x202adb0, issue_point=0x202ae86,
             issue_unit=0x202aed3, equal_target=0x63dc60, square=0x63dd12,
             unit=0x63dd45, read_xy=0x63d600, pack_point=0x63d0d0, pack_unit=0x63cd00)
RADIUS_RVA = 0x2fac298


def verify_writers(code):
    def at(address, size):
        return code[address-TEXT_RVA:address-TEXT_RVA+size]

    def match(address, hex_string):
        data = bytes.fromhex(hex_string)
        check(at(address, len(data)) == data, f"Unexpected instruction at {address:#x}")

    def edge(address, target, opcode="e8"):
        match(address, opcode)
        off = address + len(bytes.fromhex(opcode))
        check(off + 4 + unpack_from("<i", at(off, 4))[0] == target, f"Bad edge at {address:#x}")

    # r12d = 0, r13d = 1. Wrapper +30 primary and +38 shadow.
    match(0x6d1981, "4533e4")
    match(0x6d1af2, "41bd01000000")
    match(0x6d1b00, "0fb643284184c5751aa8047416")
    match(0x6d1b23, "488b4b30443961580f8430010000")
    edge(0x6d1b31, 0x2031c20)
    match(0x6d1b48, "488b4338443960587531")
    edge(0x6d1b6d, 0x6d4250)
    edge(0x6d1bba, 0x6d57b0)
    match(0x6d1beb, "f64328047513488b4b304439615874c8")
    edge(0x6d1bfb, 0x2031c20)
    match(0x6d1c04, "488b4b30f641383074b5488b53384883c118")
    edge(0x6d1c16, RADIUS_RVA, "448b05")
    match(0x6d1c1d, "4883c218")
    edge(0x6d1c21, 0x63dc60)
    match(0x6d1c26, "84c07599")
    edge(0x6d1c4e, 0x6d46c0)
    edge(0x6d1c7f, 0x2031c20)
    edge(0x6d1c9d, 0x2031c20)
    match(0x6d1cae, "3ad87425")
    edge(0x6d1cc8, 0x6d4540)
    match(0x6d1d9c, "41ff5028")
    match(0x6d55ca, "410fb65028f6c204752c498b40308b48148bc1c1e803f6d0a801741ac1e913f6d1f6c101741080ca0441885028")
    # 27 uses the primary descriptor at +8 with the target at descriptor +10.
    match(0x6d4293, "488b06488b4830488b01488d6908")
    match(0x6d4331, "c740101b000300")
    edge(0x6d4385, 0x202adb0)
    match(0x202add5, "8b410c8942308b414889426c")
    match(0x202ae63, "0fb74f300fb6c1c0e804a801742d48c7423c01000000488d4f10")
    match(0x202ae9e, "c0e905f6c1017434c7423c02000000488d4f10")
    # 104 and 105 both use primary +18 and the primary +50 key.
    match(0x6d4707, "488b71300fb756380fb6c2c0e804a8010f8487000000")
    match(0x6d4733, "c7401068000300")
    match(0x6d4772, "488d4e18488b50308b4250488d542420894334c6433001")
    match(0x6d47c6, "c7401069000300")
    match(0x6d4820, "488b48308b4150894334c6433001488b07488b48304883c118")
    for addr in (0x6d4789, 0x202ae86):
        edge(addr, 0x63d0d0)
    for addr in (0x6d4839, 0x202aed3):
        edge(addr, 0x63cd00)
    for addr in (0x6d43a6, 0x6d484f):
        edge(addr, 0x13340e0)
    match(0x6d4854, "488b17488b4a38488b52304883c218488b01ff5030")
    # Both type bits must agree. Compare XY only on the point branch.
    edge(0x63dc94, 0x63ddd0, "0f85")
    edge(0x63dcaf, 0x63ddd0, "0f85")
    edge(0x63dcbd, 0x63dd45, "0f84")
    for addr in (0x63dccb, 0x63dcdb, 0x63dcfd, 0x63dd0d):
        edge(addr, 0x63d600)
    match(0x63dd12, "480fafff8b48042b4b048b002b034863d14863c8480fafc9480fafd24803ca483bcf488b7c24500f96c0")
    match(0x63ddd0, "32c0")


def verify(old, prior, latest, text):
    code = pinned(text, TEXT)
    images = ((old, OLD, 0), (prior, NEW, 0), (latest, LATEST, 0x3000))
    views = [structure(*x) for x in images]
    verify_code(code)
    verify_writers(code)
    a, b, c = views
    middle, current = locate(a, b, SITES), locate(a, c, SITES)
    check(locate(b, c, middle) == current, "Ambiguous producer location")
    context = None
    for path, pin, shift in images:
        view = load(path, pin)[2](RADIUS_RVA + shift - 32, 68)
        check(pinned(path, pin).count(view) == 1 and (context is None or view == context),
              "Different radius data neighborhood")
        context = view
    check(unpack_from("<i", context, 32)[0] == 256, "Radius changed")
    return dict(images=[v[2] for v in views], text98348=TEXT, data_context_sha256=sha256(context).hexdigest(),
                radius_rvas=[hex(RADIUS_RVA+x[2]) for x in images], radius=256, squared_cutoff=65536,
                sites={k:[hex(v[k]) for v in (SITES, middle, current)] for k in SITES},
                verified_instruction_builds=[98348], metadata_only=[98785, 98858],
                legacy_producer_verified=False, new_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "prior", "latest", "text", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = verify(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode())
    print(len(SITES), "sites checked")
