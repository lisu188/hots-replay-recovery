"""Verify current resource fields and split a TEN setup template around its missing mod checksum."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from declared_map_checksum import header
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from setup_resource_crc import project, template


ROOT = "3df8639047d04a9cdb8b3afdae20a3d8"
R8 = "4f2435e8cd678aeac16c0b1403cfdf67ab8e513b04f0f93e22d504c187bbaf19"
MAPS = {"0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35": 2206738,
        "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2": 2208125}
DETAILS = {"0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35":
           "cd70b8bee8a2051fb54e98a834399ca320d8c314644c91586e3137a68b57cac8",
           "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2":
           "986da3dff053393846276d88ae75ec60986e678320de4e51cc4bb1984ca1d074"}
CONTROLS = {
    "15a6c8289223469540e2dc87ad7bffdb63fff4ab3c7e775f88fea6b7e20d745c": 743279,
    "1cd9a1f8fc4d0186d7a82329c55e7d45670868fde78c01d6ea6b4b399f47693c": 934020,
    "373c6f94fcb443fb856104480db6cbb0c4805e122ea046f238ff289681f3204e": 799013,
    "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436": 1454835,
    "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288": 1148070,
    "7e4a58a27a7b365f369a841cd3609761483c4b9294319cfabb86dd566906f736": 1596557,
    "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1": 971815,
    "fcc27fd12e3bd59d18a87551dd0dee27b002ffbebf17d58edb0c64bdcb27ab59": 1986358,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def split_field(encode):
    zero = encode(0)
    bits = []
    for bit in range(32):
        trial = encode(1 << bit)
        changed = [(i, a ^ b) for i, (a, b) in enumerate(zip(zero, trial, strict=True)) if a != b]
        require(len(changed) == 1 and changed[0][1].bit_count() == 1, "Field bit escaped its wire position")
        i, flag = changed[0]
        require(not zero[i] & flag, "Algebraic zero has set field bit")
        bits.append(i * 8 + flag.bit_length() - 1)
    require(len(set(bits)) == 32 and max(bits) - min(bits) == 31, "Incomplete mod checksum range")
    first, last = min(bits) // 8, max(bits) // 8 + 1
    return dict(prefix=zero[:first].hex(), boundary=zero[first:last].hex(), suffix=zero[last:].hex(),
                positions_lsb_first=[bit - first * 8 for bit in bits])


def render(parts, word):
    require(type(word) is int and 0 <= word < 2**32, "Mod checksum must be uint32")
    center = bytearray.fromhex(parts["boundary"])
    for bit, where in enumerate(parts["positions_lsb_first"]):
        if word & (1 << bit):
            index, shift = divmod(where, 8)
            center[index] |= 1 << shift
    return bytes.fromhex(parts["prefix"]) + center + bytes.fromhex(parts["suffix"])


def stock_maps(replays, cache):
    p = target_protocol()
    seen = set()
    controls = []
    for path in replays:
        blob = path.read_bytes()
        key = digest(blob)
        require(CONTROLS.get(key) == len(blob) and key not in seen, "Unexpected or repeated control")
        seen.add(key)
        with closing(MPQArchive(path)) as arc:
            h = p.decode_replay_header(arc.header["user_data_header"]["content"])
            require(h["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong native content root")
            physical = read_member(arc, "replay.initData")
        profile, named, values, fields = template(path, key, 98785)
        desc = named["m_syncLobbyState"]["m_gameDescription"]
        refs = desc["m_cacheHandles"]
        require(refs[-1][:8] == b"s2ma\x00\x00EU" and len(refs[-1]) == 40, "Unexpected depot region or type")
        resource = refs[-1][8:].hex()
        data, _ = header(cache / resource[:2] / resource[2:4] / (resource + ".s2ma"), resource)
        word, adjacent = unpack_from("<II", data, 28)
        require(word == desc["m_mapFileSyncChecksum"] and adjacent != word, "Declared map word mismatch")
        rebuilt = project(profile, named, values, refs, word, desc["m_modFileSyncChecksum"])
        require(fields["canonical_bytes_equal_recorded"] and rebuilt == physical, "Native setup differs from file")
        controls.append(dict(replay=key, package=resource, map_word=word, setup_bytes=len(physical)))
    require(seen == CONTROLS.keys(), "Missing genuine 98785 control")
    return sorted(controls, key=lambda x: x["replay"])


def generate(r8, details, package, cache, replays, output):
    controls = stock_maps(replays, cache)
    raw_map = package.read_bytes()
    map_sha = digest(raw_map)
    require(MAPS.get(map_sha) == len(raw_map), "Unverified custom map")
    declared, _ = header(package, map_sha)
    require(digest(declared) == "dfa71d76f83f2562c7b5cd80f3875eb4107e26fa52a4ef0be1b7b4e45536524b",
            "Custom map declaration differs from historical Dragon Shire")
    map_word = unpack_from("<I", declared, 28)[0]
    profile, named, values, baseline = template(r8, R8, 98285)
    require(baseline["canonical_bytes_equal_recorded"], "R8 template has unpreserved wire data")
    desc = named["m_syncLobbyState"]["m_gameDescription"]
    details_raw = details.read_bytes()
    require(len(details_raw) == 1165 and digest(details_raw) == DETAILS[map_sha],
            "Details do not match the reviewed TEN projection for this map")
    projected = profile.decode_replay_details(details_raw)
    refs = projected["m_cacheHandles"]
    expected = [*desc["m_cacheHandles"][:4], b"s2ma\x00\x00EU" + bytes.fromhex(map_sha)]
    require(len(desc["m_cacheHandles"]) == 6 and refs == expected, "Projected details dependency mismatch")
    for ref, name in zip(refs[:4], ("Core", "Teams10", "Heroes", "HeroesData"), strict=True):
        key = ref[8:].hex()
        data = (cache / key[:2] / key[2:4] / (key + ".s2ma")).read_bytes()
        require(ref[:8] == b"s2ma\x00\x00EU" and digest(data) == key and
                data == f"Standard Data: {name}.StormMod".encode(), "Nonstandard shared dependency")
    def encode(word):
        return project(profile, named, values, refs, map_word, word)
    parts = split_field(encode)
    for word in (0, 0x1059a3e6, 0xfedcb830, 0xffffffff):
        require(render(parts, word) == encode(word), "Known fragments disagree with complete serializers")
    serialized = (json.dumps(parts, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if output:
        with output.open("xb") as file:
            file.write(serialized)
    return dict(target=98785, package=map_sha, details_sha256=digest(details_raw), r8=R8, controls=controls,
                distinct_native_packages=len({r["package"] for r in controls}), map_checksum=map_word,
                header_offset=28, dependencies=len(refs), template_bytes=len(render(parts, 0)),
                mod_field_first_bit=len(parts["prefix"]) * 4 + min(parts["positions_lsb_first"]),
                unresolved_mod_bits=32, fragments_sha256=digest(serialized),
                remaining_template_fields_inherited_from_partial_r8=True, converted_setup_resolved=False,
                custom_runtime_validation=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("r8", "details", "package", "cache"):
        cli.add_argument(name, type=Path)
    cli.add_argument("replays", type=Path, nargs=8)
    cli.add_argument("--output", type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
