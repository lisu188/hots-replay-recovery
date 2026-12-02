"""Rebuild TEN's camera inputs on the well-map geometry and recover them from the Blast stream."""
import argparse
from contextlib import ExitStack, closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from full_camera_inputs import audit
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from verify_composed_inputs_98785 import fingerprint, physical, raw_join
from well_resources_98785 import BLAST, WELLS


def verify(source, gate, blast, package, composite, output):
    check(not output.exists(), "Use a fresh destination")
    pinned(blast, 2226033, BLAST)
    pinned(package, 2240899, WELLS)
    with ExitStack() as stack:
        maps = [stack.enter_context(closing(MPQArchive(path))) for path in (gate, blast, package)]
        members = {}
        for name in ("MapInfo", "Objects", "t3Terrain.xml"):
            original, before, current = [read_member(archive, name) for archive in maps]
            check(current == before == original, "Physical geometry differs: " + name)
            members[name] = fingerprint(original)
    wire, source_audit, timeline, _ = audit(source, SOURCE, 41810, gate)
    pins = {"bytes": 191715, "sha256": "0ec77ab6e1453ea8841dba8c02beef071d8763b47c5337323e4f9d44a10b291a"}
    ledger_pin = {"bytes": 350147, "sha256": "94538e73788190d0a1ec212d68fb40ba1745af1bea73a4e6cbabd3abefac6c07"}
    _, parent = physical(composite, pins, ledger_pin)
    camera = {i: row for i, row in parent.items() if row[1] == 49}
    expected_ledger = [[i, tick, 49] for i, tick, previous_game_loop in timeline]
    check([[i, t, k] for i, (t, k, _, _) in camera.items()] == expected_ledger and raw_join(camera) == wire,
          "Camera substream disagrees with original ordinals or physical payloads")
    ledger = json.dumps(expected_ledger, separators=(",", ":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "camera"
        stage.mkdir()
        (stage / "game-inputs.private.bin").write_bytes(wire)
        (stage / "ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(source_sha256=SOURCE, reference_gate_map_sha256=GATE_MAP, parent_map_sha256=BLAST,
                map_sha256=WELLS, geometry=members, game_inputs=len(timeline), wire=fingerprint(wire),
                ledger=fingerprint(ledger), enclosing_bytes=source_audit["enclosing_bytes"],
                enclosing_sha256=source_audit["enclosing_sha256"], camera_shapes=source_audit["shapes"],
                first_loop=timeline[0][1], last_loop=timeline[-1][1],
                followed_unit_identity_verified=False, target_execution_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "gate", "blast", "package", "composite", "output"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
