"""Reproduce the two-build trigger library and Dragon Shire component comparison."""

import argparse
import hashlib
import json
import re
from pathlib import Path


OLD_ROOT = "c3b3c8bc82e3a5a62e550fdde9a40c28"
NEW_ROOT = "3df8639047d04a9cdb8b3afdae20a3d8"
OLD_LIBS = "87b44ff3f91d9058f5001f926129a04d225f8a11fa05b99e1571362539ec3b7b"
OLD_METADATA = "b299f4f445f24aedc37fab6dac6a8fef8d60340c5d36960e8585c024af44cb74"
UI = "mods/heroesdata.stormmod/base.stormdata/triggerlibs/uilib.galaxy"


def require(value, message):
    if not value:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def compare_members(old_dir, new_dir, historical_report, expected_digest):
    original = (old_dir / historical_report).read_bytes()
    require(sha256(original) == expected_digest, "Unrecognized original CASC receipt")
    old = json.loads(original)
    new = json.loads((new_dir / "members.json").read_bytes())
    require(old["version"] == "2.57.0.98348" and old["actual_root_content_md5"] == OLD_ROOT
            and new["version"] == "2.57.1.98785" and new["root_md5"] == NEW_ROOT
            and new["blocked_http_attempts"] == 0, "Unexpected source build or transport")
    a = {r["casc_path"].lower(): r for r in old["members"]}
    b = {r["casc_path"].lower(): r for r in new["members"]}
    require(len(a) == len(old["members"]) and len(b) == len(new["members"]) and a.keys() == b.keys(),
            "The member lists differ or contain duplicates")
    rows = []
    contents = {}
    for path in sorted(a):
        x, y = a[path], b[path]
        before = (old_dir / x["saved_name"]).read_bytes()
        after = (new_dir / "members.private" / path).read_bytes()
        for data, r in ((before, x), (after, y)):
            require(len(data) == r["bytes"] and hashlib.md5(data).hexdigest() == r["casc_content_md5"]
                    and sha256(data) == r["sha256"], "Member differs from CASC: " + path)
        rows.append(dict(path=path, old_bytes=len(before), new_bytes=len(after), old_sha256=sha256(before),
                         new_sha256=sha256(after), byte_equal=before == after))
        contents[path] = before, after
    return rows, contents


def verify(old_triggers, new_triggers, old_dragon, new_dragon):
    triggers, originals = compare_members(old_triggers, new_triggers, "member.json", OLD_LIBS)
    metadata, _ = compare_members(old_dragon, new_dragon, "local-casc-dragon-metadata.json", OLD_METADATA)
    require(len(triggers) == 22 and [r["path"] for r in triggers if not r["byte_equal"]] == [UI]
            and len(metadata) == 3 and all(r["byte_equal"] for r in metadata), "Unexpected changed files")
    old, new = originals[UI]
    head = b"void libUIUI_gf_PartyFrameAllyPing ("
    first = old.index(head)
    last = old.index(b"\n}", first)
    old_token, new_token = b"c_behaviorCategorySlow", b"c_behaviorCategorySpecialDeathState"
    source = b"UnitHasBehaviorWithCategoryFlag(lv_targetUnit, " + old_token + b") == false"
    require(old[first:last].count(source) == 1, "Missing unique target behavior check")
    at = old.index(source,first,last) + source.index(old_token)
    require(new == old[:at]+new_token+old[at+len(old_token):], "Additional byte changes in UILib")
    uses = b"libUIUI_gf_PartyFrameAllyPing("
    require(new.count(uses) == 1 and
            b"if ((lv_isAlly == true)) {\n        "+uses in new.replace(b"\r\n",b"\n") and
            b"libUIUI_gf_PingPlayerPingsUnit(" in new[first:new.index(b"\n}",first)],
            "Party-frame call graph differs")
    includes = re.compile(rb'(?mi)^\s*include\s+"triggerlibs/([a-z0-9_]+)"')
    names = {path.rsplit("/", 1)[1][:-7] for path in originals}
    for values in originals.values():
        for body in values:
            require({n.decode().lower() for n in includes.findall(body)} <= names, "Uncovered include")
    return dict(old_root=OLD_ROOT,new_root=NEW_ROOT,script_count=len(triggers),identical_scripts=21,
                old_script_bytes=sum(r["old_bytes"] for r in triggers),new_script_bytes=sum(r["new_bytes"] for r in triggers),
                scripts=triggers,dragon_components=metadata,ui_function=head.decode().split()[1],
                ui_old_behavior=old_token.decode(),ui_new_behavior=new_token.decode(),
                ui_byte_offset=at,ui_line=1+old[:at].count(b"\n"),
                native_engine_behavior_verified=False,ten_party_frame_clicks_reconstructed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("old_triggers","new_triggers","old_dragon","new_dragon"):
        cli.add_argument(key,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
