"""Fetch the original 98348 MNDX root by its build and content keys."""

import argparse
import json
from pathlib import Path

from tact_restore import Cdn, decode_blte, encoding_lookup, key_pair, md5_hex, parse_config, require, sha256_hex


BUILD = "a64c9b7ebf1c6a811ffefad97865ed80"
ROOT = "c3b3c8bc82e3a5a62e550fdde9a40c28"


def acquire(config_path, destination):
    require(not destination.exists(), "Use a fresh output directory")
    config_data = config_path.read_bytes()
    require(md5_hex(config_data) == BUILD, "Unexpected archived build configuration")
    cfg = parse_config(config_data)
    require(cfg["root"] == [ROOT] and cfg["build-name"] == ["B98348"], "Wrong build")
    ck, ek = key_pair(cfg,"encoding")
    enc_size, blob_size = map(int,cfg["encoding-size"])
    require((enc_size,blob_size)==(92601731,92532104), "Unexpected table size")
    cdn = Cdn(["https://eu.cdn.blizzard.com","https://level3.ssl.blizzard.com","http://level3.blizzard.com"],
              "tpr/Hero-Live-a",180 << 20,timeout=45)
    packed = cdn.fetch("data",ek,limit=blob_size)
    require(len(packed)==blob_size,"Short encoding object")
    encoding, header = decode_blte(packed,ek,enc_size)
    require(len(encoding)==enc_size and md5_hex(encoding)==ck,"Wrong decoded encoding table")
    row=encoding_lookup(encoding,ROOT)
    require(len(row["ekeys"])==1 and 0<row["file_size"]<=80<<20,"Unexpected historical root locator")
    key,=row["ekeys"]
    blob=cdn.fetch("data",key,limit=80<<20)
    root, chunks=decode_blte(blob,key,row["file_size"])
    require(md5_hex(root)==ROOT and len(root)==row["file_size"],"Wrong decoded historical root")
    destination.mkdir()
    with (destination/"root.private.mndx").open("xb") as f:f.write(root)
    report=dict(build_key=BUILD,root_ckey=ROOT,root_ekey=key,decoded_root_bytes=len(root),root_sha256=sha256_hex(root),
                encoding_ckey=ck,encoding_ekey=ek,encoding_blte=header,root_blte=chunks,requests=cdn.log)
    (destination/"root.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("config_path",type=Path)
    cli.add_argument("destination",type=Path)
    r=acquire(**vars(cli.parse_args()))
    print(r["root_ckey"],r["root_ekey"],r["decoded_root_bytes"])
