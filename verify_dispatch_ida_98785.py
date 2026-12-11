"""Verify an IDA database readback against the original PE exception and CRC data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from lift_protocol_98785 import Image, NEW_PE, pinned
from literal_inputs_98785 import check


def verify(pe, layout, log, pin=NEW_PE):
    image = Image(pinned(pe, pin))
    expected = json.loads(layout.read_bytes())
    text = log.read_text(encoding="utf-8", errors="replace")
    crc = re.findall(r"^SYNC_LAYOUT_CRC (\d+) ([0-9A-Fa-f]+)$", text, re.M)
    check([int(i) for i, _ in crc] == list(range(1024)), "Missing or duplicate CRC words")
    table = struct.pack("<1024I", *(int(word, 16) for _, word in crc))
    target_crc = expected["crc_table"]
    check(table == image.read(int(target_crc["current"], 16), 4096) and
          sha256(table).hexdigest() == target_crc["sha256"], "IDA table readback differs")
    ctx = expected["context_table"]
    observed = [(int(i), hex(int(a, 16))) for i, a in
                re.findall(r"^SYNC_LAYOUT_CONTEXT (\d+) ([0-9A-Fa-f]+)$", text, re.M)]
    check(observed == list(enumerate(ctx["prefix_pointers"])), "Context pointer table differs")
    getter, = re.findall(r"^SYNC_LAYOUT_GETTER ([0-9A-Fa-f]+)$", text, re.M)
    check(hex(int(getter, 16)) == ctx["at_plus_110"], "Context getter differs")
    span_rows = re.findall(r"^SYNC_LAYOUT_SPAN (\w+) (\w+) (\w+) (\w+)$", text, re.M)
    roles = ("build_vector", "dispatch_crc", "frame_accumulator", "sync_record_producer")
    spans = {}
    for role, entry in zip(roles, span_rows, strict=True):
        record, start, end, unwind = (int(word, 16) for word in entry)
        check(struct.unpack("<3I", image.read(record, 12)) == (start, end, unwind) and
              [hex(start), hex(end)] == expected["sites"][role]["current_span"],
              "IDA exception entry disagrees with structural mapping")
        spans[role] = {"start": hex(start), "end": hex(end), "unwind_rva": hex(unwind)}
    return dict(target_sha256=pin[1], bytes=pin[0], context_getter=ctx["at_plus_110"],
                context_prefix_pointers=len(observed), crc_table_sha256=sha256(table).hexdigest(),
                crc_table_words=len(crc), exception_entries=spans, target_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("pe", "layout", "log"):
        cli.add_argument(key, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
