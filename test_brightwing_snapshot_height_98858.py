from unittest import TestCase
from unittest.mock import patch
from collections import Counter, defaultdict
from types import SimpleNamespace

from common_attack_orders_98858 import resolve
from unit_issues_98785 import pack


class TestBrightwingSnapshotHeight(TestCase):
    def witness(self, z, *, flying=True, hero="HeroFaerieDragon", shift=4096, offset=0):
        pos={"x":4097, "y":4097, "z":z}
        tick=29
        key=(71,2)
        pair=(1,1)
        snap=dict(m_snapshotUnitLink=64,m_tag=pack(*key,18),m_targetUnitFlags=111,m_timer=0,
                  m_snapshotControlPlayerId=1,m_snapshotUpkeepPlayerId=1,m_snapshotPoint=pos)
        r={"_gameloop":tick,"_userid":{"m_userId":3},"m_data":{"TargetUnit":snap}}
        owners=SimpleNamespace(lookup=lambda *_:(pair,"alive"))
        peers=defaultdict(dict)
        if offset:
            peers[key,tick][5]={(pos["x"],pos["y"],z+offset)}
        lives=[(8,True)]
        geo=(owners,peers,{hero:{64}},{64:{hero}},{hero:{64}},{},{},
             {key:(hero,pair,lives,lives)},70,SimpleNamespace(width=10,height=10))
        with patch("common_attack_orders_98858.heights", return_value=(shift,0,0,0)):
            return resolve(r,(key,hero,pair),geo,{(hero,470)},Counter({hero:1}),Counter(),brightwing=flying)

    def test_exact_only(self):
        for z in (8191,8193,8210,4096):
            self.assertIsNone(self.witness(z))
        self.assertEqual(self.witness(8192)["m_snapshotPoint"]["z"],8192)

    def test_consensus(self):
        self.assertIsNone(self.witness(8192,offset=1))

    def test_other_types_and_default(self):
        self.assertIsNone(self.witness(8192,hero="HeroAnubarak"))
        self.assertIsNone(self.witness(8192,flying=False))
        self.assertIsNotNone(self.witness(4096,hero="HeroGreymane",flying=False))
