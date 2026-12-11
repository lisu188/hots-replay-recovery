"""Verify the two Windows PE identities against Blizzard's install manifests."""
import argparse
from hashlib import md5, sha256
import json
from pathlib import Path

from lift_protocol_98785 import Image
from tact_restore import Cdn, decode_blte, key_pair, parse_config, parse_install, require


CASES = {
    98785: ("4e1fa2fae363e4c561fa8b038970389b", "3df8639047d04a9cdb8b3afdae20a3d8", 53571792,
            "e85cd9bd26746c0404956ccd187595dc5abfcb2c1a12c3c27ea06396ce360255"),
    98858: ("6771afb0d195e1fc304d352fb00613c9", "38e51a5494abb1b49d61d36343cf9ec3", 53588176,
            "979c24d87e60a40c36d540bbe39a926bfa55497ffc3dd6ef1bf5991b70fbf3e1"),
}


def fetch_manifests(directory):
    directory.mkdir(exist_ok=True)
    cdn = Cdn(["https://eu.cdn.blizzard.com", "http://level3.blizzard.com"], "tpr/Hero-Live-a", 1 << 20)
    for build, (key, _, _, _) in CASES.items():
        config = cdn.fetch("config", key)
        require(md5(config).hexdigest() == key, "Build configuration differs")
        _, encoded = key_pair(parse_config(config), "install")
        blob = cdn.fetch("data", encoded, limit=1 << 17)
        for suffix, data in (("config", config), ("install.blte", blob)):
            path = directory / f"{build}.{suffix}"
            if not path.exists():
                with path.open("xb") as file:
                    file.write(data)
            require(path.read_bytes() == data, "Existing archived metadata differs")


def verify(directory, prior, current):
    results = {}
    for build, path in zip(CASES, (prior, current), strict=True):
        key, root, size, digest = CASES[build]
        config_data = (directory / f"{build}.config").read_bytes()
        require(md5(config_data).hexdigest() == key, "Build configuration differs")
        cfg = parse_config(config_data)
        require(cfg["root"] == [root] and cfg["build-name"] == [f"B{build}"], "Wrong product build")
        content_key, encoding_key = key_pair(cfg, "install")
        install_size, wire_size = map(int, cfg["install-size"])
        packed = (directory / f"{build}.install.blte").read_bytes()
        require(len(packed) == wire_size, "Wrong install blob size")
        raw, _ = decode_blte(packed, encoding_key, install_size)
        require(len(raw) == install_size and md5(raw).hexdigest() == content_key, "Wrong install manifest")
        entries, trailing = parse_install(raw)
        require(not trailing, "Trailing install data")
        rel = f"Versions/Base{build}/HeroesOfTheStorm_x64.exe"
        entry, = [v for v in entries if v["name"].replace(chr(92), "/") == rel]
        require({"Windows", "code", "EU", "US"} <= set(entry["tags"]), "Unsupported install platform")
        image = path.read_bytes()
        require(len(image) == entry["size"] == size and md5(image).hexdigest() == entry["ckey"] and
                sha256(image).hexdigest() == digest, "Wrong complete executable")
        version = Image(image).file_version()
        require(version == f"2.57.1.{build}", "PE version resource differs")
        results[str(build)] = dict(version=version, pe_bytes=size, pe_sha256=digest, root=root,
                                   install_manifest_entries=len(entries), build_config=key,
                                   install_ckey=content_key, install_ekey=encoding_key, install_name=rel,
                                   executable_ckey=entry["ckey"], build_fixed_hash=cfg["build-fixed-hash"][0],
                                   build_replay_hash=cfg["build-replay-hash"][0])
    return dict(builds=results, executables_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("metadata", "prior", "current"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--fetch-manifests", action="store_true")
    args = cli.parse_args()
    if args.fetch_manifests:
        fetch_manifests(args.metadata)
    print(json.dumps(verify(args.metadata, args.prior, args.current), indent=2))
