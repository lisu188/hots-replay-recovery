"""Screen published test fixtures on pinned trees using only MPQ user-data headers."""

import argparse
import json
from pathlib import Path
import struct
from urllib.parse import quote
from urllib.request import Request, urlopen

from opening_birth_wire import target_protocol


TREES = {
    "HeroesReplay/HeroesReplay": "deb8466366c62bdc49fac118afe5bb2a5dda3210",
    "matella/storm-codex": "510d63cebe9a6eb1295a9f6ec9b51611fb73e5af",
    "evdev284-dev/herossearch-uploader": "f1b94c517700aa59ade81bb9ba5724124b8e5a0f",
    "symbiote-gg/symbiote-app": "f52d485a59e188a31f2bfece8f3d158ee6911c83",
    "paviad/my-hots-info": "9f583eec6e0f41f52a207f11f1efa442a044c7b9",
    "SIN0NIS/hots-scrap-replay-stats": "dad9ad475d0d8452841f5b0dd02d16d69510c310",
}


def fetch(url, limit, partial=False):
    headers = {"User-Agent": "HotS-replay-fixture-research"}
    if partial:
        headers["Range"] = "bytes=0-2047"
    with urlopen(Request(url, headers=headers), timeout=15) as result:
        return result.read(limit)


def screen():
    protocol = target_protocol()
    report = {}
    for repo, head in TREES.items():
        tree = json.loads(fetch(f"https://api.github.com/repos/{repo}/git/trees/{head}?recursive=1", 6000000))
        if tree["truncated"] or tree["sha"] != head:
            raise ValueError("Incomplete tree")
        observed = []
        for row in tree["tree"]:
            if not row["path"].lower().endswith((".stormreplay", ".stormr")):
                continue
            path = quote(row["path"])
            prefix = fetch(f"https://raw.githubusercontent.com/{repo}/{head}/{path}", 2048, partial=True)
            magic, _, _, length = struct.unpack_from("<4s3I", prefix)
            if magic != b"MPQ\x1b" or length > len(prefix) - 16:
                raise ValueError("Incomplete MPQ replay header")
            header = protocol.decode_replay_header(prefix[16:16+length])
            version = header["m_version"]
            observed.append(dict(path=row["path"], git_blob_sha=row["sha"], bytes=row["size"],
                                 build=[version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]]))
        report[repo] = dict(head=head, fixtures=observed)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--report", required=True, type=Path)
    args = cli.parse_args()
    args.report.write_text(json.dumps(screen(), indent=2) + "\n", encoding="utf-8")
