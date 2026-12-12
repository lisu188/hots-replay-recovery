"""Find current declarations and direct catalog overrides for the radius path."""
from argparse import ArgumentParser
import json
from pathlib import Path
import scan_tower_catalogs_98858 as reader


def verify(a):
    # Keep the original root, membership, length and digest checks. Only the
    # in-memory fragment selection changes. Preserve field names, not game XML.
    prefix = reader.SCAN[:reader.SCAN.index("                if (($kind")]
    suffix = reader.SCAN[reader.SCAN.index("            }\n        }\n        $result"):]
    select = """
                if (($kind -ilike 'CFootprint*' -and (!$type -or $type -ieq 'Footprint2x2ContourBlockLOS')) -or
                    ($kind -ilike 'CUnit*' -and (!$type -or $type -iin ('TownCannonTowerL2','TownCannonTowerL3','StormBaseTownStructure')))) {
                    $copy=$node.CloneNode($false)
                    $names=@($node.PSBase.ChildNodes | Where-Object { $_.PSBase.NodeType -eq 'Element' } |
                        ForEach-Object { $_.PSBase.Name } | Sort-Object -Unique)
                    $copy.SetAttribute('child_names', ($names -join ','))
                    $fragments.Add($copy.PSBase.OuterXml)
                }
"""
    original = reader.SCAN
    try:
        reader.SCAN = prefix + select + suffix
        report = reader.verify(a)
    finally:
        reader.SCAN = original
    for row in report["selected"]:
        row.pop("fields")
        row["children"] = list(filter(None,row["attrs"].pop("child_names").split(",")))
    return summarize(report)


def summarize(report):
    towers = ("TownCannonTowerL2", "TownCannonTowerL3")
    named = "Footprint2x2ContourBlockLOS"
    ids = {key: [row for row in report["selected"] if row["attrs"].get("id")==key]
           for key in (*towers, named)}
    reader.check([len(rows) for rows in ids.values()]==[9,12,1], "different declarations")
    shape, = ids[named]
    reader.check(shape["path"] == reader.HEROES+"gamedata/footprintdata.xml" and
                 "Shape" in shape["children"], "different footprint source")
    fields = {"footprint", "placementfootprint", "radius"}
    for key in towers:
        for row in ids[key]:
            attrs = row["attrs"]
            names = fields.intersection(tag.lower() for tag in row["children"])
            if row["path"] == reader.HEROES+"gamedata/unitdata.xml":
                reader.check(names == fields and attrs.get("parent")=="StormBaseTownStructure",
                             "different primary tower")
            else:
                reader.check(not names and attrs=={"id":key}, "tower override")
        reader.check(sum(r["path"]==reader.HEROES+"gamedata/unitdata.xml" for r in ids[key])==1,
                     "missing primary tower")
    for row in report["selected"]:
        names = row.pop("children")
        row["direct_fields"] = sorted(tag for tag in names if tag.lower() in fields or tag=="Shape")
    report["named_footprint_declarations"] = 1
    report["additional_tower_declarations"] = 19
    report["direct_radius_or_link_overrides"] = 0
    report["active_owner_verified"] = False
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("reader","index","dll","install","work"):
        cli.add_argument(key,type=Path)
    print(json.dumps(verify(cli.parse_args()),indent=2))
