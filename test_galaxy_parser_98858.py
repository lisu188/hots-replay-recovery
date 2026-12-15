from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from galaxy_parser_98858 import Grammar, IDENTIFIERS, alternatives, parse, scan, tokens


class ParserTests(TestCase):
    def test_longest_match_and_backtrack(self):
        # A, AB and B are accepted. ABB consumes one extra byte before backing up.
        trans = [380]*512
        owners = [-1]*512
        for state,c,dest in ((0,65,1),(0,66,2),(1,66,3),(3,66,4)):
            i = 100*state+c
            owners[i],trans[i] = state,dest
        t = dict(base=[0,100,200,300,400],default=[380]*5,check=owners,
                 next=trans,accept=[0,0,1,2,3,3],select=[11,12,13])
        self.assertEqual(list(scan(b"ABBABA",t)),[(0,13,b"AB"),(2,12,b"B"),
                                                   (3,13,b"AB"),(5,11,b"A")])
        with self.assertRaises(ValueError):
            list(scan(b"C",t))

    def test_token_classes(self):
        self.assertEqual(alternatives(64,b"name",{}),IDENTIFIERS)
        self.assertEqual(alternatives(94,b"+",{}),(43,))
        for r,w in ((90,b"bad"),(94,b"\xff"),(69,b"'a'"),(94,b"")):
            with self.assertRaises(ValueError):
                alternatives(r,w,{})

    def test_default_reduction_and_goto(self):
        # State 1 always reduces a one-symbol production. State 3 accepts EOF.
        t = dict(translate=[0,1],action=[-318,-318,-318,0],match=[0,-1]+[-1]*865,
                 dispatch=[2,0]+[0]*865,fallback=[0,99,0,0],width=[0]*99+[1],
                 lhs=[0]*99+[116],goto=[4],default_goto=[3])
        grammar = Grammar(t)
        self.assertEqual(grammar.advance((0,1),0),((),(99,)))
        self.assertIsNone(grammar.advance((0,1),1))
        t["dispatch"][0]=-210
        self.assertIsNone(grammar.advance((0,1),0))
        t["dispatch"][0]=0
        self.assertIsNone(grammar.advance((0,1),0))

    def test_include_cycle(self):
        def reader(raw,_):
            yield 0,54,b"include"
            yield 8,70,b'"TriggerLibs/One"'
        files = {"one.galaxy":"member"}
        visits = []
        with patch("galaxy_parser_98858.scan",reader):
            stream = list(tokens("root",files,{},visits,Counter()))
            self.assertEqual([x[-1] for x in visits],[True,False])
            self.assertEqual([r for _,_,r,_ in stream],[54,70,54,70,-1])
            with self.assertRaises(ValueError):
                list(tokens("root",{}, {},[],Counter()))

    def test_reject_ambiguous_production_even_after_merge(self):
        stream = [("root",1,64,b"symbol"),("root",1,-1,b"")]
        with patch("galaxy_parser_98858.tokens",return_value=iter(stream)), \
             patch.object(Grammar,"advance",side_effect=lambda s,a: ((1,),(7,) if a==258 else ())):
            with self.assertRaisesRegex(ValueError,"Ambiguous"):
                parse("",{}, {},{})
