from unittest import TestCase

from ability_retention_98858 import CALLBACKS, CLASSES, COUNTS, SPANS, decision, validate
from replay_command_manager_98858 import state_write


class RetentionTests(TestCase):
    def test_explicit_descriptor_checks_precede_hold(self):
        for slot in (0,1,2,3):
            self.assertEqual(decision(0x80100,9,slot,usable=False),(False,None))
            self.assertEqual(decision(0x80100,9,slot,active=False),(True,None))
        self.assertEqual(decision(0x80100,None,0),(False,None))
        self.assertEqual(decision(0x80100,9,255),(False,None))
        self.assertEqual(decision(0x80110,None,255),(True,None))
        self.assertEqual(decision(0x140,9,0),(True,None))

    def test_implicit_precedence(self):
        self.assertEqual(decision(0x80108,None,0),(True,None))
        self.assertEqual(decision(0x10a,None,0),(True,3))
        self.assertEqual(decision(0x148,None,0),(True,3))
        for mode in (0x80108,0x10a,0x148):
            self.assertEqual(decision(mode,None,0,active=False),(False,None))

    def test_default_callback_and_only_retained_slots(self):
        for k in range(len(CLASSES)):
            for slot in range(COUNTS[k]+1):
                expected = None if slot in CALLBACKS.get(k,()) else False
                for flags in (0x100,0x100100):
                    self.assertIs(decision(flags,k,slot)[0],expected)
                self.assertEqual(decision(0x100,k,slot,enabled=False),(False,None))
        self.assertEqual(decision(0x100,19,0),(False,None))

    def test_attack_results(self):
        for slot,shape in enumerate((3,2,2)):
            self.assertEqual(decision(0x100,5,slot,enabled=True,context_bit=True),(True,shape))
            self.assertEqual(decision(0x100,5,slot,context_bit=False),(False,None))
        self.assertEqual(decision(0x100,5,0,context_bit=True),(None,None))

    def test_effect_and_move(self):
        self.assertEqual(decision(0x100100,9,0,enabled=True,context_bit=True),(True,2))
        self.assertEqual(decision(0x100,9,0,enabled=True,context_bit=False),(False,None))
        self.assertEqual(decision(0x100,9,1,enabled=True,context_bit=True),(False,None))
        self.assertEqual(decision(0x100,12,0,enabled=True,context_bit=True),(None,None))
        for x in range(256):
            result=decision(0x100,12,0,enabled=True,context_bit=True,second=x)
            self.assertEqual(result,(True,2) if x<=2 else (False,None))

    def test_redirect_is_not_inferred(self):
        self.assertEqual(decision(0x100,15,0,enabled=True),(None,None))
        self.assertEqual(decision(0x100,15,0,enabled=True,redirect_result=(True,3)),(True,3))
        self.assertEqual(decision(0x100,15,0,redirect_result=(True,3)),(None,None))
        self.assertEqual(decision(0x100,15,0,redirect_result=(False,None)),(False,None))

    def test_retirement_occurs_after_dispatch(self):
        for flags,active,marked in ((0x100,False,True),(0x80100,True,False)):
            keep,_=decision(flags,8,0)
            self.assertEqual(state_write(False,False,True,True,keep),(active,marked,1))

    def test_incomplete_or_unrecognized_input(self):
        self.assertEqual(len(SPANS),69)
        for q,p in zip(SPANS,SPANS[1:]):
            self.assertLessEqual(q[1],p[0])
        with self.assertRaisesRegex(ValueError,"retention code"):
            validate(b"")
        with self.assertRaises(ValueError):
            decision(0x100,12,256)
