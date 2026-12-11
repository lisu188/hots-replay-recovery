"""Compare Sonya's original and 98858 unit-target orders and measure direct target witnesses."""

import argparse
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from sonya_orders_98858 import NATIVE
from sonya_slam_98785 import observe
from sonya_spear_98785 import ROOT_98858, SLAM, catalog


def verify(source, control, historical, stock, package):
    catalog(historical, stock, package, 98858)
    with closing(MPQArchive(package)) as archive:
        check(SLAM.encode() not in read_member(archive, "MapScript.galaxy"), "Map script names Slam")
    with closing(MPQArchive(control)) as archive:
        header = target_protocol().decode_replay_header(archive.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT_98858, "Unexpected current root")
    _, original = observe(source, SOURCE, 635140, 41810)
    _, current = observe(control, NATIVE, 1246978, 98858)
    check(original["signatures"] == {str((2097408, 111, 0)): 182}
          and current["signatures"] == {str((1048832, 111, 0)): 300}
          and original["sonyas_count"] == current["sonyas_count"] == 1
          and not original["other_heroes"] and not current["other_heroes"],
          "Different command family or ownership")
    names = ("HeroAnubarak", "TownMoonwellL2", "TownTownHallL2")
    return dict(build=98858, root=ROOT_98858, ability_link=261, source=original, current=current,
                current_direct_slam_target_witnesses={name: current["target_types"].get(name, 0)
                                                       for name in names},
                admitted_new_commands=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "control", "historical", "stock", "package"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--report", type=Path, required=True)
    arguments = cli.parse_args()
    report = arguments.report
    inputs = vars(arguments).copy()
    inputs.pop("report")
    report.write_text(json.dumps(verify(**inputs), indent=2) + "\n", encoding="utf-8")
