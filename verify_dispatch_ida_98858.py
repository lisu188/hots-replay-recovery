"""Verify the 98858 context pointers, unwind table entries and 1,024 CRC words read with IDA."""
import argparse
import json
from pathlib import Path

from dispatch_layout_98858 import LATEST, ROLES
from lift_protocol_98785 import check
from verify_dispatch_ida_98785 import verify


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("pe", "layout", "log"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    result = verify(args.pe, args.layout, args.log, LATEST)
    current = json.loads(args.layout.read_bytes())["current_exception_rows"]
    expected_records = [int(current[role], 16) for role in ROLES]
    lines = args.log.read_text(encoding="utf-8", errors="replace").splitlines()
    observed_records = [int(line.split()[1], 16) for line in lines if line.startswith("SYNC_LAYOUT_SPAN ")]
    check(observed_records == expected_records, "Unexpected exception table slots")
    print(json.dumps(result, indent=2))
