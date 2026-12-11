"""Package and re-read a private 98858 reconstruction together with the original 41810 match."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE

def digest(raw):
    return sha256(raw).hexdigest()


def seal(projection, original, message_dir, message_receipt, tracker, tracker_receipt, wells,
         setup, opening, output, talent_awards=None, talent_receipt=None):
    if output.exists():
        raise ValueError("Choose a fresh backup name")
    receipt = json.loads((projection/"receipt.json").read_bytes())
    paths = {}
    def add(name, path, expected=None):
        raw = path.read_bytes()
        if expected and digest(raw) != expected:
            raise ValueError("Unexpected checksum for "+name)
        if name in paths:
            raise ValueError("Duplicate archive name")
        paths[name] = raw
    if (original.stat().st_size != 635140 or receipt["source_sha256"] != SOURCE
            or receipt["build"] != 98858 or receipt["root"] != "38e51a5494abb1b49d61d36343cf9ec3"):
        raise ValueError("Unexpected projection build or root")
    add("original/41810.StormReplay", original, receipt["source_sha256"])
    with closing(MPQArchive(original)) as archive:
        original_sync = read_member(archive, "replay.sync.events")
        original_history = read_member(archive, "replay.sync.history")
    marks = decode_sync(original_sync)
    if (digest(original_sync) != "62a68b50c8cf0c94da98403dad8cda0f92e02580ec9590b2b32815ee32f8d8ae"
            or [m.gameloop for m in marks] != list(range(64,19713,64))
            or encode_sync(marks) != original_sync or original_history != b""):
        raise ValueError("Unexpected original synchronization stream")
    paths["original/replay.sync.events"] = original_sync
    paths["original/replay.sync.history"] = original_history
    add("game/sparse-game-inputs.bin", projection/"game-inputs.private.bin", receipt["wire_sha256"])
    add("game/source-ordinals.json", projection/"ordinals.private.json", receipt["ledger_sha256"])
    add("game/all-source-inputs.jsonl", projection/"source-accounting.private.jsonl", receipt["accounting_sha256"])
    add("game/receipt.json", projection/"receipt.json")
    messages = json.loads(message_receipt.read_bytes())
    if not (messages["source_sha256"] == digest(paths["original/41810.StormReplay"])
            and messages["target_build"] == 98858 and messages["target_root"] == receipt["root"]
            and messages["custom_map_sha256"] == receipt["map_sha256"] and messages["messages"] == 155):
        raise ValueError("Message receipt belongs to a different match or target")
    add("messages/replay.message.events", message_dir/"replay.message.events", messages["sha256"])
    add("messages/offsets.json", message_dir/"message-offsets.private.json", messages["private_ledger_sha256"])
    add("messages/receipt.json", message_receipt)
    add("tracker/through-loop690.bin", tracker,
        "5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6")
    track = json.loads(tracker_receipt.read_bytes())
    if (any(track[k] != receipt[k] for k in ("build","root","source_sha256","map_sha256"))
            or track["conditional_records"] != 349 or track["last_loop"] != 690
            or track["conditional_sha256"] != digest(paths["tracker/through-loop690.bin"])):
        raise ValueError("Inconsistent tracker receipt")
    add("tracker/receipt.json", tracker_receipt)
    add("map/DragonShire-AttackableWells.s2ma", wells, receipt["map_sha256"])
    add("setup/details.bin", setup/"details.private.bin", messages["projected_details_sha256"])
    add("setup/setup-parts.json", setup/"setup-parts.private.json", messages["setup_fragments_sha256"])
    if "talents" in receipt["branches"]:
        if talent_awards is None or talent_receipt is None:
            raise ValueError("Provide the award stream and receipt for the selected talents")
        add("tracker/sparse-talent-awards.bin", talent_awards,
            "7a60fb1b59297d12d393a71e66b56598937b085d996172bd8da7141d0bdd3d42")
        evidence = json.loads(talent_receipt.read_bytes())
        if not (evidence["target_build"] == 98858 and evidence["map_sha256"] == receipt["map_sha256"]
                and evidence["files"]["game-inputs.private.bin"]["sha256"] == receipt["branches"]["talents"][0][1]
                and evidence["files"]["talent-awards.sparse.private.bin"]["sha256"] ==
                    digest(paths["tracker/sparse-talent-awards.bin"])):
            raise ValueError("Inconsistent talent-award receipt")
        add("tracker/talent-receipt.json", talent_receipt)
    for name in ("64","65"):
        stem = "TEN.game-through-loop"+name+".private.bin"
        add("game/through-loop"+name+".bin", opening/stem,
            {"64":"438cba8bf1d5ab43c2486f7858e300125fc1a2008902976be4bdbef29f2a390a",
             "65":"bbbaffff41fcf56963aaa5751db3ce2ded7487495d65eaf12b672b06c5484ca5"}[name])
    manifest = dict(build=receipt["build"], root=receipt["root"], original_sha256=receipt["source_sha256"],
                    projected_game_inputs=receipt["projected"], missing_game_inputs=receipt["missing"],
                    source_game_inputs=receipt["source_inputs"], first_gap=receipt["first_gap"],
                    messages=155, conditional_tracker_rows=349, source_sync_records_preserved=len(marks),
                    complete_sync_records=0,
                    mod_word_verified=False, native_playback_verified=False,
                    files={n:{"bytes":len(v),"sha256":digest(v)} for n,v in sorted(paths.items())})
    paths["manifest.json"] = (json.dumps(manifest, indent=2)+"\n").encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp)/"checkpoint.zip"
        with ZipFile(archive, "x") as z:
            for name, data in sorted(paths.items()):
                info = ZipInfo(name, (2026,12,11,0,0,0))
                info.compress_type = ZIP_DEFLATED
                z.writestr(info, data)
        with ZipFile(archive) as z:
            if sorted(z.namelist()) != sorted(paths) or z.testzip() is not None:
                raise ValueError("Backup ZIP membership or CRC mismatch")
            for name, data in paths.items():
                if z.read(name) != data:
                    raise ValueError("Backup readback differs at "+name)
        result = dict(entries=len(paths), bytes=archive.stat().st_size, sha256=digest(archive.read_bytes()))
        archive.rename(output)
    return result


if __name__ == "__main__":
    cli = ArgumentParser()
    for argument in ("projection", "original", "message_dir", "message_receipt", "tracker", "tracker_receipt",
                     "wells", "setup", "opening", "output"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--talent-awards", type=Path)
    cli.add_argument("--talent-receipt", type=Path)
    print(json.dumps(seal(**vars(cli.parse_args()))))
