"""Synthetic tests of conditional first use and unknown link positions."""
from itertools import product
import unittest

from galaxy_interleaving_98858 import class_masks,initializer,sequence,summarize


class Interleaving(unittest.TestCase):
    def test_mask_enumeration(self):
        for classes in ((16,16),(11,16,19,16,22),(16,17,16,16,11,16),(),(11,19)):
            expected = [0]*len(classes)
            for keep in product((False,True),repeat=classes.count(16)):
                flags = iter(keep)
                present = [k for k in classes if k!=16 or next(flags)]
                for i,k in enumerate(present+[0]*(len(classes)-len(present))):
                    expected[i] |= 1<<k
            self.assertEqual(class_masks(classes),expected)
        with self.assertRaises(ValueError):
            class_masks([17,15])

    def test_distinct_site_and_cached_argument(self):
        events = [('event',b'x'),('event',b'x'),('init',b'x'),('hook',b''),('hook',b'x')]
        s,_ = sequence(events,('init','event','hook'),False)
        shared,_ = sequence(events,('init','event','hook'),False,True)
        self.assertEqual(s,bytes([17])*2399)
        self.assertEqual(shared,bytes([17])*2397)

    def test_callback_in_middle(self):
        events = [('global',('a','unitgroup')),('callback',b'a'),('global',('link','soundlink')),
                  ('global',('b','timer')),('callback',b'b')]
        low,s = sequence(events,('callback',),False)
        high,_ = sequence(events,('callback',),True)
        self.assertEqual(low[2396:],bytes([22,17,19,17]))
        self.assertEqual(high[2396:],bytes([22,17,16,19,17]))
        self.assertEqual(summarize(low,s)['differs_from_globals_first'],2)

    def test_cached_site_precedes_first_constructor_in_loop(self):
        sample = '''void libX_InitVariables () {
    int i;
    if (libX_InitVariables_completed) {
        return;
    }
    libX_InitVariables_completed = true;
    for (i = 0; i <= 1; i += 1) {
        a[i] = SoundLink("EditorDefaultSound", -1);
        t[i] = TimerCreate();
    }
}'''
        decl = {('','a'):('soundlink',['2']),('','t'):('timer',['2'])}
        self.assertEqual(initializer('X',sample,decl,{}),[
            ('init',b'EditorDefaultSound'),('global',('a[0]','soundlink')),('global',('t[0]','timer')),
            ('global',('a[1]','soundlink')),('global',('t[1]','timer'))])
        for bad in (sample.replace('return;','break;'),sample.replace('i += 1','i += 2'),
                    sample.replace('TimerCreate();','TimerCreate(); return;')):
            with self.assertRaises(ValueError):
                initializer('X',bad,decl,{})


if __name__=="__main__":
    unittest.main()
