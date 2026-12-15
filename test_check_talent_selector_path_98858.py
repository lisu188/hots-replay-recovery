from unittest import TestCase
from unittest.mock import patch

from check_talent_selector_path_98858 import reconstruct
from initial_talent_tracker import stat
from talent_path_98785 import Choice


class SelectorPathTests(TestCase):
    def setUp(self):
        self.tree = [Choice("One",1,1,()),Choice("Two",1,2,()),Choice("Three",1,3,()),
                     Choice("Four",2,1,()),Choice("Five",2,2,()),Choice("Six",2,3,()),
                     Choice("Next",2,4,("Three",)),Choice("After",3,1,())]
        self.steps = [(3,20,7,"Hero","Three","Three",1),(4,50,7,"Hero","Old","Next",2),
                      (5,60,7,"Hero","After","After",3)]
        self.history = ({7:(0,3)},{3:(0,"Hero")},{3:[(0,1),(50,4),(60,7)]})
        self.awards = [stat(t+1,3,original) for n,t,u,h,original,title,tier in self.steps]

    def project(self):
        with patch("check_talent_selector_path_98858.history",return_value=self.history):
            return reconstruct(self.awards,self.steps,{"Hero":self.tree},{c.talent for c in self.tree})

    def test_follow_index_and_dependency(self):
        indices,cells,stats = self.project()
        self.assertEqual(indices,{3:2,4:6,5:7})
        self.assertEqual(cells[4],(3,50,2,4,"Next"))
        self.assertEqual(stats,dict(stored=3))

    def test_late_level_blocks_successors(self):
        self.history[2][3][1] = (51,4)
        indices,_,stats = self.project()
        self.assertEqual(indices,{3:2})
        self.assertEqual(stats,dict(stored=1,gate=1,prior_gap=1))

    def test_ambiguity_or_requirement(self):
        self.tree.append(Choice("Next",4,1,()))
        self.assertEqual(self.project()[2],dict(stored=1,name_or_definition=1,prior_gap=1))
        self.tree.pop()
        self.tree[6] = Choice("Next",2,4,("Two",))
        self.assertEqual(self.project()[2],dict(stored=1,gate=1,prior_gap=1))

    def test_moved_tier_or_award(self):
        self.tree[6] = Choice("Next",3,4,())
        self.assertEqual(self.project()[2],dict(stored=1,different_tier=1,prior_gap=1))
        self.awards[1] = stat(51,3,"Next")
        with self.assertRaises(ValueError):
            self.project()
