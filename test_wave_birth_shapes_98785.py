import unittest

from encoders import encode_tracker_events
from opening_birth_wire import target_protocol
from wave_birth_shapes_98785 import shape, vint


class FirstWaveEncoding(unittest.TestCase):
    def test_integer_widths_and_delta_choices(self):
        protocol=target_protocol()
        values=(0,1,63,64,127,128,8191,8192,(1<<22)-1,(1<<32)-1)
        ticks=(0,1,63,64,16383,16384,(1<<22)-1,1<<22)
        for delta in ticks:
            missing=shape(delta,b"FootmanMinion",12,12,191,100)
            for i,slot in enumerate(values):
                generation=values[-i-1]
                expected=dict(_gameloop=delta,_eventid=1,m_unitTagIndex=slot,m_unitTagRecycle=generation,
                              m_unitTypeName=b"FootmanMinion",m_controlPlayerId=12,m_upkeepPlayerId=12,m_x=191,m_y=100)
                self.assertEqual(missing.fill(slot,generation),encode_tracker_events([expected],protocol))

    def test_first_unknown_and_same_prefix_for_both_possible_slots(self):
        missing=shape(1,b"FootmanMinion",12,12,191,100)
        self.assertEqual(missing.prefix.hex(),"030009020902050e0009")
        for slot,generation in ((102,2),(183,1),(184,1)):
            self.assertTrue(missing.fill(slot,generation).startswith(missing.prefix))
        self.assertNotEqual(missing.fill(102,2)[len(missing.prefix)],missing.fill(183,1)[len(missing.prefix)])

    def test_invalid_tag_and_fields(self):
        for invalid in (-1,1<<32,True,None):
            with self.assertRaises(ValueError):
                vint(invalid)
        for args in ((1,b"",12,12,191,100),(1,b"FootmanMinion",16,12,191,100),
                     (1,b"FootmanMinion",12,12,256,100)):
            with self.assertRaises(ValueError):
                shape(*args)


if __name__=="__main__":
    unittest.main()
