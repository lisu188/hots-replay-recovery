import unittest
from unittest.mock import patch

import hero_fields_98858 as hf


class FieldChecks(unittest.TestCase):
    def setUp(self):
        self.controls=[dict(build=98858,sha256=str(i),snapshots=[]) for i in range(17)]
        self.keys={(hf.BRIGHTWING,470)}
        self.rows=self.controls[0]["snapshots"]
        self.rows.append(((hf.BRIGHTWING,470,111,0),3))

    def test_build_and_count(self):
        self.controls.append(dict(build=98785,sha256="18",snapshots=self.rows))
        self.assertEqual(hf.evidence(self.controls,self.keys)[hf.BRIGHTWING],
                         dict(link=470,updates=3,replays=1))
        self.controls[1]["sha256"]="0"
        with self.assertRaisesRegex(ValueError,"inventory"):
            hf.evidence(self.controls,self.keys)

    def test_neither_direction_of_alias_allowed(self):
        for name,link in [(hf.BRIGHTWING,471),("Other",470)]:
            self.rows[1:]=[((name,link,111,0),1)]
            with self.assertRaisesRegex(ValueError,"alias"):
                hf.evidence(self.controls,self.keys)

    def test_no_compatible_witness(self):
        for flags,timer in [(175,0),(111,1)]:
            self.rows[:]=[((hf.BRIGHTWING,470,flags,timer),3)]
            with self.assertRaisesRegex(ValueError,"witness"):
                hf.evidence(self.controls,self.keys)

    def decide(self,peers,live=True):
        tag=(1,1)
        obj=(tag,hf.BRIGHTWING,(3,3))
        data=dict(m_tag=(1<<18)+1,m_snapshotPoint=dict(x=1,y=2,z=3))
        row=dict(m_target=data,_gameloop=42,_userid=dict(m_userId=7))
        geo=(None,{(tag,42):peers},None,None,None,None,None,{tag:obj},100,None)
        with patch.object(hf,"identity",return_value=obj), patch.object(hf,"living",return_value=live), \
                patch.object(hf,"resolve",return_value=data) as resolve:
            result=hf.candidate(row,geo,None,None,self.keys,None,None)
            if result[1]:
                self.assertTrue(resolve.call_args.kwargs["brightwing"])
            else:
                resolve.assert_not_called()
            return result

    def test_self_or_peer(self):
        same={(1,2,3)}
        self.assertIs(self.decide({7:same})[1][1],False)
        self.assertIs(self.decide({7:same,8:same})[1][1],True)

    def test_peer_agreement_cannot_cancel_issuer_conflict(self):
        self.assertEqual(self.decide({7:{(1,2,3),(1,3,3)},8:{(1,2,3)}}),
                         ("different_same_tick_position",None))

    def test_dead_or_revival_gap(self):
        self.assertEqual(self.decide({7:{(1,2,3)}},False),("life_or_revival",None))


if __name__=="__main__":
    unittest.main()
