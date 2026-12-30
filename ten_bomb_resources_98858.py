"""Bind only the known TEN fields to the historical-layout bomb variant, keeping the mod word unknown."""
from argparse import ArgumentParser
import json
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

from encoders import encode_details
from literal_inputs_98785 import check, digest, pinned
from migrate_replay import SemanticDecoder
from native_setup import compare_setup_with_official, decode_setup, encode_setup_values
from opening_birth_wire import target_protocol
from project_custom_details_98785 import encode, map_info, physical
from project_resource_setup_98785 import render, split_field
from setup_resource_crc import project
from well_resources_98785 import WELLS

MAP = (2242323, "5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e")
PARTS = (8594, "4e63e4e1ababb24c5d36a052102f2f383f23ba932c7c0d9bbe979afd23a850b7")
DETAILS = (1165, "dd0aeb285d8306d7f28c4630f9563c83a4bc7a9c04406ffd4fd1105debfe87bf")
INITIAL = b"s2ma\x00\x00EU" + bytes.fromhex(WELLS)
HANDLE = INITIAL[:8] + bytes.fromhex(MAP[1])
HERO_MAP = (2246996, "bff17b362c715c4fc406f125661083190e8d51b3335df27aaf8d30ea9aa1804e")
HERO_HANDLE = INITIAL[:8] + bytes.fromhex(HERO_MAP[1])
LOCUST_MAP = (2251375, "7550db3c8c88bf27a997228b561f3fdabe082c4889318f3d90186497793f25d0")
LOCUST_HANDLE = INITIAL[:8] + bytes.fromhex(LOCUST_MAP[1])
LATER = {"kael": (2257915, "ec016457d56343fbb7c760c6a2e7de21a8a92b48c3b03a7d7b5c672f127f1f01")}
LATER_HANDLES = {key: INITIAL[:8]+bytes.fromhex(pair[1]) for key, pair in LATER.items()}


def replace_handle(handles, handle=HANDLE):
    check(handle in (HANDLE, HERO_HANDLE, LOCUST_HANDLE, *LATER_HANDLES.values()), "Unknown target map")
    check(len(handles) == 5 and handles[-1] == INITIAL and handles.count(INITIAL) == 1 and
          all(h[:8] == INITIAL[:8] and len(h) == 40 for h in handles) and handle not in handles,
          "Unexpected source dependencies")
    return [*handles[:-1], handle]


def details_replacement(p, before, handle=HANDLE):
    fields = p.decode_replay_details(before)
    original = fields["m_cacheHandles"]
    handles = replace_handle(original, handle)
    expected = dict(fields, m_cacheHandles=handles)
    data = encode(expected, p)
    old, new = physical(before), physical(data)
    check(old[10] == original and new == {**old, 10: handles} and encode(fields, p) == before
          and p.decode_replay_details(data) == p.decode_replay_details(encode_details(expected, p)) == expected
          and data.count(handle) == 1 and data.replace(handle, INITIAL) == before, "Details mutation")
    return data, handles


def setup_replacement(p, previous, handles, map_word, handle=HANDLE):
    """Use synthetic probes inside the two codecs only. Never return an instantiated setup."""
    original = render(previous, 0)
    native = decode_setup(original)
    compare_setup_with_official(native, p.decode_replay_initdata(original), p.typeinfos)
    named = SemanticDecoder(original, p.typeinfos).instance(p.replay_initdata_typeid)
    desc = named["m_syncLobbyState"]["m_gameDescription"]
    check(desc["m_mapFileSyncChecksum"] == map_word and desc["m_modFileSyncChecksum"] == 0 and
          replace_handle(desc["m_cacheHandles"], handle) == handles, "Wrong parent setup")
    def encode_target(word):
        return project(p, named, native.value, handles, map_word, word)
    parts = split_field(encode_target)
    check(parts["positions_lsb_first"] == previous["positions_lsb_first"] and
          parts["boundary"] == previous["boundary"], "Unresolved field changed")
    words = [0, 0xffffffff, 0x81234678] + [1 << i for i in range(32)]
    for probe in words:
        before, after = render(previous, probe), render(parts, probe)
        check(after == encode_target(probe) and len(after) == len(before) == 4222, "Fragment mismatch")
        src = p.decode_replay_initdata(before)
        fields = src["m_syncLobbyState"]["m_gameDescription"]
        check(fields["m_modFileSyncChecksum"] == probe and fields["m_mapFileSyncChecksum"] == map_word and
              replace_handle(fields["m_cacheHandles"], handle) == handles, "Probe mismatch")
        fields["m_cacheHandles"] = handles
        check(p.decode_replay_initdata(after) == src and encode_setup_values(decode_setup(after).value) == after,
              "Unrelated setup change")
        check(after.count(handle) == 1 and after.replace(handle, INITIAL) == before,
              "Other physical setup differences")
    data = (json.dumps(parts, sort_keys=True, separators=(",", ":"))+"\n").encode()
    return data, len(words)


def bind(parent, package, original, output, hero_map=False, locust_map=False, variant=None):
    check(sum((bool(hero_map), bool(locust_map), variant is not None)) <= 1 and
          (variant is None or variant in LATER), "Choose one known variant")
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    pinned(parent, 2240899, WELLS)
    target, handle = (HERO_MAP, HERO_HANDLE) if hero_map else (MAP, HANDLE)
    if locust_map:
        target, handle = LOCUST_MAP, LOCUST_HANDLE
    if variant is not None:
        target, handle = LATER[variant], LATER_HANDLES[variant]
    pinned(package, *target)
    files, deps = map_info(parent)
    check((files, deps) == map_info(package) and digest(files["DocumentHeader"]) ==
          "dfa71d76f83f2562c7b5cd80f3875eb4107e26fa52a4ef0be1b7b4e45536524b", "Changed layout")
    map_word, = unpack_from("<I", files["DocumentHeader"], 28)
    p = target_protocol()
    new, handles = details_replacement(p, pinned(original/"details.private.bin", *DETAILS), handle)
    parts, samples = setup_replacement(p, json.loads(pinned(original/"setup-parts.private.json", *PARTS)),
                                       handles, map_word, handle)
    entries = {"details.private.bin": new, "setup-parts.private.json": parts}
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"resources"
        stage.mkdir()
        for name, data in entries.items():
            (stage/name).write_bytes(data)
        check(not output.exists() and not output.is_symlink(), "Output appeared")
        stage.rename(output)
    kind = "ten-two-hero-resources-v1" if hero_map else "ten-bomb-resources-v1"
    if locust_map:
        kind = "ten-locust-resources-v1"
    if variant is not None:
        kind = "ten-"+variant+"-resources-v1"
    return dict(format=kind, source_map=WELLS, map_sha256=target[1], build=98858,
                map_file_word=hex(map_word), handles=len(handles), changed_handle_index=4,
                wire_samples=samples, unresolved_mod_bits=32, mod_checksum=None,
                files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in entries.items()},
                setup_complete=False, native_playback_verified=False, target_sync_values=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "package", "original", "output"):
        cli.add_argument(name, type=Path)
    variants = cli.add_mutually_exclusive_group()
    variants.add_argument("--hero-map", action="store_true", help="Bind the subsequent Sonya and Anubarak map")
    variants.add_argument("--locust-map", action="store_true", help="Bind the subsequent Abathur locust map")
    variants.add_argument("--variant", choices=LATER, help="Bind an audited later TEN map")
    print(json.dumps(bind(**vars(cli.parse_args())), indent=2, sort_keys=True))
