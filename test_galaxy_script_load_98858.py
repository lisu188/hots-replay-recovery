from collections import Counter
import re
from struct import pack
import unittest
from unittest.mock import patch
from zlib import crc32

from galaxy_parser_98858 import tokens
from galaxy_script_load_98858 import acceptance_order, compose, norm, player_alignment, wrapper


def crc_table():
    table = []
    for i in range(256):
        x = i
        for _ in range(8):
            x = (x>>1) ^ (0xedb88320 if x&1 else 0)
        table.append(x)
    for i in range(768):
        x = table[i]
        table.append(table[x&255]^(x>>8))
    return table


def mock_scan(text,_):
    for item in re.finditer(rb'include ("[^"]+")',text):
        yield item.start(),54,b"include"
        yield item.start(1),70,item[1]


class ScriptLoadTests(unittest.TestCase):
    def test_exact_preamble(self):
        self.assertEqual(wrapper(False,0),b'include "TriggerLibs/natives"\r\ninclude "MapScript.galaxy"\r\n')
        self.assertEqual(wrapper(True,1).splitlines()[1:3],
                         [b'include "LibHGEN.galaxy"',b'include "TriggerLibs/Computer"'])
        for args in ((1,1),(False,-1),(False,17),(False,True)):
            with self.assertRaises(ValueError):
                wrapper(*args)

    @patch("galaxy_parser_98858.scan",mock_scan)
    def test_optional_library_and_sixteen_ai_slots(self):
        seen = []
        files = {"computer.galaxy":"\n","natives.galaxy":'include "TriggerLibs/AI"',"ai.galaxy":"",
                 "libhgen.galaxy":'include "LibHGen_h"',"libhgen_h.galaxy":'include "TriggerLibs/AI"'}
        list(tokens('include "TriggerLibs/natives"',files,None,seen,Counter(),norm(wrapper(True,16))))
        accepted = acceptance_order(set(files)|{"MapScript.galaxy"},seen)
        self.assertEqual(accepted,["natives.galaxy","ai.galaxy","libhgen.galaxy","libhgen_h.galaxy",
                                   "computer.galaxy","MapScript.galaxy"])
        self.assertEqual(sum(not fresh for *_,fresh in seen),17)

    @patch("galaxy_parser_98858.scan",mock_scan)
    def test_scope_and_wrapper_fail_closed(self):
        for top,files,program in (("",{},""),("",{},'include "LibHGEN.galaxy"'),
                ('include "MapScript.galaxy"',{},None),('include "LibHGen_h"',{"libhgen_h.galaxy":""},None),
                ("",{"MapScript.galaxy":""},'include "MapScript.galaxy"')):
            with self.assertRaises(ValueError):
                list(tokens(top,files,None,[],Counter(),program))

    def test_faulty_cache(self):
        valid = [("a",1,"b",True),("a",2,"b",False)]
        self.assertEqual(acceptance_order({"b"},valid),["b"])
        for rows in (valid[::-1],valid+valid,valid[:0],valid+[("a",3,"c",False)]):
            with self.assertRaises(ValueError):
                acceptance_order({"b"},rows)

    def test_composed_crcs(self):
        table = crc_table()
        blocks = {"map":b"alpha\r\n","extra":b"\r\n","lib":b"omega"}
        order = ["map","extra","lib"]
        seed = 0x13572468
        expected = crc32(b"".join(pack("<I",crc32(blocks[k])) for k in order),seed)
        result = compose(table,order,blocks,seed)
        self.assertEqual(int(result["script"],16),expected)
        self.assertEqual(int(result["word"],16),crc32(pack("<I",expected)))
        self.assertNotEqual(result["word"],compose(table,order[::-1],blocks,seed)["word"])
        plain = {k:norm(v).encode() for k,v in blocks.items()}
        self.assertNotEqual(result["word"],compose(table,order,plain,seed)["word"])

    def test_unsupported_streams(self):
        for body in (b"aa\0",b"a\rb"):
            with self.assertRaises(ValueError):
                norm(body)
        for ids,blocks in ((["a","a"],{"a":b"a"}),(["a"],{"a":b""}),(["b"],{"a":b"x"})):
            with self.assertRaises(ValueError):
                compose(crc_table(),ids,blocks)

    def test_controller_join(self):
        lobby = [dict(m_userId=i,m_control=2) for i in range(10)]+[{} for _ in range(6)]
        rows = [dict(m_playerId=i+1,m_slotId=9-i,m_userId=9-i,m_type=1) for i in range(10)]
        self.assertEqual(player_alignment(rows,lobby),10)
        for key,bad in (("m_type",2),("m_userId",None),("m_userId",1),("m_slotId",16),("m_slotId",True)):
            with self.assertRaises(ValueError):
                player_alignment([dict(rows[0],**{key:bad}),*rows[1:]],lobby)
        with self.assertRaises(ValueError):
            player_alignment(rows,[dict(lobby[0],m_control=1),*lobby[1:]])
