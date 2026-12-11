"""Compare stock EU resource words across builds and test the custom map's resource stack."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from first_sync_constraints_98785 import rank
from mod_word_98785 import CONTROLS, EXTRA, sample, scan
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED
from native_resource_checksums import map_word, mod_checksum, verify as verify_98348
from opening_birth_wire import target_protocol
from well_resources_98785 import WELLS


OLD = {k:(CONTROLS | EXTRA)[k] for k in (
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093",
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734",
    "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436",
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa",
    "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288",
    "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1")}
NEW = {**EXPECTED, "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892":1246978}
ROOTS = {98785:"3df8639047d04a9cdb8b3afdae20a3d8", 98858:"38e51a5494abb1b49d61d36343cf9ec3"}
DETAILS = "dd0aeb285d8306d7f28c4630f9563c83a4bc7a9c04406ffd4fd1105debfe87bf"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def compare(prior_pe, prior_text, wells, details, recordings):
    verified = verify_98348(prior_pe, prior_text)
    require(sha256(wells.read_bytes()).hexdigest() == WELLS, "Unexpected custom package")
    raw = details.read_bytes()
    require(sha256(raw).hexdigest() == DETAILS, "Wrong details projection")
    custom = tuple(target_protocol().decode_replay_details(raw)["m_cacheHandles"])
    eu = b"s2ma\0\0EU"
    require(len(custom) == 5 and custom[-1] == eu + bytes.fromhex(WELLS), "Wrong custom stack")
    with closing(MPQArchive(wells)) as archive:
        header = read_member(archive, "DocumentHeader")
        require(unpack_from("<I", header, 44)[0] == 1 and header[48:].split(b"\0", 1)[0] ==
                b"bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod",
                "Unexpected custom map dependency")
    sizes = OLD | NEW
    inputs = {sha256(path.read_bytes()).hexdigest():path for path in recordings}
    require(len(recordings) == len(inputs) and inputs.keys() == sizes.keys(), "Wrong physical cohort")
    rows = []
    counts = Counter()
    for key, path in sorted(inputs.items()):
        build = 98785 if key in OLD else 98858
        require(path.stat().st_size == sizes[key], "Wrong recording length")
        row = sample(path, key, build)
        require(row["root"] == ROOTS[build] and all(h[:8] == eu and len(h) == 40 for h in row["refs"]),
                "Unexpected build root or depot region")
        rows.append(row)
        if build == 98858:
            with closing(MPQArchive(path)) as arc:
                names = read_member(arc, "(listfile)").decode("ascii").splitlines()
                require(len(set(names)) == len(names) == 12 and "replay.sync.history" in names, "Unexpected directory")
                for name in names:
                    value = read_member(arc, name)
                    tried, hits, _ = scan(value, row["mod"])
                    counts["members"] += 1
                    counts["candidate_count72_windows"] += tried
                    counts["checksum_hits"] += hits
                    if name == "replay.sync.history":
                        counts["history_bytes"] += len(value)
    groups = []
    for refs, declared in sorted({(r["refs"],r["map"]) for r in rows}):
        subset = [r for r in rows if (r["refs"],r["map"]) == (refs,declared)]
        title, = {r["title"] for r in subset} & {"Dragon Shire","Infernal Shrines"}
        words = {}
        keys = {}
        for build in ROOTS:
            group = [r for r in subset if r["build"] == build]
            (word,) = {r["mod"] for r in group}
            words[build] = word
            keys[build] = sorted(r["key"] for r in group)
        groups.append(dict(map=title, ordered_handles=[x.hex() for x in refs], map_word=hex(declared),
                           mod_words={b:hex(w) for b,w in words.items()}, xor=hex(words[98785]^words[98858]),
                           reference_sha256=keys))
    require({g["map"] for g in groups} == {"Dragon Shire","Infernal Shrines"}, "Unexpected maps")
    # A recorded DWORD cannot distinguish all pairs of 72-word states in the verified old formula.
    base = mod_checksum([0]*72)
    last_word_rank = rank([base ^ mod_checksum([0]*71+[1 << i]) for i in range(32)])
    require(last_word_rank == 32, "Unexpected CRC map rank")
    probe_words = list(range(72))
    positive = bytes([72])+b"".join(w.to_bytes(4,"big") for w in probe_words)
    require(scan(positive, mod_checksum(probe_words))[:2] == (1,1), "Counted-vector positive control failed")
    return dict(roots=ROOTS, stock=groups, recorded_98858_vector_search=dict(counts),
                custom=dict(package_sha256=WELLS, package_bytes=wells.stat().st_size,
                            map_word=hex(map_word(wells)), direct_map_dependency="Mods/HeroesData.StormMod",
                            ordered_handles=[x.hex() for x in custom],
                            exact_current_matches=sum(r["refs"] == custom for r in rows if r["build"] == 98858),
                            premap_only_matches=sum(r["refs"][:-1] == custom[:-1] for r in rows if r["build"] == 98858),
                            shared_first_four_current=sum(r["refs"][:4] == custom[:4] for r in rows if r["build"] == 98858),
                            verified_mod_word=None),
                model_98348=dict(selected_history_index_rva=hex(verified["mod_history_index_global_rva"]),
                                 count72_crc_rank=last_word_rank, count72_nullity_in_bits=72*32-last_word_rank))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("prior_pe", "prior_text", "wells", "details"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("recordings", type=Path, nargs=12)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
