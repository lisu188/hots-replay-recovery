from dataclasses import replace
from struct import pack
from unittest import TestCase

from terrain_floor_98858 import Sample, SyncTerrain, blend, learn, score, vertices


def small(data):
    header=pack("<4s15I",b"SMAP",102,2,2,0,0,0,4096,4096,4096,0,0,0,0,0,0)
    return SyncTerrain(header+b"".join(pack("<HH",*row) for row in data))


class TerrainFloor(TestCase):
    def test_vertex_filter_and_layout(self):
        items=[(1975,1),(1900,1),(2000,1),(2047,1)]
        original=small(items)
        self.assertEqual(vertices(original,4095,0),(31600,30400,32000,32752))
        for x,y in ((-1,0),(0,-1),(4096,0),(0,4096)):
            self.assertIsNone(vertices(original,x,y))
        for i in range(4):
            for bad in ((32768,1),(2000,0),(1975,2)):
                changed=list(items)
                changed[i]=bad
                self.assertIsNone(vertices(small(changed),0,0))
        with self.assertRaises(ValueError):
            vertices(original,0,False)

    def test_clipping_and_rounding_order(self):
        samples=(35968,36016,35520,35856)
        point=(2259,3631)
        self.assertEqual(blend(samples,*point),35737)
        self.assertEqual(blend(samples,*point,35840),35864)
        self.assertEqual(blend(samples,*point,35840,reverse=True),35865)
        self.assertEqual(blend(samples,*point,35840,late=True),35865)
        self.assertEqual(max(35840,blend(samples,*point)),35840)
        self.assertEqual(blend(samples,0,0,35840),35968)

    def test_independent_estimate_demands_clean_multiple_coordinates(self):
        sample=Sample("WizardMinion",27,100,200,24680,(20800,21952,22848,23424))
        extra=replace(sample,x=103)
        for ambiguous in ([],[sample,sample],[sample,replace(extra,z=24681)],
                          [sample,replace(extra,name="HeroBarbarian")]):
            with self.assertRaises(ValueError):
                learn(ambiguous)
        other=replace(sample,x=106,name="HeroFaerieDragon",z=28776)
        self.assertEqual(learn([sample,extra,other]),(24680,2,2))
        cases=[sample,extra,other,replace(sample,x=612,z=24681)]
        result=score(cases,24680)
        self.assertEqual(result["scores"]["before"],3)
        self.assertEqual(result["scores"]["cases"],4)
        self.assertEqual(result["residuals"],{"WizardMinion/+1":1})
        self.assertEqual(result["by_role"]["primary"]["matched"],1)

    def test_uninformative_points_are_never_confirmation(self):
        s=Sample("FootmanMinion",105,100,200,32000,(32000,)*4)
        self.assertFalse(score([s],31744)["scores"])
