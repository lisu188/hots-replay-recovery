from copy import deepcopy
from pathlib import Path
from struct import pack_into
from tempfile import TemporaryDirectory
import unittest

import audit_hero_fields_98858 as a


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.word = (173 << 18) + 2
        self.name = a.wing.NAME
        self.snap = dict(m_targetUnitFlags=111,m_timer=0,m_tag=self.word,m_snapshotUnitLink=64,
                         m_snapshotControlPlayerId=1,m_snapshotUpkeepPlayerId=1,
                         m_snapshotPoint=dict(x=1234,y=2345,z=4096))
        self.view = {(0,(1234,2345,4096))}
        self.grid = bytearray(80)
        pack_into("<II",self.grid,8,2,2)

    def evaluate(self, *, alive=True, selection=64, alias=False):
        row = dict(_gameloop=100,_userid=dict(m_userId=0),m_target=self.snap)
        def live(word,t,owner):
            if alive and word == self.word and t == 100 and owner == 1:
                return self.name,(1,1)
        names = {self.name,"HeroOther"} if alias else {self.name}
        return a.admit(row,live,{self.name:470},{(self.word,100):self.view},{self.name:{64}},
                       {64:names},{self.name:{selection}},self.grid)

    def test_detached_target_needs_no_command_key(self):
        name,peer,result = self.evaluate()
        self.assertEqual(name,self.name)
        self.assertFalse(peer)
        self.assertEqual(result,dict(self.snap,m_tag=(173 << 22)+2,m_snapshotUnitLink=470))
        self.view.add((2,(1234,2345,4096)))
        self.assertTrue(self.evaluate()[1])

    def test_matched_peer_does_not_override_conflicting_issuer(self):
        self.view.add((2,(1234,2345,4096)))
        for uid in (0,2,3):
            bad = uid,(1235,2345,4096)
            self.view.add(bad)
            self.assertIsNone(self.evaluate())
            self.view.remove(bad)

    def test_generation_life_and_source_links(self):
        self.assertIsNone(self.evaluate(alive=False))
        self.assertIsNone(self.evaluate(selection=63))
        self.assertIsNone(self.evaluate(alias=True))
        self.snap["m_tag"] += 1
        self.assertIsNone(self.evaluate())

    def test_flags_owners_and_elevation(self):
        for key in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId","m_targetUnitFlags","m_timer"):
            self.snap[key] += 1
            self.assertIsNone(self.evaluate())
            self.snap[key] -= 1
        for z in (0,4097,4114):
            self.snap["m_snapshotPoint"]["z"] = z
            self.view = {(0,(1234,2345,z))}
            self.assertIsNone(self.evaluate())

    def test_packed_field_edges_and_signed_heights(self):
        protocol = a.hero.target_protocol()
        for x,y,z in ((0,0,-(1<<31)),((1<<20)-1,(1<<20)-1,(1<<31)-1),(723,8129,-203)):
            for owner in (0,1,7,15):
                snapshot = dict(self.snap,m_snapshotControlPlayerId=owner,m_snapshotUpkeepPlayerId=15-owner,
                                m_snapshotPoint=dict(x=x,y=y,z=z))
                raw = a.pack_target(snapshot)
                self.assertEqual(a.unpack_target(raw,protocol),snapshot)
                for bad in (raw[:-1],raw+b"\0",raw[:-1]+bytes([raw[-1]|4])):
                    with self.assertRaises(ValueError):
                        a.unpack_target(bad,protocol)

    def test_invalid_quantity(self):
        for key,value in (("m_timer",1),("m_targetUnitFlags",110),("m_snapshotControlPlayerId",None),
                          ("m_snapshotPoint",dict(x=1<<20,y=0,z=0))):
            with self.assertRaises(ValueError):
                a.pack_target(dict(self.snap,**{key:value}))

    def test_update_witnesses_are_build_and_role_specific(self):
        links = {f"H{i}":100+i for i in range(6)}
        refs = [dict(sha256=str(i),build=98858,snapshots=[]) for i in range(17)]
        refs[0]["snapshots"] = [((name,link,111,0),1) for name,link in links.items()]
        self.assertEqual(a.witnesses(refs,links)["H0"],dict(link=100,replays=1,updates=1))
        for bad in (("H0",101,111,0),("H0",100,110,0),("H0",100,111,1),("Other",100,111,0)):
            mutated = deepcopy(refs)
            mutated[0]["snapshots"][0] = bad,1
            with self.assertRaises(ValueError):
                a.witnesses(mutated,links)
        refs[0]["build"] = 98785
        with self.assertRaises(ValueError):
            a.witnesses(refs,links)

    def test_output_changes_rejected(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for raw,index in ((b"x",b"i"),(b"d",b"x")):
                (directory/"unit-targets.private.bin").write_bytes(raw)
                (directory/"unit-targets.private.jsonl").write_bytes(index)
                with self.assertRaisesRegex(ValueError,"Different target bytes"):
                    a.reverse(directory,{},b"d",b"i")


if __name__ == "__main__":
    unittest.main()
