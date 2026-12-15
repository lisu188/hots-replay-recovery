from unittest import TestCase
from unittest.mock import patch

from talent_inverse_98858 import flat, named_awards, predict
from initial_talent_tracker import stat
from talent_path_98785 import Choice


class SelectorRecoveryTests(TestCase):
    def setUp(self):
        self.tree = [Choice("One",1,1,()),Choice("Two",1,2,()),Choice("Three",1,3,()),
                     Choice("Four",2,1,()),Choice("Five",2,2,()),Choice("Six",2,3,()),
                     Choice("Next",2,4,("Three",))]

    def test_flat_for_two_different_tree_widths(self):
        self.assertEqual(flat(self.tree,2,"Next",["Three"]),(6,4))
        wide = [*self.tree[:3],Choice("Other",1,4,()),*self.tree[3:]]
        self.assertEqual(flat(wide,2,"Next",["Three"]),(7,4))

    def test_reject_ambiguous_prior_or_tier(self):
        for tree,tier,prior in ((self.tree,1,[]),(self.tree,2,[]),(self.tree,2,["One"]),
                                (self.tree+[self.tree[-1]],2,["Three"])):
            with self.assertRaises(ValueError):
                flat(tree,tier,"Next",prior)

    def test_wrong_owner_or_loop(self):
        with patch("talent_inverse_98858.history",return_value=(
                {8:(0,3)},{3:(0,"Test")},{3:[(0,1),(39,4)]})):
            inputs = [(17,12,8),(120,39,8)]
            first = stat(13,3,"Three")
            second = stat(40,3,"Next")
            tree = {"Test":self.tree}
            self.assertEqual(list(predict(inputs,tree,[first,second]))[-1],
                             (120,3,("Test",6,2,4,"Next")))
            for changed in (stat(39,3,"Next"),stat(40,4,"Next"),stat(40,3,"FiveX")):
                with self.assertRaises(ValueError):
                    list(predict(inputs,tree,[first,changed]))
            with self.assertRaises(ValueError):
                list(predict([(17,12,8),(120,38,8)],tree,[first,stat(39,3,"Next")]))
            with self.assertRaises(ValueError):
                named_awards([first,first])
