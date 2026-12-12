"""Use the pinned local CASC reader to inspect all 98858 GameData XMLs without copying the corpus."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from collections import Counter

from first_sync_state_98858 import NEW_INDEX
from hero_spatial_flags_98858 import inventory
from opening_unit_radii import check, CORE,HEROES

READER="852cbab2bb25dc26463959e3ec6b4aa5126d5000b8323568080719ad53328aa5"
# The reader validates the full root and CKey before this selection step.
SCAN="""
        $xml = [Xml.XmlDocument]::new()
        $xml.XmlResolver=$null
        $mem = [IO.MemoryStream]::new($raw,$false)
        try {$xml.Load($mem)} finally {$mem.Dispose()}
        $fragments=[Collections.Generic.List[string]]::new()
        if ($xml.DocumentElement.PSBase.Name -ceq 'Catalog') {
            foreach ($node in $xml.DocumentElement.PSBase.ChildNodes) {
                if ($node.PSBase.NodeType -ne 'Element') {continue}
                $type=$node.GetAttribute('id')
                $kind=$node.PSBase.Name
                if (($kind -clike 'CMover*' -and (!$type -or $type -ieq 'Ground')) -or
                    ($kind -clike 'CUnit*' -and (!$type -or $type -iin ('TownCannonTowerL3','StormBaseTownStructure')))) {
                    $fragments.Add($node.PSBase.OuterXml)
                }
            }
        }
        $result.Add([ordered]@{casc_path=$path; bytes=$raw.Length; casc_content_md5=$value[1]; selected=$fragments.ToArray()})
"""

def verify(a):
    prior=a.reader.read_bytes().replace(b"\r\n",b"\n")
    check(sha256(prior).hexdigest()==READER,"different local CASC reader")
    files={p:x for p,x in inventory(a.index,NEW_INDEX).items() if "/gamedata/" in p and p.endswith(".xml")}
    check(len(files)==5518 and sum(n for k,n in files.values())==79275585,"wrong corpus")
    source=prior.decode().replace("$paths.Count -notin (1..256)", "$paths.Count -ne 5518")
    begin=source.index("        $file = Join-Path (Join-Path $dst 'members.private')")
    end=source.index("\n    }\n} finally {",begin)
    with TemporaryDirectory(dir=a.work) as td:
        root=Path(td)
        script=root/"scan.ps1"
        script.write_text(source[:begin]+SCAN+source[end:],encoding="utf-8")
        paths=root/"paths.json";paths.write_text(json.dumps(sorted(files)),encoding="utf-8")
        subprocess.run([shutil.which("pwsh") or "pwsh","-NoProfile","-File",str(script),
            "-PathsJson",str(paths),"-OutputDirectory",str(root/"out"),"-CascLib",str(a.dll),
            "-Installed",str(a.install),"-TargetBuild","98858"],stdout=subprocess.DEVNULL,check=True)
        receipt=json.loads((root/"out/members.json").read_bytes())
    check(receipt["root_md5"]=="38e51a5494abb1b49d61d36343cf9ec3" and receipt["blocked_http_attempts"]==0 and
          len(receipt["members"])==len(files),"incomplete CASC pass")
    rows={r["casc_path"]:r for r in receipt["members"]}
    check(set(rows)==set(files),"incomplete XML enumeration")
    selected=[]
    counts=Counter()
    for path in sorted(rows):
        r=rows[path];check(files[path]==(r["casc_content_md5"],r["bytes"]),"different catalog content")
        for xml in r["selected"]:
            node=ET.fromstring(xml)
            attrs=dict(node.attrib)
            counts[node.tag]+=1
            relevant=[]
            for c in node:
                if (node.tag.startswith("CMover") and c.tag in ("HeightMap","Flags","PathMode")) or (
                    node.tag=="CUnit" and c.tag in ("Mover","Height","PlaneArray")):
                    relevant.append([c.tag,dict(c.attrib)])
            selected.append(dict(path=path,group="Core/HeroesData" if path.startswith((CORE,HEROES)) else "other",
                                 tag=node.tag,attrs=attrs,fields=relevant))
    return dict(build=98858,mndx_inventory_sha256=NEW_INDEX,bytes=receipt["content_bytes"],xml=len(rows),
                root=receipt["root_md5"],selector_counts=counts,selected=selected)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("reader","index","dll","install","work"):
        p.add_argument(name,type=Path)
    print(json.dumps(verify(p.parse_args()),indent=2))
