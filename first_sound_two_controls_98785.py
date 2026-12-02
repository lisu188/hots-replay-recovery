"""Check two additional physical build-98785 recordings against TEN's first sound report."""

import argparse
from importlib import import_module
import json
from pathlib import Path

from literal_inputs_98785 import check
from predict_camp_captures import SOURCE

inspect = import_module("research.sound-round-98785.sound_round_98785").inspect

CONTROLS = {
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d": 666294,
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18": 1191738,
}


def compare(original, directory):
    source, descriptors, _ = inspect(original, SOURCE, None, True)
    check((source["first"]["ordinal"], source["first"]["loop"]) == (33, 68), "Unexpected source gap")
    controls = []
    for digest, length in CONTROLS.items():
        row, events, words = inspect(directory / (digest + ".private.StormReplay"), digest, length)
        row["bytes"] = length
        row["early_ordered_descriptors_match"] = events == descriptors
        row["early_descriptor_values_match"] = {e[2] for e in events} == {e[2] for e in descriptors}
        row["contains_old_first_word"] = source["first"]["word"] in words
        controls.append(row)
    return {
        "build": 98785,
        "source_ordinal": 33,
        "source_loop": 68,
        "controls": controls,
        "direct_target_allocator_history_observed": False,
        "verified_ten_target_handle": None,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("directory", type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
