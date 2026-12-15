"""Verify the conditional talent store from static 98348 instructions and three PE files."""
from argparse import ArgumentParser
import json
from pathlib import Path
from struct import unpack

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, locate, structure
from lift_protocol_98785 import Image
from literal_inputs_98785 import check, digest
from verify_dispatch_group_native import pinned

SITES = dict(consumer=0xb612d0,resolve=0xb0f160,copy=0x50b800,write=0xb10720,
             gate=0xb0e870,tier=0xb0e6e0,prereq=0xb10220,select=0xb0f1f0,record=0x94af40,
             ctor=0x1351460,prepare=0x94b560,send=0x8c0ef0,fields=0x50d57c,entry=0x505910,
             hero=0x505cf0,set_body=0x614460,owner=0x9d5080,prior_query=0xb0faa0,store_tier=0xb10934,field_init=0x509af0)
READ_WRITE = ((0x94b300,0x94b260),(0x94b400,0x94b360),(0x949e40,0x949da0))
FIELDS = {
    0x2bc5410:"SHeroTalentTree", 0x2bc5498:"CHero", 0x2b9e2d4:"Talent", 0x2bc3a00:"Tier",
    0x2bc54fc:"Column", 0x2bc5508:"PrerequisiteTalentArray", 0x2bc5520:"RestrictedTalentArray"
}
REGIONS = (
    (0xb0e6e0,0xb0e870,"b33eca961c0ffd59cb71300ca95b48713012fa7e86ee1bb7dcc85a9800f156a2"),
    (0xb0e870,0xb0eab2,"4a2689522c385b7609ef5bb2d94ab2db1d895060f66cad7f4d5a93d4a734c1f8"),
    (0xb10220,0xb104ae,"8501f7b9085eaaa140b9a2857f0e827b6f00ce1fe02638997cae8cdaf9742bf0"),
    (0xb10720,0xb109a8,"c47be8db1eabede48c66b9a1b9604622511ec58577f88f148863fb294b2b5cdb"),
    (0xb0f160,0xb0f1ef,"c1eb142fd40736749585ab8c12a33dfc1488a97b3ba9614eafca7a56c9f0c9d3"),
    (0x50b800,0x50b8f2,"f6fac6f3ef03d39f6cb15d03e44414f8b16452ca82b67bc0aa06023c9d8c8022"),
    (0x94b300,0x94b32b,"638d6fcbb0ced37538e2bbc3331c61c5933c0d539f3f11080a293ec15da9d87c"),
    (0xb612d0,0xb613b2,"a080ad410ef3ddda93dc277772a341fd3077d86464a3fe2c042bd780af1dc5f6"),
    (0xb0faa0,0xb0fcfc,"c40792d922d3d7034f30efea977799f61c7ccb8f6be31dfcf92b094db936d5a0"),
    (0x50d57c,0x50d776,"b6665ad53833711d540d0d088e187e1eaeb064b63ca66d3d756d59d1c879a0bd"),
)
EDGES = (
    (0xb0e723, "0f84", 0xb0e860),
    (0xb0e72c, "0f83", 0xb0e860),
    (0xb0e79f, "74", 0xb0e7da),
    (0xb0e7ca, "74", 0xb0e7d5),
    (0xb0e7d8, "74", 0xb0e816),
    (0xb0e7e4, "72", 0xb0e780),
    (0xb0e7f0, "74", 0xb0e816),
    (0xb0e80c, "74", 0xb0e850),
    (0xb0e814, "72", 0xb0e800),
    (0xb0e855, "75", 0xb0e816),
    (0xb0e98b, "77", 0xb0e9b1),
    (0xb0e9c4, "e8", 0x50b800),
    (0xb0ea82, "e8", 0xb10220),
    (0xb0ea89, "0f84", 0xb0e909),
    (0xb0ea9d, "e8", 0xb0e6e0),
    (0xb0eaa4, "0f84", 0xb0e909),
    (0xb102cf, "77", 0xb102fd),
    (0xb10310, "e8", 0x50b800),
    (0xb10348, "74", 0xb10377),
    (0xb10364, "e8", 0xb0faa0),
    (0xb1036b, "0f84", 0xb104a6),
    (0xb10375, "72", 0xb10350),
    (0xb10387, "74", 0xb103fe),
    (0xb103aa, "0f84", 0xb10495),
    (0xb103c8, "e8", 0xb0faa0),
    (0xb103eb, "0f85", 0xb104a3),
    (0xb103f9, "72", 0xb10390),
    (0xb1049e, "e9", 0xb103f1),
    (0xb104a9, "e9", 0xb10401),
    (0xb1077a, "e8", 0xb0e870),
    (0xb10890, "77", 0xb108b6),
    (0xb108c9, "e8", 0x50b800),
    (0xb10938, "e8", 0x94af40),
    (0xb1096a, "e8", 0xb10220),
    (0xb0f1a6, "76", 0xb0f1c6),
    (0xb0f1b8, "e8", 0x50b800),
    (0xb6139a, "e8", 0xb10720),
    (0xb0fb48, "77", 0xb0fba5),
    (0xb0fbb7, "e8", 0x50b800),
    (0xb0fc0a, "0f84", 0xb0fc9c),
    (0xb0fc76, "0f82", 0xb0faf0),
    (0x50d57c, "e8", 0x16038e0),
    (0x50d676, "488d05", 0x2b9e2d4),
    (0x50d698, "e8", 0x1601160),
    (0x50d6a9, "488d05", 0x2bc3a00),
    (0x50d6d2, "e8", 0x1601160),
    (0x50d6e3, "488d05", 0x2bc54fc),
    (0x50d708, "e8", 0x1601160),
    (0x50d719, "488d05", 0x2bc5508),
    (0x50d73e, "e8", 0x1601160),
    (0x50d74e, "488d05", 0x2bc5520),
    (0x50d771, "e8", 0x1601160),
)
OPERATIONS = {
    0xb61394: "8b5730",  # mov edx, [rdi+30h]
    0x50b82a: "8b4208",  # mov eax, [rdx+8]
    0x50b82d: "894108",  # mov [rcx+8], eax
    0x50b830: "8b420c",  # mov eax, [rdx+0Ch]
    0x50b837: "89410c",  # mov [rcx+0Ch], eax
    0xb0f1a0: "399800050000",  # cmp [rax+500h], ebx
    0xb0f1ad: "48c1e206",  # shl rdx, 6
    0xb0f1b1: "48039010050000",  # add rdx, [rax+510h]
    0xb102c9: "399900050000",  # cmp [rcx+500h], ebx
    0xb10300: "48c1e206",  # shl rdx, 6
    0xb10304: "48039110050000",  # add rdx, [rcx+510h]
    0xb1030b: "488d4c2430",  # lea rcx, [rsp+30h]
    0xb1033a: "8b7c2440",  # mov edi, [rsp+40h]
    0xb10341: "448b642438",  # mov r12d, [rsp+38h]
    0xb10350: "488b442450",  # mov rax, [rsp+50h]
    0xb10377: "8b4c2458",  # mov ecx, [rsp+58h]
    0xb10390: "488b442468",  # mov rax, [rsp+68h]
    0xb103b0: "498b4e10",  # mov rcx, [r14+10h]
    0xb103f3: "4983c718",  # add r15, 18h
    0xb103fe: "40b601",  # mov sil, 1
    0xb104a6: "4032f6",  # xor sil, sil
    0xb0fac1: "b820000000",  # mov eax, 20h
    0xb0fac6: "443bc8",  # cmp r9d, eax
    0xb0fad2: "440f47f8",  # cmova r15d, eax
    0xb0faf0: "418b1e",  # mov ebx, [r14]
    0xb0fb42: "399900050000",  # cmp [rcx+500h], ebx
    0xb0fba8: "48c1e206",  # shl rdx, 6
    0xb0fbac: "48039110050000",  # add rdx, [rcx+510h]
    0xb0fbe5: "0fb75040",  # movzx edx, word [rax+40h]
    0xb0fbf9: "0fb74840",  # movzx ecx, word [rax+40h]
    0xb0fc07: "663bd1",  # cmp dx, cx
    0xb0fc6a: "4983c604",  # add r14, 4
    0xb0fc73: "413bf7",  # cmp esi, r15d
    0xb0fc7c: "32c0",  # xor al, al
    0xb0fcf8: "b001",  # mov al, 1
    0xb0e985: "399900050000",  # cmp [rcx+500h], ebx
    0xb0e9b4: "48c1e206",  # shl rdx, 6
    0xb0e9b8: "48039110050000",  # add rdx, [rcx+510h]
    0xb0e9bf: "488d4c2430",  # lea rcx, [rsp+30h]
    0xb0ea8f: "448b4c2438",  # mov r9d, [rsp+38h]
    0xb0e714: "420fb6842840080000",  # movzx eax, byte [rax+r13+840h]
    0xb0e729: "83fd20",  # cmp ebp, 20h
    0xb0e794: "420fb68c2940080000",  # movzx ecx, byte [rcx+r13+840h]
    0xb0e7c6: "46390c83",  # cmp [rbx+r8*4], r9d
    0xb0e7d5: "833eff",  # cmp dword [rsi], 0FFFFFFFFh
    0xb0e7dd: "4883c604",  # add rsi, 4
    0xb0e804: "41392c91",  # cmp [r9+rdx*4], ebp
    0xb0e850: "41833caeff",  # cmp dword [r14+rbp*4], 0FFFFFFFFh
    0xb0e857: "443b6104",  # cmp r12d, [rcx+4]
    0xb0e85b: "0f93c3",  # setnb bl
    0xb10769: "48c1e107",  # shl rcx, 7
    0xb1088a: "399900050000",  # cmp [rcx+500h], ebx
    0xb108b9: "48c1e206",  # shl rdx, 6
    0xb108bd: "48039110050000",  # add rdx, [rcx+510h]
    0xb108c4: "488d4c2420",  # lea rcx, [rsp+20h]
    0xb108ef: "448b7c2428",  # mov r15d, [rsp+28h]
    0xb108fb: "48c1e705",  # shl rdi, 5
    0xb10902: "4d8d243f",  # lea r12, [r15+rdi]
    0xb10934: "42891ca0",  # mov [rax+r12*4], ebx
    0x50d581: "4c8be0",  # mov r12, rax
    0x50d685: "4533c9",  # xor r9d, r9d
    0x50d6b9: "41b908000000",  # mov r9d, 8
    0x50d6f2: "41b90c000000",  # mov r9d, 0Ch
    0x50d728: "41b910000000",  # mov r9d, 10h
    0x50d765: "41b928000000",  # mov r9d, 28h
}


EMPTY = 0xffffffff


def dependencies(required, groups, present):
    """B10220. Treat each B0FAA0 query as a supplied boolean fact."""
    return all(q in present for q in required) and not any(
        g and all(q in present for q in g) for g in groups)


def allowed(level, tier, enabled, thresholds, selected):
    """B0E6E0 on a resolved hero. The four input structures are explicit assumptions."""
    check(len(selected)==32 and all(type(i) is int and 0<=i<=EMPTY for i in selected),"Bad row")
    check(all(type(x) is int and 0<=x<=EMPTY for x in (level,enabled,tier)),"Bad tier arguments")
    if tier>=32 or not ((enabled>>tier)&1):
        return False
    rules = {}
    for key,lower in thresholds:
        check(0<=key<32 and 0<=lower<=EMPTY,"Bad threshold")
        rules.setdefault(key,lower)
    for k in range(tier):
        if (enabled>>k)&1 and k in rules and selected[k]==EMPTY:
            return False
    return tier in rules and selected[tier]==EMPTY and level>=rules[tier]


def purchase(tree, index, state, *, level, enabled, thresholds, exclusions):
    """Model the first store conditional on all other owner, catalog and admission checks."""
    check(type(index) is int and 0<=index<=EMPTY,"Bad selector")
    if index>=len(tree):
        return None
    cell = tree[index]
    # Restrict the model to resolved unique talent words. The native operation
    # compares 16-bit identifiers at +40, with FFFF used for a null pointer.
    present = {tree[v].talent for v in state[:min(32,cell.tier)] if 0<=v<len(tree)}
    if not dependencies(cell.requires,exclusions,present):
        return None
    if not allowed(level,cell.tier,enabled,thresholds,state):
        return None
    updated = list(state)
    updated[cell.tier] = index
    return tuple(updated)


def inspect_images(old,prior,latest,text):
    images = ((old,OLD,0),(prior,NEW,0),(latest,LATEST,0x3000))
    origins = [structure(*args) for args in images]
    a,b,c = origins
    middle,current = locate(a,b,SITES),locate(a,c,SITES)
    check(locate(b,c,middle)==current,"Inconsistent unwind neighborhoods")
    mapped = {k:[hex(item[k]) for item in (SITES,middle,current)] for k in SITES}
    validate(pinned(text,TEXT))
    labels = []
    for path,pin,delta in images:
        image = Image(pinned(path,pin))
        check(image.base==0x140000000,"Unexpected base")
        lo = 0x2b00000
        search = image.read(lo,0x130000)
        name = b"SHeroTalentTree\0"
        check(search.count(name)==1,"Ambiguous tree name")
        found = lo+search.index(name)
        shift = found-0x2bc5410
        for site,label,size in ((0x2bc5220,0x2bc5410,15),(0x2bc5360,0x2bc5498,5)):
            header = unpack("<QQ",image.read(site+shift,16))
            check(header==(image.base+label+shift,size),"Wrong descriptor name")
        for site,word in FIELDS.items():
            check(image.read(site+shift,len(word)+1)==word.encode()+b"\0","Wrong field "+word)
        # The reader has no unique unwind match.
        # Check both PE pointers from the method table at the recorded offsets.
        table = 0x26a77d0+delta
        read,write = (r-image.base for r in unpack("<QQ",image.read(table+0x20,16)))
        check((read,write)==READ_WRITE[len(labels)],"Unexpected event method pointers")
        labels.append(dict(tree=hex(found),event_table=hex(table),read=hex(read),write=hex(write)))
    return dict(images=[pin for _,pin,_ in images],text98348=TEXT,sites=mapped,
                metadata=labels,relative_targets=len(EDGES),regions=len(REGIONS),operations=len(OPERATIONS),
                instruction_builds=[98348],metadata_only=[98785,98858])


def validate(code):
    for start,end,expected in REGIONS:
        check(digest(code[start-TEXT_RVA:end-TEXT_RVA])==expected,f"Changed region {start:x}")
    for addr,pattern in OPERATIONS.items():
        check(code.startswith(bytes.fromhex(pattern),addr-TEXT_RVA),f"Changed instruction {addr:x}")
    for site,opcode,target in EDGES:
        op = bytes.fromhex(opcode)
        width = 1 if len(op)==1 and (0x70<=op[0]<0x80 or op[0]==0xeb) else 4
        start = site-TEXT_RVA
        check(code.startswith(op,start),f"Changed opcode {site:x}")
        end = start+len(op)+width
        rel = int.from_bytes(code[end-width:end],"little",signed=True)
        check(TEXT_RVA+end+rel==target,f"Changed destination {site:x}")


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("old","prior","latest","text","output"):
        cli.add_argument(name,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    record = inspect_images(**args)
    with out.open("xb") as f:
        f.write((json.dumps(record,sort_keys=True,indent=2)+"\n").encode())
    print(record["metadata"])
