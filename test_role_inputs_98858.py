"""Synthetic checks of 41810 -> 98858 unit selections and snapshots."""
from copy import deepcopy
from struct import pack
from types import SimpleNamespace
from unittest import TestCase

from audit_fire_records_98858 import old_unit
from audit_role_inputs_98858 import move_word, on_floor
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from role_inputs_98858 import (DRAGON, LOCUST, NEST, plane_ok, same_operand, snapshot,
                               translate_pick, widen)


def old_target(link=67, driver=8):
    return dict(m_targetUnitFlags=111, m_timer=0, m_tag=(60 << 18)+37, m_snapshotUnitLink=link,
                m_snapshotControlPlayerId=driver, m_snapshotUpkeepPlayerId=driver,
                m_snapshotPoint=dict(x=3700, y=2100, z=32500))


class RoleTests(TestCase):
    def test_driver_roundtrip(self):
        target = old_target()
        expected = deepcopy(target)
        new = snapshot(dict(_eventid=105, m_target=target), DRAGON, (8, 8), 12)
        self.assertEqual(divmod(new["m_tag"], 1 << 22), (60, 37))
        self.assertEqual(new["m_snapshotUnitLink"], 29)
        self.assertEqual((new["m_snapshotControlPlayerId"], new["m_snapshotUpkeepPlayerId"]), (8, 12))
        self.assertEqual(old_unit(new, {29: 67}, (8, 12)), expected)
        self.assertNotEqual(old_unit(new, {29: 67}), expected)
        self.assertEqual(target, expected)
        for bad in ((8, 11), (7, 12), (8, 8)):
            with self.assertRaises(ValueError):
                old_unit(new, {29: 67}, bad)
        with self.assertRaises(ValueError):
            snapshot(dict(_eventid=105, m_target=target), DRAGON, (8, 8), None)

    def test_static_owner_cases(self):
        for role, src, dst, owner in ((DRAGON, 67, 29, 0), (DRAGON, 67, 29, 11),
                                      (NEST, 35, 496, 9), (LOCUST, 32, 487, 9)):
            before = old_target(src, owner)
            order = dict(_eventid=27, m_data={"TargetUnit": before})
            current = snapshot(order, role, (owner, owner), None)
            self.assertEqual(old_unit(current, {dst: src}), before)
            with self.assertRaises(ValueError):
                snapshot(order, role, (owner, owner), 11)
        self.assertEqual(same_operand(load_protocol(41810)), 89)
        self.assertEqual(same_operand(target_protocol()), 91)

    def test_pair_and_delta(self):
        for slot in (0, 60, 1023):
            for gen in (1, 21, 262143):
                word = (slot << 18)+gen
                self.assertEqual(widen(word), move_word(word))
                self.assertEqual(divmod(widen(word), 1 << 22), (slot, gen))
        for bad in (0, -1, 1024 << 18 | 1, 1 << 18):
            with self.assertRaises(ValueError):
                widen(bad)
        row = dict(m_delta=dict(m_addUnitTags=[(119 << 18)+5], m_addSubgroups=[dict(m_unitLink=302)]))
        new = translate_pick(row)
        self.assertEqual(new["m_delta"]["m_addSubgroups"][0]["m_unitLink"], 438)
        self.assertEqual(row["m_delta"]["m_addSubgroups"][0]["m_unitLink"], 302)
        row["m_delta"]["m_addSubgroups"].append(dict(m_unitLink=36))
        with self.assertRaises(ValueError):
            translate_pick(row)

    def test_height_before_interpolation(self):
        terrain = bytes(64)+b"".join(pack("<HH", h, 1) for h in (500, 2073, 2270, 200))
        plane = SimpleNamespace(raw=terrain, width=2, height=2)
        for z, valid in ((33244, True), (33243, False), (26000, False)):
            p = dict(x=2048, y=2048, z=z)
            self.assertEqual(plane_ok(plane, dict(m_snapshotPoint=p)), valid)
            self.assertEqual(on_floor(plane, p), valid)
