import struct
import unittest

import opening_hidden_bit as ohb

LIB = '''void libNtve_gf_ShowHideUnit (unit lp_unit, bool lp_showHide) {
    if ((lp_showHide == true)) {
        UnitSetState(lp_unit, c_unitStateHidden, false);
    }
}

bool libNtve_gf_UnitIsHidden (unit lp_u) {
    return UnitTestState(lp_u, c_unitStateHidden);
}

void libNtve_gf_ReplaceUnit (unit lp_unit, string lp_unitType, int lp_options) {
    libNtve_gf_ShowHideUnit(lp_unit, false);
}
'''


def row(slot, known):
    mask = (1 << 96) - 1 & ~(1 << 31) & ~(0 if known == 95 else 1 << 29)
    return dict(slot=slot, unit='U', value='00' * 12, mask=mask.to_bytes(12, 'little').hex(), known_bits=known)


class ScriptTests(unittest.TestCase):
    def test_enclosing_functions_and_definitions(self):
        uses = ohb.script_uses('nativelib.galaxy', LIB)
        self.assertEqual({(owner, ident) for owner, ident, _ in uses},
                         {('libNtve_gf_ShowHideUnit', 'c_unitStateHidden'), ('libNtve_gf_UnitIsHidden', 'c_unitStateHidden'),
                          ('libNtve_gf_ReplaceUnit', 'libNtve_gf_ShowHideUnit')})
        self.assertTrue(all(('nativelib.galaxy', o, i) in ohb.ALLOWED for o, i, _ in uses))

    def test_reachable_or_variable_hides_are_reported(self):
        caller = 'void gf_Init () {\n    libNtve_gf_ShowHideUnit(UnitFromId(5), false);\n}\n'
        uses = ohb.script_uses('MapScript.galaxy', caller)
        self.assertEqual([(o, i) for o, i, _ in uses], [('gf_Init', 'libNtve_gf_ShowHideUnit')])
        self.assertNotIn(('MapScript.galaxy', 'gf_Init', 'libNtve_gf_ShowHideUnit'), ohb.ALLOWED)
        with self.assertRaises(ValueError):
            ohb.script_uses('x.galaxy', 'void f () {\n    UnitSetState(u, lv_state, true);\n}\n')

    def test_declarations_and_comments_are_not_uses(self):
        header = 'void libNtve_gf_ShowHideUnit (unit lp_unit, bool lp_showHide);\n// libNtve_gf_ReplaceUnit(u)\n'
        self.assertEqual(ohb.script_uses('nativelib_h.galaxy', header), [])


class LedgerTests(unittest.TestCase):
    def test_bit31_becomes_known_zero(self):
        rows = [row(i, 95 if i in ohb.FOOTPRINT_SLOTS else 94) for i in range(172)]
        new = ohb.ledger(rows)
        self.assertEqual(sorted({r['known_bits'] for r in new}), [95, 96])
        self.assertEqual(sum(r['known_bits'] == 96 for r in new), len(ohb.FOOTPRINT_SLOTS))
        self.assertTrue(all(int.from_bytes(bytes.fromhex(r['mask']), 'little') & ohb.BIT for r in new))
        self.assertTrue(all(r['value'] == '00' * 12 for r in new))

    def test_refusals(self):
        rows = [row(i, 95 if i in ohb.FOOTPRINT_SLOTS else 94) for i in range(172)]
        bad_value = list(rows)
        bad_value[1] = dict(rows[1], value=(ohb.BIT).to_bytes(12, 'little').hex())
        wrong_count = list(rows)
        wrong_count[2] = dict(rows[2], known_bits=93)
        for label, data in (('missing', rows[:-1]), ('value', bad_value), ('count', wrong_count)):
            with self.subTest(label), self.assertRaises(ValueError):
                ohb.ledger(data)


class ImageTests(unittest.TestCase):
    def test_rel32_and_lea_helpers(self):
        text = bytearray(64)
        text[0:5] = b'\xe8' + struct.pack('<i', 11)          # call base+16
        text[16:23] = b'\x48\x8d\x0d' + struct.pack('<i', 9)  # lea rcx,[rip+9] -> base+32
        image = ohb.Image.__new__(ohb.Image)
        image.text = bytes(text)
        self.assertEqual(image.target(ohb.TEXT_RVA), ohb.TEXT_RVA + 16)
        self.assertEqual(image.lea(ohb.TEXT_RVA + 16), ohb.TEXT_RVA + 32)
        self.assertEqual(image.rel32_sites(ohb.TEXT_RVA + 16), {ohb.TEXT_RVA: 'call'})
        with self.assertRaises(ValueError):
            image.target(ohb.TEXT_RVA + 1)


if __name__ == '__main__':
    unittest.main()
