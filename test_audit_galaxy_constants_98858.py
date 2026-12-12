"""Synthetic instruction and name-block tests. No executable files are needed."""
import unittest

from audit_galaxy_constants_98858 import INTEGER, START, STRING, decode, listing, ordered


def op(raw, verb='mov'):
    return 0, bytes.fromhex(raw), verb


def call(target):
    return 0, b'\xe8'+(target-5).to_bytes(4,'little'), 'call'


NAME = op('488d0d01000000','lea')
LENGTH = op('ba03000000')
SPECIAL = [op('4c8d0502000000','lea'),op('c74424240a000000'),LENGTH,
           op('c744242004000000'),NAME,op('48c7442428ad0b0000'),call(STRING)]
NORMAL = [LENGTH,NAME,op('448d42fb','lea'),call(INTEGER)]


class GalaxyCaller(unittest.TestCase):
    def reject(self, rows):
        with self.assertRaises(ValueError):
            list(decode(rows))

    def test_signed_displacement_and_stack(self):
        self.assertEqual(list(decode(SPECIAL+NORMAL)),[(8,3,STRING,9),(8,3,INTEGER,0xFFFFFFFE)])
        self.reject(SPECIAL[1:])
        self.reject(SPECIAL[:1]+SPECIAL[2:])
        self.reject(SPECIAL+SPECIAL)

    def test_indirect_call_branch_and_tail(self):
        for extra in [op('ffe0','jmp'),op('7410','jz'),op('ff10','call'),op('c3','retn'),op('ba03000000eb00')]:
            self.reject(SPECIAL+NORMAL[:1]+[extra]+NORMAL[1:])
        self.reject(SPECIAL+NORMAL[:-1])

    def test_wrong_helper_and_prior_register_reuse(self):
        for helper in (0x1234,STRING):
            self.reject(SPECIAL+NORMAL[:-1]+[call(helper)])
        self.reject(SPECIAL+NORMAL[1:])
        self.reject(SPECIAL+[LENGTH]+NORMAL)

    def test_r8_zero_then_length(self):
        rows = [op('4533c0','xor'),op('418d5003','lea'),NAME,call(INTEGER)]
        self.assertEqual(list(decode(SPECIAL+rows))[-1],(8,3,INTEGER,0))
        self.reject(SPECIAL+rows[1:])

    def test_listing_coverage(self):
        row = f's:{START:X}\ts:{START:X}\tc3\tretn'
        self.assertEqual(list(listing([row],0,b'\xc3')),[(START,b'\xc3','retn')])
        for rows,ref in [([row,row],b'\xc3\xc3'),([row],b'\xc3\xc3'),([row],b'\xcb')]:
            with self.assertRaises(ValueError):
                list(listing(rows,0,ref))

    def test_name_sequence_length_and_literal_coverage(self):
        data = b'c_a\0foo\0c_b\0'
        first, second = (8,3,STRING,12), (16,3,INTEGER,0)
        self.assertEqual(ordered(data,8,[first,second])[1],{12})
        for rows in [[second,first],[first],[(8,4,STRING,12),second],[(8,3,STRING,13),second]]:
            with self.assertRaises(ValueError):
                ordered(data,8,rows)


if __name__ == '__main__':
    unittest.main()
