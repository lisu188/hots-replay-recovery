import unittest

from more_point_updates_98858 import windows


def command(tick,key):
    return dict(_eventid=27,_gameloop=tick,m_sequence=key,m_abil=None,m_cmdFlags=0x80108,
                m_data={"TargetPoint":{"x":1,"y":1,"z":0}})


def point(tick,key):
    return dict(_eventid=104,_gameloop=tick,m_sequence=key)


def forecast(rows):
    return {i:opts for i,r,pr,f,issuer,cmd,seq,opts in
            windows([(i,r,0,b"") for i,r in enumerate(rows)],False)}


class PhysicalPointWindowTests(unittest.TestCase):
    def test_changing_held_out_key_does_not_change_its_own_forecast(self):
        begin=[command(3,8),point(3,8)]
        valid=forecast(begin+[point(4,8),command(6,9)])
        different=forecast(begin+[point(4,11),command(6,9)])
        self.assertEqual(valid[2],different[2])
        self.assertEqual(valid[2]["ordinary_TargetPoint_80108/initial_pair"],(1,))

    def test_mismatching_anchor_cannot_seed_a_prediction(self):
        rows=[command(3,8),point(3,14),point(4,8),command(6,9)]
        self.assertNotIn(2,forecast(rows))

    def test_control_group_interrupts_the_series(self):
        rows=[command(3,8),point(3,8),dict(_eventid=29,_gameloop=3),point(4,8),command(6,9)]
        self.assertNotIn(3,forecast(rows))


if __name__=="__main__":
    unittest.main()
