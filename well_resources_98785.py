"""Rebind replay resource members to the attackable-wells map and compare both setup templates."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from first_sync_constraints_98785 import rank
from literal_inputs_98785 import check, pinned
from native_setup import decode_setup, encode_setup_values
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render
from rebind_talent_maps_98785 import generate
from setup_resource_crc import setup_crc


BLAST = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
WELLS = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
BLAST_DETAILS = "4557dfa4ca9d3c84daf3e52246f1ad1f21df44866313626d77653897dfdc2292"
BLAST_PARTS = "dfd2cfd33f52cb4c74ec9df6aa6cddc40acae7f1cffda29383d7870f8c7a4154"


def compare(prior, revised):
    p = target_protocol()
    before_details = pinned(prior / "details.private.bin", 1165, BLAST_DETAILS)
    after_details = (revised / "details.private.bin").read_bytes()
    old_handle = b"s2ma\x00\x00EU" + bytes.fromhex(BLAST)
    new_handle = old_handle[:8] + bytes.fromhex(WELLS)
    check(before_details.count(old_handle) == 1 and before_details.replace(old_handle, new_handle) == after_details,
          "Unexpected physical details change")
    old = json.loads(pinned(prior / "setup-parts.private.json", 8594, BLAST_PARTS))
    new = json.loads((revised / "setup-parts.private.json").read_bytes())
    check(old["positions_lsb_first"] == new["positions_lsb_first"], "Mod word moved")
    words = [0, *[1 << i for i in range(32)], 0xffffffff, 0x81234678]
    crc_pairs = []
    for word in words:
        before, after = render(old, word), render(new, word)
        expected = deepcopy(p.decode_replay_initdata(before))
        desc = expected["m_syncLobbyState"]["m_gameDescription"]
        refs = desc["m_cacheHandles"]
        check(len(refs) == 5 and refs[-1] == old_handle and desc["m_modFileSyncChecksum"] == word,
              "Unexpected parent resource stack")
        refs[-1] = new_handle
        check(p.decode_replay_initdata(after) == expected and encode_setup_values(decode_setup(after).value) == after,
              "Unexpected well setup fields or wire form")
        crc_pairs.append((setup_crc(before), setup_crc(after)))
    old_zero, new_zero = crc_pairs[0]
    delta = old_zero ^ new_zero
    columns = [new_zero ^ after for _, after in crc_pairs[1:33]]
    check(all(a ^ b == delta for a, b in crc_pairs) and rank(columns) == 32, "Inconsistent CRC dependence")
    return dict(setup_bytes=len(render(new, 0)), parameter_samples=len(words),
                cache_crc_xor_for_equal_mod_words=hex(delta),
                target_cache_crc32_mod_word_rank=rank(columns),
                target_fold16_mod_word_rank=rank([(c >> 16) ^ (c & 65535) for c in columns]),
                unresolved_mod_bits=32)


def run(r8, cocktail, cocktail_parts, predecessor_details, blast_resources, package, receipt, output):
    pinned(package, 2240899, WELLS)
    identity = json.loads(receipt.read_bytes())
    check(identity["parent_sha256"] == BLAST and identity["candidate_sha256"] == WELLS, "Wrong map transition")
    check(not output.exists(), "Use a fresh destination")
    with TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp) / "projection"
        projection = generate(r8, cocktail, predecessor_details, cocktail_parts, package, receipt, staging)
        verification = compare(blast_resources, staging)
        staging.rename(output)
    return dict(map_sha256=WELLS, parent_map_sha256=BLAST, details_sha256=projection["details_sha256"],
                setup_fragments_sha256=projection["known_setup_parts_sha256"],
                map_checksum=projection["map_checksum"], handle_count=projection["dependencies"],
                source_template_build=projection["source_template_build"], **verification,
                verified_target_sync_records=0, playback_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("r8", "cocktail", "cocktail_parts", "predecessor_details", "blast_resources", "package", "receipt", "output"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(run(**vars(cli.parse_args())), indent=2))
