"""Reproduce the 98858 GameData XML corpus using the project's read-only CASC reader."""
import argparse
from hashlib import md5, sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from first_sync_state_98858 import NEW_INDEX

ROOT = "38e51a5494abb1b49d61d36343cf9ec3"


def inventory(index):
    raw = index.read_bytes()
    if sha256(raw).hexdigest() != NEW_INDEX:
        raise ValueError("Wrong 98858 content inventory")
    files = {}
    for row in raw.decode("utf-8-sig").splitlines():
        name, key, size = row.split("\t")
        if "/gamedata/" in name and name.endswith(".xml"):
            files[name] = (key,int(size))
    if len(files) != 5518 or sum(n for _, n in files.values()) != 79275585:
        raise ValueError("Incomplete GameData inventory")
    return files


def archive(index, reader, dll, installation, output, shell):
    files = inventory(index)
    if output.exists():
        raise ValueError("Choose a fresh archive path")
    paths = sorted(files)
    # CASC package names include deeply nested map directories. Use the Windows
    # extended path for both the file reads and temporary-directory cleanup.
    dest_parent = output.resolve().parent
    if os.name == "nt":
        dest_parent = Path("\\\\?\\" + str(dest_parent))
    with TemporaryDirectory(dir=dest_parent) as tmp:
        stage = Path(tmp)
        zipped = stage/"gamedata.zip"
        with ZipFile(zipped, "x") as archive_file:
            for start in range(0,len(paths),256):
                group = paths[start:start+256]
                with TemporaryDirectory(dir=stage) as batch:
                    work = Path(batch)
                    (work/"paths.json").write_bytes(json.dumps(group).encode())
                    dest = work/"out"
                    subprocess.run([shell, "-NoProfile", "-File", str(reader), "-TargetBuild", "98858",
                                    "-CascLib", str(dll), "-Installed", str(installation), "-PathsJson",
                                    str(work/"paths.json"), "-OutputDirectory", str(dest)], check=True,
                                   stdout=subprocess.DEVNULL)
                    info = json.loads((dest/"members.json").read_bytes())
                    if info["root_md5"] != ROOT or info["blocked_http_attempts"] or len(info["members"]) != len(group):
                        raise ValueError("Unexpected content source")
                    for name in group:
                        raw = (dest/"members.private"/name).read_bytes()
                        if (md5(raw).hexdigest(),len(raw)) != files[name]:
                            raise ValueError("Current content key or size differs for "+name)
                        member = ZipInfo(name, (2026,12,11,0,0,0))
                        member.create_system, member.compress_type = 0, ZIP_DEFLATED
                        archive_file.writestr(member,raw)
        with ZipFile(zipped) as checked:
            if checked.namelist() != paths or checked.testzip() is not None:
                raise ValueError("ZIP readback differs")
        zipped.rename(output)
    return dict(members=len(paths), content_bytes=sum(s for _,s in files.values()),
                bytes=output.stat().st_size, sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("index","reader","dll","installation","output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--shell", default="pwsh")
    print(json.dumps(archive(**vars(cli.parse_args()))))
