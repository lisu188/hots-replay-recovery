import copy
import json
import unittest

from compose_98858 import encode_bytes, field_delta
from replay_accounting_98858 import edit


class ReplayAccountingTests(unittest.TestCase):
    def test_roundtrip_nested_tags_optional_fields_and_bytes(self):
        source = {"m_delta":{"m_tags":[17,25]}, "m_old":b"original", "m_flag":False}
        target = {"m_delta":{"m_tags":[17,300]}, "m_new":None, "m_flag":True, "m_bytes":b"\x00\xff"}
        ledger = json.loads(json.dumps(list(field_delta(source, target)), default=encode_bytes))
        recovered = copy.deepcopy(source)
        for change in ledger:
            edit(recovered, change)
        self.assertEqual(recovered, target)

    def test_rejects_mismatched_original_value_or_identifier(self):
        for change in (["m_value","changed",18,22], ["m_value","added",22],
                       ["_gameloop","changed",1,2], ["m_value!","changed",1,2]):
            with self.subTest(change=change), self.assertRaises(ValueError):
                edit({"m_value":1, "_gameloop":1}, change)
