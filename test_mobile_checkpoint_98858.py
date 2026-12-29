"""Validate event type, attribution, wire bytes, generation and parent requirements."""
from pathlib import Path
import json
from unittest import TestCase
from unittest.mock import patch

from compose_98858 import BRANCHES, generate
from encoders import encode_game_events
from opening_birth_wire import target_protocol
import package_checkpoint_98858 as pack


def compact(data):
    return json.dumps(data, separators=(",", ":")).encode()


class ClickPackage(TestCase):
    def test_composition_needs_terrain(self):
        with self.assertRaisesRegex(ValueError, "27,595"):
            generate(None, dict(point=None, phoenix=None, mobile_clicks=None), Path("unused-mobility-output"))

    def test_reconstruct_click_stage(self):
        name = "mobile_clicks"
        p = target_protocol()
        row = dict(_event=p.game_event_types[39][1], _eventid=39, _gameloop=42,
                   _userid=dict(m_userId=1), m_unitTag=9 << 22 | 11)
        data = encode_game_events([row], p)
        index = compact([[0, 42, 39]])
        prefix = compact([0, 42, 1, 39, [name], []])
        account = prefix + b"\n" + b"[0,0,0,0,null]\n"*104256
        pins = [[len(v), pack.digest(v)] for v in (data, index)]
        receipt = dict(branches={name: pins, "tyrande_heal": True, "talent_extension": True})
        stage = ((name, 1, pack.FLOOR_FIELDS),)
        with patch.dict(BRANCHES, {name: pins}), patch.object(pack, "ORDER_STAGES", stage):
            def run(d=data, i=index, a=account, h=pack.FLOOR_FIELDS, r=receipt):
                pack.validate_defender_orders(r, d, i, a, h)
            run()
            changed = encode_game_events([dict(row, m_unitTag=row["m_unitTag"] ^ 1)], p)
            for args in (dict(d=changed), dict(i=compact([[0, 42, 27]])), dict(h=pack.LANE_FIELDS),
                         dict(a=account.replace(b"1,39,", b"1,27,", 1)),
                         dict(a=account.replace(b'["mobile_clicks"]', b'["mobile_clicks","x"]', 1)),
                         dict(a=account.replace(b"0,42,1", b"0,42,2", 1)),
                         dict(r={"branches": {**receipt["branches"], name: None}})):
                with self.assertRaises(ValueError):
                    run(**args)
