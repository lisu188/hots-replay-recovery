"""Audit the 98348 save prefix and compare it with the fast checksum inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
from zlib import crc32

from verify_sync_history_cadence import native, need, TEXT_BASE

# RVA, exclusive end, digest prefix. Full file checks precede these local checks.
WINDOWS = (
    (0x975cf0, 0x976085, '87d1e6901f4eb626f09aa42e'),
    (0x976320, 0x97663b, '70a4ffb3ee71688a3d7df433'),
    (0x977910, 0x97792d, 'd4c274f6b76663caf90b3125'),
    (0x97db59, 0x97db9d, 'ac8f86bce64669f7072d07d7'),
    (0x9795f0, 0x97961f, '94be61c1c4a59b0cb5465531'),
    (0x9873b3, 0x9873e8, '4f73d3e265e1581312ba0c46'),
    (0x985bbf, 0x985bf2, 'baa818648d28d9d70ee76d9c'),
)
WORLD, LOW, HIGH, CONTEXT = 0x34f01d0, 0x32c4880, 0x32c2130, 0x2f3d130
# Reads of encoded low half, low key, high key, encoded high half.
READERS = {
    'restore': (0x975d27, 0x975d2d, 0x975d1c, 0x975d37),
    'save':    (0x976353, 0x976359, 0x97634d, 0x976363),
    'getter':  (0x9795f0, 0x9795f6, 0x9795fc, 0x979606),
    'reset':   (0x9873b3, 0x9873bb, 0x9873c1, 0x9873ca),
    'fast':    (0x985bbf, 0x985bcc, 0x985bd2, 0x985bdc),
}


def sensitivity(replacement):
    """Fixed-length CRC XOR differences, independent of the four other operands."""
    def sample(head, other):
        a,b,d,e = other
        slot = crc32(pack('<5I', a, b, head, d, e))
        return slot, crc32(pack('>BI284x', 72, slot))

    deltas = set()
    for i in [0, (1 << 128)-1] + [1 << j for j in range(128)]:
        other = unpack_from('<4I', i.to_bytes(16, 'little'))
        x = sample(0xffffffff, other)
        y = sample(replacement, other)
        deltas.add(tuple(a ^ b for a,b in zip(x,y)))
    need(len(deltas)==1, 'context-dependent CRC difference')
    slot, vector = deltas.pop()
    return dict(slot_xor=f'{slot:08x}', counted_vector_crc_xor=f'{vector:08x}')


def inspect(code):
    def match(a, op):
        need(code(a,len(op))==op, f'opcode {a:#x}')

    def target(a, op, dest):
        match(a, bytes.fromhex(op))
        p = a + len(op)//2
        need(p+4+unpack_from('<i', code(p,4))[0]==dest, f'reference {a:#x}')

    for a,b,digest in WINDOWS:
        need(sha256(code(a,b-a)).hexdigest().startswith(digest), f'window {a:#x}')
    match(0x97db59, bytes.fromhex('b910030000'))
    target(0x97db6b, 'e8', 0x977910)
    match(0x97791a, bytes.fromhex('33ffc701ffffffff48897904'))
    match(0x9873de, bytes.fromhex('c703ffffffff48897b04'))
    for a,op,dest in [(0x97db77,'8b05',LOW), (0x97db7f,'48890d',WORLD),
                      (0x97db86,'8905',WORLD), (0x97db91,'2b05',HIGH),
                      (0x97db97,'0105',WORLD+4)]:
        target(a,op,dest)
    match(0x97db7d, bytes.fromhex('33c1'))
    match(0x97db8c, b'\xb8')
    bias = unpack_from('<I', code(0x97db8d,4))[0]
    for lo,x,y,hi in READERS.values():
        target(lo,'8b05',WORLD)
        target(x,'3305',LOW)
        target(y,'8b0d',HIGH)
        target(hi,'8b05',WORLD+4)
        match(hi+6, b'\x05' + pack('<I', -bias & 0xffffffff) + b'\x03\xc8')
    match(0x97961c, bytes.fromhex('8b00c3'))
    for a in (0xdb9d14,0xdba022):
        target(a,'e8',0x9795f0)
        match(a+5, bytes.fromhex('89839c000000'))
    for a,op in [(0x975d16,'8905'), (0x97632f,'8b1d'), (0x983ca8,'890d'), (0x975559,'8b05')]:
        target(a,op,CONTEXT)
    for a in (0x975d0a,0x975d4b,0x975d67,0x975d7e,0x975d95):
        target(a,'e8',0x2717e0)
    for a in (0x976341,0x976380,0x976393,0x9763a6,0x9763b9):
        target(a,'e8',0x271d60)
    fields = []
    for r,w in zip((0x975d5c,0x975d73,0x975d8a,0x975da1),(0x97637d,0x976390,0x9763a3,0x9763b6)):
        match(r,b'\x89\x43')
        match(w,b'\x8b\x5f')
        need(code(r+2,1)==code(w+2,1),'mismatched save field')
        fields.append(code(r+2,1)[0])
    need(fields==[4,8,12,16], 'world header layout')
    target(0x975dab,'e8',0x976930)
    target(0x9763c7,'e8',0x976ea0)
    match(0x985d70, bytes.fromhex('8b07'))
    match(0x985db9, bytes.fromhex('8b4704'))
    return dict(first_saved_global=hex(CONTEXT), next_world_offsets=fields,
                encoded_world_pointer=hex(WORLD), pointer_readers=list(READERS),
                getter_destination_offset=0x9c, reset_word='ffffffff',
                fast_operand_index=2, verified_windows=len(WINDOWS))


def verify(pe, static):
    ref = native(pe,static)
    text = static.read_bytes()
    need(len(text)==36581376 and sha256(text).hexdigest()==ref['static_text'],'changed text')
    result = inspect(lambda a,n: text[a-TEXT_BASE:a-TEXT_BASE+n])
    return dict(build=ref['build'], pe_sha256=ref['pe'], text_sha256=ref['static_text'],
                header=result, synthetic_replacements={str(i):sensitivity(i) for i in (0,64)},
                sampled_ten_word=None, verified_98858_markers=0)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pe',type=Path)
    parser.add_argument('static',type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.pe,args.static),indent=2))
