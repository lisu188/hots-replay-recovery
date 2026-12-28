"""Detect mismatched sparse selectors, omitted prerequisites and duplicate source ordinals."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from compose_98858 import generate
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from package_checkpoint_98858 import digest, validate_talent_branch


def values():
    p = target_protocol()
    name = p.game_event_types[110][1]
    rows = [dict(_event=name, _eventid=110, _gameloop=i+1, _userid=dict(m_userId=i%10), m_index=i%22)
            for i in range(41)]
    ids = [[2*i,i+1,110] for i in range(41)]
    def bodies(positions):
        return (encode_game_events([rows[i] for i in positions], p),
                json.dumps([ids[i] for i in positions], separators=(",",":")).encode())
    def pins(positions):
        wire, ledger = bodies(positions)
        return [[len(data),digest(data)] for data in (wire,ledger)]
    def files(pairs):
        return {k:dict(bytes=size,sha256=sha)
                for k,(size,sha) in zip(("game-inputs.private.bin","ordinals.private.json"),pairs)}
    extra = list(range(0,39,3))
    before = pins([n for n in range(41) if n not in extra])
    more = pins(extra)
    receipt = dict(branches=dict(talents=before, talent_extension=more))
    evidence = dict(files=files(pins(range(41))),extension=files(more),prior_files=files(before),
                    direct=[i*2 for i in extra[:3]],dependent=[i*2 for i in extra[3:]])
    return receipt, evidence, *bodies(range(41))


class TestExtendedCheckpoint(TestCase):
    def test_interleaved(self):
        validate_talent_branch(*values())

    def test_ledger_ordinal_and_tick(self):
        receipt, proof, data, raw = values()
        for field in range(3):
            index = json.loads(raw)
            index[2][field] = index[3][field] if field != 2 else 103
            with self.assertRaisesRegex(ValueError, "combined selectors"):
                validate_talent_branch(receipt, proof, data, json.dumps(index))

    def test_membership_swap(self):
        receipt, proof, data, raw = values()
        proof["direct"][0] += 2
        with self.assertRaisesRegex(ValueError, "talent branch"):
            validate_talent_branch(receipt, proof, data, raw)

    def test_digest_and_binding(self):
        receipt, proof, data, raw = values()
        for k in ("talents", "talent_extension"):
            changed = deepcopy(receipt)
            changed["branches"][k][1][1] = "0"*64
            with self.assertRaisesRegex(ValueError, "talent branch"):
                validate_talent_branch(changed, proof, data, raw)
        proof["files"]["game-inputs.private.bin"]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "talent branch"):
            validate_talent_branch(receipt, proof, data, raw)

    def test_missing_parent(self):
        with TemporaryDirectory() as root:
            for tag, pattern in (("talent_extension","earlier 28 purchases"), ("tyrande_heal","27,034-event parent")):
                with self.assertRaisesRegex(ValueError, pattern):
                    generate(None,dict.fromkeys(("point","phoenix",tag)),Path(root)/"absent")
