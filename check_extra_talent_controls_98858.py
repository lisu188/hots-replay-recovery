"""Check additional physical recordings for the fourth column of tier two."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from talent_path_98785 import control_case, roster_trees


def verify(roster, paths):
    protocol = target_protocol()
    trees = roster_trees([roster], 98858)
    eligible = {
        hero: sorted((index, item.talent) for index, item in enumerate(tree)
                     if (item.tier, item.column) == (2, 4))
        for hero, tree in trees.items()
        if any((item.tier, item.column) == (2, 4) for item in tree)
    }
    checked = {}
    for path in paths:
        raw = path.read_bytes()
        key = sha256(raw).hexdigest()
        if key in checked:
            raise ValueError("Duplicate recording")
        with closing(MPQArchive(path)) as archive:
            header = protocol.decode_replay_header(archive.header["user_data_header"]["content"])
        version = header["m_version"]
        build = (version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"])
        row = dict(bytes=len(raw), build=build)
        if build == (98858, 98858, 98858):
            report, observations = control_case((path, key, len(raw), trees), 98858)
            choices = [(hero, index, col, talent) for hero, index, tier, col, talent in observations
                       if tier == 2 and hero in eligible]
            row.update(physical_pairs=report["physical_pairs"], eligible_tier_two_choices=choices,
                       physical_tier_two_column_four=sum(col == 4 for _, _, col, _ in choices))
        checked[key] = row
    pair_count = sum(r.get("physical_pairs", 0) for r in checked.values())
    return dict(eligible_stock=eligible, recordings=dict(sorted(checked.items())),
                builds=dict(Counter(str(row["build"][0]) for row in checked.values())),
                physical_current_pairs=pair_count,
                fourth_column_witnesses=sum(r.get("physical_tier_two_column_four", 0) for r in checked.values()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("roster", type=Path)
    cli.add_argument("recordings", nargs="+", type=Path)
    cli.add_argument("--report", type=Path, required=True)
    arguments = cli.parse_args()
    result = verify(arguments.roster, arguments.recordings)
    arguments.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
