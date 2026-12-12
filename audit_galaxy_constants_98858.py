"""Read-only, instruction-level cross-check of one 98348 Galaxy registration caller."""
import argparse
import json
import re
import struct
from collections import Counter
from hashlib import sha256
from pathlib import Path

from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check
from verify_dispatch_group_native import TEXT_RVA

START, FIRST, END = 0xAEEAA0, 0xAEEAD7, 0xB0D7D0
STRING, INTEGER = 0xAEE9E0, 0xAEEA40
PREFIX = "0472cfbeb4d1a67a3a9f9dbba615cf72b4daf40b2e25fa95dd969bb2375205e3"
BLOCK = "084f21ea51ade4557c5e45d7ca46d105c15ef894954717c1e4a657252c60552e"
UNRELATED = {b'c_armorLevelMax', b'c_armorLevelMin', b'c_fneg_max', b'c_fpos_max'}


def rip(addr, raw, width=4):
    return addr + len(raw) + int.from_bytes(raw[-width:], "little", signed=True)


def listing(lines, base, expected):
    cursor = START
    for line in lines:
        region, location, opcode, disassembly = line.split("\t", 3)
        if int(region.split(':')[-1], 16) - base != START:
            continue
        rva = int(location.split(':')[-1], 16) - base
        raw = bytes.fromhex(opcode)
        check(rva == cursor and 1 <= len(raw) <= 15, "IDA gap, overlap or width")
        check(raw == expected[rva-START:rva-START+len(raw)], "IDA bytes differ from independent text")
        yield rva, raw, disassembly.split()[0]
        cursor += len(raw)
    check(cursor == START + len(expected), "Incomplete listing")


def body(rows):
    prefix = rows[:14]
    check([len(b) for _, b, _ in prefix] == [4,7,5,5,5,5,4,2,2,2,2,5,2,5], "Entry instruction boundaries")
    check([m for _, _, m in prefix] == "sub lea lea call lea call mov test jz test jz mov xor call".split(),
          "Unexpected entry instructions")
    check(sha256(b"".join(b for _, b, _ in prefix)).hexdigest() == PREFIX, "Entry bytes changed")
    check([rip(r,b,1) for r,b,m in prefix if m == 'jz'] == [FIRST,FIRST], "Entry jumps")
    check([rip(r,b) for r,b,m in prefix if m == 'call'] == [0x280490,0x2010880,0x27F850], "Entry calls")
    check(rows[-2:] == [(END-5, bytes.fromhex('4883c438'), 'add'), (END-1, b'\xc3', 'retn')], "Exit")
    return rows[14:-2]


def decode(rows):
    """Recognize only complete argument writes and direct calls. Reset all registers at each call."""
    regs, stores, count = {}, [], 0
    for addr, b, m in rows:
        def form(op, width, mnemonic):
            return len(b) == width and b.startswith(bytes.fromhex(op)) and m == mnemonic

        if form('e8',5,'call'):
            target = rip(addr,b)
            check(set(regs) == {'rcx','edx','r8'} and target in (STRING,INTEGER), "Missing argument or unexpected callee")
            check(regs['r8'][0] == target, "R8 form disagrees with callee")
            check(stores == ([(36,10),(32,4),(40,2989)] if not count else []), "Unexpected stack setup")
            check(count or target == STRING, "First registration has different stack setup")
            yield regs['rcx'], regs['edx'], target, regs['r8'][1]
            regs.clear()
            stores.clear()
            count += 1
            continue
        if not count and (form('c74424',8,'mov') or form('48c74424',9,'mov')):
            check((len(b) == 9) == (b[-5] == 40), "Stack operand width")
            stores.append((b[-5],int.from_bytes(b[-4:],'little')))
            continue
        if form('488d0d',7,'lea'):
            key, value = 'rcx', rip(addr,b)
        elif form('4c8d05',7,'lea'):
            key, value = 'r8', (STRING, rip(addr,b))
        elif form('ba',5,'mov'):
            key, value = 'edx', int.from_bytes(b[1:],'little')
        elif form('41b8',6,'mov'):
            key, value = 'r8', (INTEGER, int.from_bytes(b[2:],'little'))
        elif form('4533c0',3,'xor'):
            key, value = 'r8', (INTEGER,0)
        elif form('418d50',4,'lea') and regs.get('r8') == (INTEGER,0):
            key, value = 'edx', int.from_bytes(b[-1:],'little',signed=True)
        elif (form('448d42',4,'lea') or form('448bc2',3,'mov')) and 'edx' in regs:
            disp = int.from_bytes(b[-1:],'little',signed=True) if len(b) == 4 else 0
            key, value = 'r8', (INTEGER, (regs['edx'] + disp) & 0xFFFFFFFF)
        else:
            raise ValueError(f'Unexpected instruction or dependency at RVA {addr:X}')
        check(key not in regs, "Duplicate argument")
        regs[key] = value
    check(count and not regs and not stores, "Unterminated registration")


def ordered(block, first, calls):
    entries = [(first + m.start(),m[0][:-1]) for m in re.finditer(rb'[^\0]+\0',block)]
    names = [(p,s) for p,s in entries if s.startswith(b'c_')]
    check([(p,len(s)) for p,s in names] == [(p,n) for p,n,_,_ in calls], "Name order or EDX length")
    check(len(set(s for _,s in entries)) == len(entries), "Duplicate literal in contiguous block")
    check(all(re.fullmatch(rb'c_\w+',s) for _,s in names), "Unexpected name")
    inline = {p for p,s in entries if not s.startswith(b'c_')}
    values = {v for _,_,t,v in calls if t == STRING}
    check({v for v in values if first <= v < first+len(block)} == inline, "Inline value coverage")
    return {s for _,s in names}, inline, values


def rdata(img):
    _, start, size, _, raw = img.section('.rdata')
    return start, img.read(start,min(size,raw))


def audit(old, text, latest, tsv):
    pe = Image(pinned(old,OLD_PE))
    code = pinned(text,TEXT)
    new = Image(pinned(latest,LATEST))
    nt, = struct.unpack_from('<I',pe.raw,60)
    start, size = struct.unpack_from('<II',pe.raw,nt+24+136)
    bounds = [(a,b) for a,b,_ in struct.iter_unpack('<III',pe.read(start,size)) if a < END and b > START]
    check(bounds == [(START,END)], "Unexpected overlapping unwind entries")
    reference = code[START-TEXT_RVA:END-TEXT_RVA]
    rows = list(listing(tsv.read_text(encoding="utf-8").splitlines(),pe.base,reference))
    check(len(rows) == 22635 and len(reference) == END-START, "Incomplete caller")
    label = rip(*rows[1][:2])
    check(pe.read(label,17) == b'TriggerConstants\0', "Wrong subsystem")
    calls = list(decode(body(rows)))
    counts = Counter(t for _,_,t,_ in calls)
    check(counts == {STRING:2396,INTEGER:3258}, "Call population changed")
    first = calls[0][0]
    end = calls[-1][0] + calls[-1][1] + 1
    old_base, before = rdata(pe)
    new_base, after = rdata(new)
    block = pe.read(first,end-first)
    check(sha256(block).hexdigest() == BLOCK and before.find(block) == first-old_base, "Source name block")
    at = after.find(block)
    check(at >= 0 and after.find(block,at+1) == -1, "Current name block absent or ambiguous")
    names, inline, values = ordered(block,first,calls)
    for section in (before,after):
        all_names = re.findall(rb'(?<=\0)c_\w+(?=\0)',section)
        check(len(all_names) == len(set(all_names)) and set(all_names) == names | UNRELATED, "Other c_ names")
    strings = set(after.split(b'\0'))
    shifted = 0
    for ptr in values:
        offset = ptr-old_base
        check(0 < offset < len(before) and before[offset-1] == 0, "Invalid source literal pointer")
        s, nul, _ = before[offset:offset+256].partition(b'\0')
        check(nul and s and s in strings, "Source literal missing from newer data")
        shifted += not after.startswith(s+b'\0',offset)
    check((len(names),len(inline),len(values),shifted) == (5654,1942,2187,8), "String census")
    return dict(schema="galaxy-caller-audit-98858-v1", pe98348=OLD_PE, text98348=TEXT, pe98858=LATEST,
                caller_rva=[hex(START),hex(END)], caller_sha256=sha256(reference).hexdigest(),
                on_disk_old_code_equal=pe.read(START,END-START)==reference, instructions=len(rows),
                code_bytes=len(reference), entry_calls=3, entry_jz_destinations=[hex(FIRST)]*2,
                registration_branches=0, direct_calls_by_rva={hex(t):n for t,n in counts.items()},
                names=len(names), ordered_lengths_checked=len(calls), extra_c_names_outside_block=len(UNRELATED),
                block_rva_98348=hex(first), block_rva_98858=hex(new_base+at), block_sha256=BLOCK,
                block_bytes=len(block), distinct_string_arguments=len(values), inline=len(inline),
                external=len(values-inline), literal_at_different_section_offset=shifted,
                verified_98858_function=False, verified_execution=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('pe98348','text98348','pe98858','constants_tsv'):
        parser.add_argument(name,type=Path)
    print(json.dumps(audit(*vars(parser.parse_args()).values()),indent=2,sort_keys=True))
