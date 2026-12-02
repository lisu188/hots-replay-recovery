"""Verify the original Sonya purchase and the same generic talent in a stock 98785 match."""

import argparse
import json
from pathlib import Path

from build_extended_spikes_map import require
from source_talent_path_41810 import recover
from verify_fourth_column_98785 import TALENT, verify_replay


def verify(source, historical, control):
    original = recover(source, historical)
    sonya, = [r for r in original["source_talent_path"] if r["hero"] == "HeroBarbarian" and r["purchase"] == TALENT]
    require(original["game_member_byte_equal"] and sonya["game_event_ordinal"] == 14911 and
            sonya["selection_loop"] == 2854 and sonya["source_index"] == 7 and
            sonya["catalog_level"] == sonya["recorded_prior_level"] == 4 and sonya["prerequisite"] is None,
            "Source choice differs")
    vikings = verify_replay(control)
    require(vikings["hero"] == "LostVikings" and vikings["talent"] == TALENT and
            (vikings["level"],vikings["tier"],vikings["column"],vikings["selector"]) == (4,2,4,7),
            "Stock control differs")
    return dict(source_sha256=original["source_sha256"], source_game_member_sha256=original["game_member_sha256"],
                original_member_rebuilt=True, source_sonya=sonya, source_award_loop=sonya["selection_loop"]+1,
                stock_control=vikings, candidate_sonya_selector=6, custom_map_replay_verified=False)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","historical","control"):
        cli.add_argument(arg,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
