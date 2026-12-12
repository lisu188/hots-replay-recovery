"""Fetch one public game from the same pinned upstream tree as the transition study."""
from argparse import ArgumentParser
from pathlib import Path

from fetch_transition_fixtures import HTC, fetch

EXAMPLE = (HTC, "HanamuraTemple2_67679.StormR", "e30c5683b917a0e2206a69cb92418f75b776154e", 1128928)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    folder = cli.parse_args().folder
    folder.mkdir(parents=True,exist_ok=True)
    print(fetch(EXAMPLE,folder))
