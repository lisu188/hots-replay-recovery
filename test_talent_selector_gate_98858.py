from dataclasses import replace
from unittest import TestCase
from talent_path_98785 import Choice
from talent_selector_gate_98858 import EMPTY, allowed, dependencies, purchase


class TalentGateTests(TestCase):
    def setUp(self):
        self.items = [Choice("T"+str(i),1+i//3,i%3+1,()) for i in range(6)]
        self.items.append(Choice("T6",2,4,("T0",)))
        self.mask = dict(level=4,enabled=6,thresholds=((1,1),(2,4)),exclusions=())
        self.before = (EMPTY,0)+(EMPTY,)*30

    def buy(self, index=6, tree=None, state=None, **changes):
        return purchase(tree or self.items,index,state or self.before,**dict(self.mask,**changes))

    def test_incoming_index_stored_at_tier(self):
        new = self.buy()
        self.assertEqual(new,self.before[:2]+(6,)+self.before[3:])
        self.assertEqual(self.before[2],EMPTY)
        self.assertIsNone(self.buy(state=new))
        self.assertIsNone(self.buy(index=len(self.items)))

    def test_column_and_prior_count(self):
        moved = list(self.items)
        moved[5] = replace(moved[5],column=4)
        moved[6] = replace(moved[6],column=3)
        self.assertEqual(self.buy(tree=moved),self.buy())
        wider = moved[:3]+[Choice("extra",1,4,())]+moved[3:]
        self.assertEqual(self.buy(index=7,tree=wider)[2],7)

    def test_tier_rules(self):
        self.assertIsNone(self.buy(level=3))
        self.assertIsNone(self.buy(enabled=2))
        self.assertIsNone(self.buy(thresholds=((1,1),)))
        self.assertIsNone(self.buy(thresholds=((2,5),(2,4))))
        empty = (EMPTY,)*32
        self.assertIsNone(self.buy(index=5,state=empty))
        self.assertIsNotNone(self.buy(index=5,state=empty,enabled=4))
        self.assertIsNotNone(self.buy(index=5,state=empty,thresholds=((2,4),)))
        self.assertFalse(allowed(4,32,EMPTY,[(2,4)],empty))

    def test_prior_talents_and_exclusions(self):
        self.assertIsNone(self.buy(state=(EMPTY,1)+(EMPTY,)*30))
        self.assertIsNone(self.buy(exclusions=(("T0",),)))
        self.assertIsNotNone(self.buy(exclusions=((),("T0","T1"))))
        self.assertTrue(dependencies(["q"],[["q","b"],[]],{"q"}))
        self.assertFalse(dependencies([],[["a"],["q"]],{"q"}))
        self.assertFalse(dependencies(["b","q"],[],{"q"}))
        self.assertIsNone(self.buy(state=(EMPTY,1,EMPTY,0)+(EMPTY,)*28))
