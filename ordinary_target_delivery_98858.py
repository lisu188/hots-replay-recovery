"""Check static receiver paths for an admitted, unchanged unit target. Never execute a client."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from audit_ordinary_closures_98858 import audit, parent_rows
from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, locate, structure
from command_descriptor_history_98858 import descriptor
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import MODERN
from replay_command_manager_98858 import inspect as verify_listener
from unit_target_equality_98858 import inspect as verify_equality, same_tag
from verify_dispatch_group_native import pinned


SITES = dict(receiver=0xbf5e90,base=0x20320c0,new_submit=0x97a720,dispatch=0xbf5a30,route=0xa92d20,
             implicit=0xa931c0,keep=0x2031dd0,descriptor=0x202af70,form=0x2031c50,
             inspect_order=0xbf64b0, eligible=0x2031c20, setup=0xbf5bd0,
             assign_id=0x202ac50, first_id=0x97aae0, equality=0x63dc60, decisions=0xa91b50, per_object=0xa54910)
REGIONS = (
    (0xa92d20,0xa92e44,"d4a3b321e8e62d14f66ce8570b5609802a0986d463a5b8ca56c7f4e89b3838c2"),
    (0x20320c0,0x2032195,"727c457527cd1be53c758aa1061dc91514d835869246301569ca10bd5006b3f0"),
    (0xbf5e90,0xbf61f1,"4ef7d18c04086a30ccef3293783fc2a482ddff25628359d186afdffab77a27e7"),
    (0xbf5bd0,0xbf5c52,"5e1f291d3a541984958e1bfc31560b8cf95394e0af89152950965cf29cff56a1"),
    (0xbf5a30,0xbf5bc1,"9df01db52368b3df789b962ffb3f84d9757d6f08bcf54abe5403ce7f5da1020b"),
    (0x2031dd0,0x2031e97,"592c0ca0ea80e1246e9f4acbc0c9b11de0ec9019f76fb01cb1cd52db82f2877e"),
    (0x2031c20,0x2031c49,"9f8dbfa36036b080c2083e279b98477ff45937381d3117cd2382d2d78d8c85fb"),
    (0xa931c0,0xa935d2,"d0e5256332c6563f0f939ece983015a418fc974b70661ce9f15f80a535ac6ad5"),
    (0xa93100,0xa93107,"e46c7d0433fd95a517462a163d1ca748a0707a98db59aa629c7b586aaf2b1889"),
    (0x202af70,0x202afaa,"3a5988181c6d5d8b02f513b2029cea9a6d53b42c593952c657aaf1e11342ec3e"),
    (0x2031c50,0x2031dc8,"26273615f87ae5f376988eab22e3d5bb93da1b40970c933d38e16e9b89b9459b"),
    (0x97a720,0x97a911,"7585c904d9d620f886a85d6107c922fdb8c45f5b5fe17e67a0094a8917dfe892"),
    (0x20317b0,0x2031844,"50785c4082c7d1523a4cf2479edc6d9a21a9cb0e554362003dc37a3c2d54bd52"),
    (0xbf61f1,0xbf620e,"bb21a63db12e4a02033033dc04bc5310a34450dc93a278740adb392b40c85c54"),
    (0xbf64b0,0xbf65ff,"bbfae03a534d2b35eaf7dcec04d909e0b36dddd655480bf41fabf23a02989600"),
    (0x2031850,0x20318fa,"3ce23f111eb2322cc5fda4c04598561c2c956a82238c7826e934dc8525a248ba"),
    (0x202ac50,0x202ac6d,"a45c985a3650f059a4137acbae19a37a8bb6c3f01c463fe0582a033bb12f36df"),
    (0x202ebe0,0x202ec23,"50a2bf9cc3dbea91b5195510be00ca1df0bc555e2043858e2ba1111052caba3d"),
    (0xa92f40,0xa93085,"32bbfaa42031c3ac7d5f471ecdc2db85365a643a6acbd0bdb3df613d2c6865fb"),
    (0xa91b50,0xa91f2d,"02db3bcb4763af4f56e6c1e9f475d78e039879c3e14a3e1829fc1d930f66d640"),
    (0x97aae0,0x97ab1d,"40ffa25f42947fe61de33d6e4b21455c23a53463cfbc9484aa1367da7fdccdde"),
)
# IDA's instruction boundaries. Include the receiver's out-of-line loop tail.
EDGES = (
    (0xa92d3b, "488d3d", 0xa931c0),
    (0xa92d42, "e9", 0xa92dfa),
    (0x20320e8, "e8", 0x63dc60),
    (0x20320ef, "75", 0x203213f),
    (0xbf5eae, "e8", 0x20320c0),
    (0xbf5ebe, "75", 0xbf5ede),
    (0xbf5f0f, "74", 0xbf5f32),
    (0xbf5f14, "e8", 0x2031c20),
    (0xbf5f1b, "74", 0xbf5f32),
    (0xbf5f23, "75", 0xbf5f32),
    (0xbf5f28, "e8", 0xbf5bd0),
    (0xbf5f36, "0f84", 0xbf61d6),
    (0xbf5f9a, "0f84", 0xbf61b2),
    (0xbf5fcf, "0f84", 0xbf6185),
    (0xbf5fea, "74", 0xbf6047),
    (0xbf5ffb, "74", 0xbf6006),
    (0xbf6004, "eb", 0xbf6009),
    (0xbf6017, "74", 0xbf6042),
    (0xbf6023, "74", 0xbf604f),
    (0xbf602c, "75", 0xbf6032),
    (0xbf6040, "75", 0xbf6020),
    (0xbf604a, "e9", 0xbf6185),
    (0xbf608a, "0f84", 0xbf6206),
    (0xbf60a2, "0f84", 0xbf6206),
    (0xbf60ae, "0f84", 0xbf6206),
    (0xbf60b7, "74", 0xbf612b),
    (0xbf60bc, "74", 0xbf610a),
    (0xbf60c1, "0f85", 0xbf6206),
    (0xbf60d4, "75", 0xbf60e2),
    (0xbf60dc, "0f84", 0xbf6206),
    (0xbf60eb, "74", 0xbf613b),
    (0xbf6108, "eb", 0xbf613b),
    (0xbf6117, "75", 0xbf6125),
    (0xbf611f, "0f84", 0xbf6206),
    (0xbf6129, "eb", 0xbf60f1),
    (0xbf6135, "0f84", 0xbf6206),
    (0xbf614e, "0f85", 0xbf61f1),
    (0xbf6160, "74", 0xbf617c),
    (0xbf6175, "75", 0xbf617c),
    (0xbf6192, "0f85", 0xbf5fc1),
    (0xbf61b7, "74", 0xbf61d6),
    (0xbf61bc, "e8", 0x2031c20),
    (0xbf61c3, "74", 0xbf61d6),
    (0xbf61d1, "e8", 0xbf5a30),
    (0xbf5c3c, "e8", 0xbf5a30),
    (0xbf5a5d, "75", 0xbf5a8e),
    (0xbf5a81, "e8", 0x97a720),
    (0xbf5b07, "e8", 0xa92d20),
    (0xbf5b3a, "e8", 0x2031dd0),
    (0x2031de1, "e8", 0x202af70),
    (0x2031df2, "75", 0x2031e02),
    (0x2031e0a, "74", 0x2031e19),
    (0x2031c2d, "e8", 0x202af70),
    (0x2031c44, "e9", 0x2031c50),
    (0xa9321c, "e8", 0xa91b50),
    (0xa93318, "0f84", 0xa9358b),
    (0xa934f8, "e8", 0xa54910),
    (0xa9353b, "e8", 0xa54910),
    (0x202af7d, "75", 0x202afa2),
    (0x2031c8c, "74", 0x2031d00),
    (0x2031d8f, "75", 0x2031dbb),
    (0x97a7b9, "e8", 0x202ac50),
    (0x97a7c6, "e8", 0xa92d20),
    (0x97a7ce, "0f84", 0x97a8d8),
    (0xbf6209, "e9", 0xbf6154),
    (0xbf657f, "e8", 0xa92d20),
    (0xbf6587, "75", 0xbf659b),
    (0xbf65a0, "74", 0xbf65d6),
    (0xbf65e2, "e8", 0x202ebe0),
    (0x202ac5d, "75", 0x202ac67),
    (0x202ac5f, "e8", 0x97aae0),
    (0x97ab15, "75", 0x97ab1c),
)
OPERATIONS = {
    0x203213f: "32c0",  # xor al, al
    0xbf5eb3: "f6432030",  # test byte [rbx+20h], 30h
    0xbf5efd: "ff9010010000",  # call qword [rax+110h]
    0xbf5f03: "41837c245800",  # cmp dword [r12+58h], 0
    0xbf5f1d: "41837c246800",  # cmp dword [r12+68h], 0
    0xbf5f32: "4080fe10",  # cmp sil, 10h
    0xbf5f8e: "ff5020",  # call qword [rax+20h]
    0xbf61b2: "41397c2458",  # cmp [r12+58h], edi
    0xbf61c5: "440fb6c3",  # movzx r8d, bl
    0xbf5c2e: "ff5020",  # call qword [rax+20h]
    0xbf5a4a: "83796800",  # cmp dword [rcx+68h], 0
    0xbf5a86: "894368",  # mov [rbx+68h], eax
    0xbf5b1c: "ffd0",  # call rax
    0xa92d32: "f6410c58",  # test byte [rcx+0Ch], 58h
    0x2031d72: "f6433030",  # test byte [rbx+30h], 30h
    0x2031e05: "c1e813",  # shr eax, 13h
    0x97a7df: "ffd0",  # call rax
    0xa93315: "4084ff",  # test dil, dil
    0x202ac56: "83794c00",  # cmp dword [rcx+4Ch], 0
    0x202ac64: "89434c",  # mov [rbx+4Ch], eax
    0xbf651b: "b920000000",  # mov ecx, 20h
    0xbf65d6: "41b820000000",  # mov r8d, 20h
    0x202ec09: "410f42d8",  # cmovb ebx, r8d
    0x97ab0c: "8b416083c0018941607505ffc0894160c3",
}


def relative(code, site, opcode, target):
    """Check a near/short direct edge, or the RIP-relative callback address."""
    start = site-TEXT_RVA
    op = bytes.fromhex(opcode)
    width = 1 if op in (b"\x74",b"\x75",b"\xeb") else 4
    end = start+len(op)+width
    check(0<=start<end<=len(code) and code[start:end-width]==op,"Changed opcode")
    disp = int.from_bytes(code[end-width:end],"little",signed=True)
    check(TEXT_RVA+end+disp==target,"Changed destination")


def validate(code):
    for start,end,expected in REGIONS:
        check(digest(code[start-TEXT_RVA:end-TEXT_RVA])==expected,f"Changed region {start:x}")
    for addr,pattern in OPERATIONS.items():
        check(code.startswith(bytes.fromhex(pattern),addr-TEXT_RVA),f"Changed operation {addr:x}")
    for edge in EDGES:
        relative(code,*edge)


def supplied_or_next(supplied, counter):
    """202AC50 and 97AAE0. Only the local descriptor field and counter are modeled."""
    check(all(type(x) is int and 0<=x<1<<32 for x in (supplied,counter)),"Invalid dword")
    if supplied:
        return supplied,counter
    fresh = ((counter+1)&0xffffffff) or 1
    return fresh,fresh


FLAGS = 0x80108


def route(previous, incoming, *, active, last_id, lookup, count, flags=FLAGS, ability=None):
    """Trace only the same valid tag case under stable callbacks and an admitted order."""
    check(flags==FLAGS and ability is None, "Unsupported descriptor")
    check(same_tag(previous,incoming) is True, "Not a repeated valid tag")
    check(type(active) is bool and type(last_id) is int and 0<=last_id<1<<32, "Invalid command state")
    check(type(lookup) is int and 0<=lookup<256 and type(count) is int and 0<=count<=32,
          "Invalid lookup or selection size")
    # 20320EF returns false before assignment. BF5EBE branches on the incoming target.
    # 2031C20 and 2031C50 accept the stored descriptor and target, independently of AL.
    check(flags & 0x18 and flags & 8 and not (flags & (1<<18)) and previous["m_targetUnitFlags"] & 0x30
          and incoming["m_targetUnitFlags"] & 0x30, "Unproved target form")
    first = active and last_id==0
    visit = not first and lookup!=0x10
    dispatch = first or (visit and active)
    result = dict(assignment_changed=False, side_lookup=True, selection_read=first or visit,
                  filter_slots=count if visit else 0, dispatch=None, next_id=None,
                  routed_slots=0, object_acceptance=None)
    if dispatch:
        check(flags & 0x58 and not (flags & 0x20), "Unexpected dispatch family")
        check(flags & (1<<19), "No continuation")
        # A931C0 receives the original count. Some slots may have been cleared.
        result.update(dispatch="first" if first else "repeat",routed_slots=count,
                      next_id="submit_result" if first else "unchanged")
    return result


def compare_controls(source,parent,branch):
    """Use real historical observations as test vectors without translating their sequence."""
    a = audit(source,parent,branch,unit=True)
    links = (branch/"issue-anchors.private.json").read_bytes()
    check(digest(links)==a["anchors_sha256"]=="a11b6c423e13da9b2caeabb8559540839d66b730707239545cd8f759a591457b",
          "Different closure support")
    anchors = json.loads(links)
    base = parent_rows(parent,target_protocol(),unit=True)
    p,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member changed")
    needed = {n for _,i,_,_,_,ns in anchors for n in [i,*ns]}
    old = {i:r for i,r in enumerate(p.decode_replay_game_events(raw)) if i in needed}
    counts = Counter()
    for _,i,_,key,_,updates in anchors:
        order = base[i]
        check(descriptor(order)==MODERN and order["m_sequence"]==key,"Wrong parent issue")
        original = old[i]["m_data"]["TargetUnit"]
        projected = order["m_data"]["TargetUnit"]
        for n in updates:
            candidate = old[n]["m_target"]
            check(same_tag(original,candidate) is True,"Different historic tag")
            # Substitute only source XYZ as a hypothetical observation on the admitted target.
            probe = dict(projected,m_snapshotPoint=candidate["m_snapshotPoint"])
            for active,serial,side,selection in ((True,0,16,0),(True,1,16,1),(True,1,0,1),(False,0,0,32)):
                trace = route(projected,probe,active=active,last_id=serial,lookup=side,count=selection,
                              flags=order["m_cmdFlags"],ability=order["m_abil"])
                check(not trace["assignment_changed"],"Repeated target written")
                counts[trace["dispatch"] or "no_dispatch"] += 1
            counts["projected" if n in base else "unresolved"] += 1
            counts["same_position" if probe==projected else "moved"] += 1
    check((counts["projected"],counts["unresolved"],counts["first"],counts["repeat"],
           counts["no_dispatch"])==(11,117,128,128,256),"Coverage changed")
    return dict(observations=128,conditional_cases=512,counts=counts,anchors=a["anchors_sha256"])


def inspect(old,prior,latest,text,source,parent,branch):
    listener = verify_listener(old,prior,latest,text)
    equality = verify_equality(old,prior,latest,text)
    check(listener["images"]==equality["images"],"Mixed images")
    validate(pinned(text,TEXT))
    a,b,c = (structure(*p) for p in ((old,OLD,0),(prior,NEW,0),(latest,LATEST,0x3000)))
    middle,current = locate(a,b,SITES),locate(a,c,SITES)
    check(locate(b,c,middle)==current,"Inconsistent unwind mapping")
    sites = {k:[hex(v[k]) for v in (SITES,middle,current)] for k in SITES}
    for key,name in (("receiver","update"),("setup","act"),("base","assign"),("dispatch","dispatch"),
                     ("inspect_order","inspect_command"),("new_submit","submit"),("keep","predicate")):
        check(sites[key]==listener["sites"][name],"Different receiver slot")
    evidence = compare_controls(source,parent,branch)
    return dict(images=listener["images"],text98348=TEXT,instructions_checked=[98348],
                metadata_only=[98785,98858],sites=sites,regions=len(REGIONS),edges=len(EDGES),
                operations=len(OPERATIONS),vectors=evidence,
                assignment_on_equal_tag=False,repeat_dispatch_possible=True,stable_callbacks_assumed=True,
                replay_sequence_equivalence=False,actual_dispatches_verified=0,updates_translated=0,
                playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("old","prior","latest","text","source","parent","branch"):
        cli.add_argument(name,type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())),sort_keys=True,indent=2))
