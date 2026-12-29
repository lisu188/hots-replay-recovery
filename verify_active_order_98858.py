"""Audit one 98348 unit traversal and the gameplay selector on pinned files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack, unpack_from

from active_order_98348 import MASK, advance, initialize, require, run_pass
from dispatch_layout_98785 import fingerprints, locate_unique
from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import Image, OLD_PE, pinned
from verify_dispatch_group_native import check as group_bindings
from verify_predecessor_origin import static as setup_branch
from verify_unit_retirement import MANAGER, TEXT_RVA, verify as retirement
from verify_unit_slot_pool import verify as pool

TABLE = 0x2994c60
TABLE_ANCHOR = "9b3bc554bb0a5fd0c55760bc2db39128fa595da550035d3886646678055f2579"


def literal_init(value):
    """32-bit shifts from the four multiply-high sequences."""
    top = value * 0x3521cfb3 >> 32
    first = value + 17 * (value * 0xae4c415d >> 37)
    second = value - 53 * ((((value - top) >> 1) + top) >> 5)
    third = value - 59 * (value * 0x22b63cbf >> 35)
    fourth = value - 61 * (value * 0x4325c53f >> 36)
    return value, ((first << 26) | (second << 18) | (third << 10) | (fourth << 2)) & MASK


def literal_step(state, data):
    """Independent byte-addressed calculation using the two addends of each branch."""
    total, positions = state
    a, b, c, d = positions.to_bytes(4, "big")
    a += -4 if a >= 4 else 184
    b += -12 if b >= 12 else 200
    c += -24 if c >= 24 else 212
    d += -28 if d >= 28 else 216
    x, y, z, w = (unpack_from("<I", data, j)[0] for j in (a, b, c, d))
    value = ((x * 2 + x // 2**31) ^ (y * 4 + y // 2**30) ^ (z * 8 + z // 2**29) ^ w)
    return (value + total) & MASK, a << 24 | b << 16 | c << 8 | d


def check_stream(data):
    table = unpack("<61I", data[:244])
    # Each reciprocal rounds up. The full unsigned input range cannot add 1/n to x/n.
    for n, shift, factor in ((47, 37, 0xae4c415d), (53, 38, 0x13521cfb3),
                             (59, 35, 0x22b63cbf), (61, 36, 0x4325c53f)):
        error = n * factor - (1 << shift)
        require(0 <= error * MASK < 1 << shift, "Reciprocal error")
    count = 0
    for start in [*range(64), *range(2**32 - 64, 2**32), 0xdeadbeef]:
        state = initialize(start)
        require(state == literal_init(start), "Initializer disagreement")
        slots = tuple(range(128))
        front, back = [], []
        for slot in slots:
            next_state = literal_step(state, data)
            require(next_state == advance(state, table), "Gameplay draw disagreement")
            state = next_state
            (front if state[0] & 1 else back).append(slot)
            count += 1
        require(run_pass(slots, initialize(start), table) == (tuple(front[::-1] + back), state),
                "List and independent simulation disagree")
    return count


# Half-open slices of the authenticated 98348 text, originally decoded in IDA.
WINDOWS = {
    (0x990a40, 0x990ae6): "2984575c5cce94dd56964ffbc5a087af8105a7f316fdaf67f6bc9ced1613fc02",
    (0x997b80, 0x997c71): "e33b2ded3c4b453005e864ef5f4df310106d17f2b1df843736d5ef21e5a25ea9",
    (0x9996d3, 0x9996db): "7ff2c00502c5bb2c947f6282b05cbda496fcd7b0aef7d547af538ea17bad77c8",
    (0x9997d2, 0x9997da): "2f653ce335d32b02f9c771aa365128cbf3a63da45cc11e5e19eb25e3ca9404c0",
    (0x999840, 0x999846): "9bc20912f7e54e4b9e7ef08200788955435ac09cee7407836d5688c9c089fd38",
    (0x99996e, 0x99998c): "e87ecdd6eeb8b3fb5ce1449772b96bf822a50d2a26b161806d9bb2b265d67848",
    (0x99a1cc, 0x99a208): "bc6a0811f2edf73b3e870f2fcb40460896a7ade0d8f9afb6c7ad9c20b03e75ef",
    (0x99a2d0, 0x99a495): "aef9407383860ff466033aa609c091a94a6e02ef8b373d1588cb8b0aa372757c",
    (0x99a495, 0x99a72b): "84d26ac9e34c1a0417d2aa37eaa4349b251bf4b3aaf69321f80a75d36c8f8630",
    (0xb623c0, 0xb623e7): "6d7eacfb57af1bb85a6eed9b80e56a126f2a180c42aff81ddd7e1e4ada1057b8",
    (0x1f1cf00, 0x1f1cfef): "7cd6b01df472a04aaa65ffdcc2da5ce1d6697ec5e6ab37c88e1304ae0e8e2bec",
    (0x20e1d30, 0x20e1d85): "ed687720cd067b3dc4354efe93431841eb403f530fdd4396f6830f0d4706f81e",
    (0xb623f0, 0xb62469): "673d4883bb60eca99a3bceb1250a20fd82012e69cf7a7f5f436eaf3a645355df",
    (0xb62480, 0xb624ed): "99ca8b26f377357092bd3eb2a954c4a7903f18c6b27235af3883ed7c45be80b5",
    (0xb624f0, 0xb62548): "2d5a399c4a487d0a03eb2eb4116cfab7ea754e2de8a14088cf9070e59305b5c1",
    (0x1f1d740, 0x1f1d7b6): "6d87a097bb13ebad327034a9ca4e50c6371382407bc40504918855eeb2aabf3f",
    (0x986e8a, 0x986e9f): "6121db7987c8b88790f8e7142533e4b3db4176554569ebca13f838ae6916480c",
    (0x9796b0, 0x9796dc): "26e056a9c58e1288bbe4e89c9206cc1ae369a5de4716365a3c8a5be06da2fc0e",
    (0x97a1c9, 0x97a1d9): "510a3d33db3a2f2ad02c657d529dee29e0fc6610bb852dcad270aeadf53f4ece",
    (0x978f85, 0x978f97): "4ad89411b4cc4d838375287ad862962cefaa38815a9e3216407f9b1df717d0ea",
    (0x992d04, 0x992d16): "43bbb3149d6c83d45b0eb0816b1601229f53401ec18bf9e7e06d379bab1bb137",
    (0x992da7, 0x992db9): "480f7bd0796c725d1b1c97f7ce544044eb2961fea74b73bd41a71561479e1734",
    (0x9b4143, 0x9b4155): "a422d237220b834d659ce574e1af200356b85c488ea565852ddc0907d1605865",
    (0xbb82ec, 0xbb82fe): "0027699692c1858648dcafe7a31b512215de2f1fef3a435af960f02ecc4eb951",
    (0x978f1f, 0x978f3b): "98d81eaa05c76012d04b0fe6843e74744ef1f6515e63b756205e120113d8dfdb",
    (0xd01167, 0xd01179): "bedde6d433ac305fdeca821c3f13566db2e3272a9e7eaa98dffe5dc81d850567",
    (0xd01cd0, 0xd01d00): "b4644b3bae8993962533593f7661053781a5df4b7087d602bc6c27a80294077a",
    (0xd02182, 0xd021af): "438f3a5f9b2a9e5bbcae3d96c2f2342e4860805f9e3b13eae312728954a93c3a",
    (0xd0123b, 0xd01243): "01bedf65acfb9001cef29a6b040579d283128054dfa268129b157c8d7ce277ad",
    (0xb62550, 0xb625b5): "1db38194abd9a239d90a3a03907eca30908364bb7b957cd03c6a0f9f955d1ddf",
    (0xd00f40, 0xd00fab): "0b34c1e92ef17b54fb3bf64dceca1c5b0e3a16172bcc958e912ac6ed67df61a5",
    (0xd008c0, 0xd00a24): "b5aa0cceaa221f00e2b6b5ad5222ea9d4fd4ff015938d0a4b48c8ae1b461dbb4",
    (0xd0121d, 0xd0123b): "53954420dc220e10f9126c7812e03e52acc435535635f7bf812dee46b1973f99",
    (0x97bca0, 0x97bcd3): "f2c7e412cf962e006999e18486c84045858583c4f2789c5ba39cfed35b33265a",
    (0x97c0c4, 0x97c0dd): "2910b819e9fcb267e577604e3b63e1960742495846c54532d25ee29914409857",
    (0x1f1d4a0, 0x1f1d4e8): "72c37c9ba5440fd079d6ea9a28d4f81059c73d36f5a561f8790fba3eee3c682c",
    (0x134b0d0, 0x134b358): "0d9db5e976e1445059fa4a4a489ebb6d88e7f2a830a0a5a7436b6adfc6403b5b",
    (0x645a90, 0x645b0c): "0b3b8befa85f077ed28327b3e6c595ff3d91a3b86113e26ef9017a087a0bd4db",
    (0x133dfa0, 0x133e00e): "26233db3937ab91e00f773729739c9406f83533aa00855e974faa08dfb02bb02",
    (0x2304dc, 0x230518): "80759fa915290a27581a3a9f66ff5e43a618eb0e90683a1968432f332489d8a7",
    (0xacd4a0, 0xacd4b5): "f2eca81d0bf6783a93502762bececf5ee4f9d64095f9a1630198db75b9ee8851",
    (0xcc6bf0, 0xcc6c03): "fb851b25616e6f7a298457dcdf8c762d9b8cdac0cc7ae3ea4d7bebd93255d10f",
    (0xe0c117, 0xe0c13f): "28feeef359e35a2ca1c7bf50eaeee0014335e362ddadb574b63842aaf30e98ab",
    (0xe0c272, 0xe0c2d5): "00e1037fe078ef2290a21a8b6fbba978ca4a945825f4ae6df797ac2a254764a7",
    (0xd00e04, 0xd00e41): "87edf35562eea2ed72a718279faa38fcfbb39bb12bad8363ae1a9951f703323b",
    (0x1fffdea, 0x1fffe0f): "d3a59041ed77b505a81080c133024ec006e8679f19fe2501282f177991e202b2",
    (0x9872ed, 0x9872fc): "69bdb1f0e28a09f541f55106b1e1ba159592293f5a0e3f87d438d7e0284bdd7c",
}
OTHER_STREAM_12 = (0x978f24, 0x978f8a, 0x992d09, 0x992dac, 0x9b4148, 0xbb82f1)
CALLS = {
    0x999976: 0x9926c0, 0x99a1e7: 0x99a2d0, 0x986e97: 0x99a2d0, 0x20e1d5b: 0x99a2d0,
    0x99a44a: 0xb623c0, 0x99a452: 0x1f1cf00, 0x99a473: 0x997b80, 0x99a490: 0x990a40,
    0xd00f9a: 0xd008c0, 0xd01174: 0x1f1d740, 0xd0123e: 0x97bca0, 0x97c0d8: 0x134b0d0,
    0x134b297: 0x1f1cf00, 0xd021aa: 0x9796b0, 0x97a1cd: 0x1f1cf00, 0x97a1d4: 0xb623f0,
    0xb62425: 0x1f1d740, 0xb62445: 0x1f1d740, 0xb624c3: 0x1f1d740, 0xb6252a: 0x1f1d740,
    0x978f36: 0x1f1d4a0, 0x1f1d4ba: 0x1f1cf00,
    0xd00e09: 0xd00f40, 0xd00e3c: 0xd01cd0, 0xe0c123: 0xcc6bf0, 0xe0c13a: 0xd00f40,
    0xe0c27e: 0xcc6bf0, 0xe0c2d0: 0xd01cd0, 0x134b167: 0x133dfa0, 0x134b184: 0x645a90,
    0x9872f2: 0xb62550, 0x2304ea: 0x200e0a0, 0x230508: 0x200e0a0,
    0x1fffded: 0xacd4a0, 0x1fffe00: 0xacd4b0,
    **{rva: 0xb623c0 for rva in OTHER_STREAM_12},
    **{rva + 8: 0x1f1cf00 for rva in OTHER_STREAM_12[1:]},
}
SITES = (0x990a40, 0x997b80, 0x999690, 0x9997d2, 0x999976, 0x99a1e7, 0x99a2d0,
         0x99a44a, 0x99a473, 0x99a490, 0x99a6fe, 0x986e97, 0x20e1d5b, 0xb623c0,
         0x1f1cf00, 0xb623f0, 0xd00f9a, 0xd0099c, 0xd01174, 0x97c0d8, 0x134b0d0,
         0xd021aa, 0x97a1cd, 0x645a90, 0x134b297, 0xe0c13a, 0xe0c2d0, 0x9872f2)


def check_code(text, old_image):
    def read(address, size):
        offset = address - TEXT_RVA
        return text[offset:offset + size]

    def opcode(site, data):
        expected = bytes.fromhex(data)
        require(read(site, len(expected)) == expected, f"Instruction at {site:#x}")

    def relative(site, data, dest):
        opcode(site, data)
        displacement = site + len(bytes.fromhex(data))
        target = displacement + 4 + unpack("<i", read(displacement, 4))[0]
        require(target == dest, f"Static reference at {site:#x}")

    for (a, b), identity in WINDOWS.items():
        require(sha256(read(a, b - a)).hexdigest() == identity, f"Static window at {a:#x}")
    for site, dest in CALLS.items():
        relative(site, "e8", dest)
    for site in (*OTHER_STREAM_12, 0x99a44a):
        opcode(site - 5, "b90c000000")
    relative(0x9997d2, "440fb705", MANAGER)
    relative(0x99a36c, "0fb705", MANAGER)
    opcode(0x999840, "0fb74314")
    opcode(0x99a3e3, "0fb74314")
    opcode(0x99a457, "a801743a")
    for start in (0x99a45b, 0x99a478):
        relative(start, "4c8d0d", MANAGER + 12)
        opcode(start + 7, "488bd3")
        relative(start + 10, "4c8d05", MANAGER)
        relative(start + 17, "488d0d", MANAGER)
    opcode(0x99a6dc, "498bde4d85f6")
    relative(0x99a6fe, "e9", 0x99a3e3)
    opcode(0x997b88, "4c3bc17417")
    opcode(0x990ab9, "4c3bc37419")
    relative(0x1f1cf1b, "4c8d3d", TABLE)
    relative(0xb623c7, "488d15", 0x37613d8)
    relative(0xb623d8, "488d05", 0x3761450)
    require(0x3761450 - 0x37613d8 == 15 * 8, "Stream banks")
    require(0xf0 + 0xe1a8 + 16 * 0xf28 == 0x1d518, "Setup state placement")
    opcode(0xd01167, "8b9518d501004d8d6518498bcc")
    opcode(0x134b236, "807c242002")
    opcode(0x134b241, "807c242600")
    opcode(0x134b294, "498bcc")
    for literal, address, name, index, jump, thunk, target in (
        (0x29a7e10, 0x2304dc, "GameSetSeed", 709, 0x1fffdea, 0xacd4a0, 0xb62480),
        (0x29a7e20, 0x2304fa, "GameSetSeedLocked", 710, 0x1fffdfc, 0xacd4b0, 0xb624f0),
    ):
        require(old_image.read(literal, len(name) + 1) == name.encode() + b"\0", "Hook name")
        relative(address, "488d15", literal)
        relative(address + 7, "488d0d", 0x4120b50 + index * 24)
        require(unpack("<I", read(0x200accc + 4 * index, 4))[0] == jump, "Hook entry")
        relative(thunk, "e9", target)


def verify(old, text_path, current):
    reference, body, latest = pinned(old, OLD_PE), pinned(text_path, TEXT), pinned(current, LATEST)
    old_image, latest_image = Image(reference), Image(latest)
    require(old_image.base == latest_image.base == 0x140000000, "Unexpected image base")
    retirement(old, text_path)
    pool(old, text_path)
    setup_branch(old, text_path)
    group_bindings(old, text_path)
    check_code(body, old_image)
    data = old_image.read(TABLE, 248)
    require(sha256(data).hexdigest() == TABLE_ANCHOR, "Decision table reference")
    require(locate_unique(reference, old_image, data, ".rdata") == TABLE, "Table source")
    current_table = locate_unique(latest, latest_image, data, ".rdata")
    require(current_table == 0x2997c60 and latest_image.read(current_table, 248) == data, "Current static table")
    translate = fingerprints(old, current, OLD_PE, LATEST)
    sites = {}
    for address in SITES:
        new, desc = translate(address)
        sites[hex(address)] = dict(candidate=hex(new), location=desc["location"])
    draws = check_stream(data)
    return dict(original=OLD_PE, text=TEXT, latest=LATEST, reference_windows=len(WINDOWS),
                direct_calls=len(CALLS), old_table=hex(TABLE), latest_table=hex(current_table),
                table_anchor=TABLE_ANCHOR, matching_anchor_bytes=len(data), table_words_used=61,
                forward_draw_comparisons=draws, setup_slot_end=hex(0x1d518 - 0xf0), stream=12,
                seed_setters={"GameSetSeed": 709, "GameSetSeedLocked": 710},
                other_immediate_selector_calls=list(map(hex, OTHER_STREAM_12)),
                unwind_candidates=sites, latest_instructions_verified=False,
                actual_draw_position=None, target_first_generation_two_tag=None)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "static_text", "latest", "report"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    result = verify(args.old, args.static_text, args.latest)
    with args.report.open("xb") as out:
        out.write((json.dumps(result, indent=2) + "\n").encode())
    print(result["reference_windows"], result["direct_calls"], result["forward_draw_comparisons"])
