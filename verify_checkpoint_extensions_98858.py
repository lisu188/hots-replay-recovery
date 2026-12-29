"""Verify the complete source ledger, reproduce each detached addition and recover the protected parent bytes."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE,check,digest,pinned
from opening_birth_wire import target_protocol
from replay_accounting_98858 import edit

PARENTS={
    27595:((301320, "2c546788fb223cd4a30cb4be28318de7d1b23d49287f2de72b8457a584cd4abc"),
           (457103, "6e5a55a583b0b60907cdeea844bb675097f092d55689f293c9abeeb042048538"),
           (3444921, "bc0423802039f4d280d99c0e45eb702ddcd741c26befe9813774b6dc04a6a2b6")),
    27470:((297357, "cc43479feed90550089b2ed47a3e505435b6cdf741d4a3b899f23ff97017419c"),
           (455081, "6ac66e84dfa1c0171b9816a19028542e6d6da9e8f8e6cff635ed06127d3c3579"),
           (3419021, "50f06cee1abf0785815436555f7db7c1af19e43e074660e0e630e80f167f8163")),
    27268:((290967, "903c14665ba2e0e5c7295aa1b0739eefa2ee28575e79aebb215ef45f1c1dc053"),
           (451757, "09834d39a7dc44728d1aa0ed87a1105fe38b06902d78731e446f34a7f6aaeeba"),
           (3377991, "6870349fe7a3f15ae1ef835e3780afd983165992d961dd4003f74f607adadd95")),
    27067:((284664, "b663bd92c7e7e6a0ee1ef5e3ab75852413c5d92bc2de87e44f257c9d39554ddf"),
           (448470, "7cc9fd0f7cb298ce69a91bd15b4fa4ca649bfd8c046f7a885267c6cf1503d7c7"),
           (3337792, "84de5c5e9d782d7ba7b374053ddf19bbaab76135999bdb5dd67c9839d3cd4226")),
    27034:((283913, "4dcb42e582a0e92e75afbb92acbcfa71eb55b9178624ec5aba17556365093406"),
           (447920, "59facde84d941f3e9e63291447cd9d7dc5064455fc54aea4787725518888ddec"),
           (3333289, "e687be7cf5c3981975cd2a005f7f1e2b42213d3c120e3bcd95d537d71bd5412a")),
    26861:((282459, "6d849b0647cd9a7bc85fb42ac733724aca2f92e29256160d5d98b8b3681c7f02"),
           (444902, "6c7b58ad13adbff80a0d8343d7c355afd7c9017ab98b2ee7f6dc73cb7366ab90"),
           (3324017, "faf78c9e823c80fa4109e09b9aff2db835c0c3ac71fac4d8446f27628d51fdbd")),
    26784:((281920, "3fa8de3e72dc5408378cf010650f95aa67efa209fd9ebf4837b60c01db0048f4"),
           (443566, "8a84f4ac9bf8908ffb334226a51e78f2dfbc69dcf0ec8bca4b6295927e818882"),
           (3320207, "6491c8dc6600fdab1f7c135c025329deed32bc00e906127651f1495f2096ab1b")),
    26763:((281290, "ef0909b0a582993af7298c82d591f2ea4f1f8c395c0322fa64e99159e5dcd975"),
           (443224, "ec2360b37211aa1d0776d19fc3fd513be6fdc0620bb37daad5a484fb795fae80"),
           (3315891, "05cdf247c1355608daa74688d82930ea8189457eaa8ce0c9b5735ca9daebf6c8")),
    26715:((280863, "5aa73848ec667d557767f07bee58c7d2b07a6d15bd27dcfbfe15a7133469f28d"),
           (442408, "56807faa10491aec9aa320192076a2aac13ebb50237c9cad016a7a33775009ff"),
           (3313442, "16a5745d56c3e9178f5fb6b5728a2d552dfb909abbbec5fe765a5553e350be7f")),
    26639:((279675, "9cbbaf7d1114c20d37dbe1eefae943829331df8a19fd92c00793a4c53830fc04"),
           (441104, "638e7ed74e1af17c33fea9087caf82478c7215e5a9994c0d252ce28e8c6eb67e"),
           (3306920, "ce79cf8876f3a7bd438b5337c18fb0f9ffb4c4098a5dc9698cf2e8fd4dd790dd")),
    26517:((277779, "d4504199686dd8d6ae110b172c2a1b223cbf33da93c37c700918fc19d33d6fbe"),
           (439020, "bcfee54f83957988cda246001e54d65ea5048d72234060e9476df7598c4a2452"),
           (3298911, "e36cabdeb07a9a8314254c54014e4fb3b6838f2a8f1d28ccd4d68524cb8491be")),
    26365:((275786, "fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21"),
           (436479, "1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209"),
           (3286939, "bf241176a9bde4048ad4e133f2f332f21cc83e73f96a33619a956c6bb5c8a206")),
    26125:((271748, "e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd"),
           (432340, "eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459"),
           (3270020, "3fc1b6ec7a9064636ff78eb5b2e663d118292683c25f93af109e6de07aa7864e")),
    26099:((271064, "8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88"),
           (431912, "57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd"),
           (3265597, "0d7d9f3d0ee0a9d3665b9c9087640dab89b724e0d0da90888ed471ded1a8041d")),
    26057:((269768, "7bcd66596e4a88f6d696decb8c23ca65064cc8134b40273c0e28eb7bfdac12d1"),
           (431226, "9fb1e0aaad6920a82c8ee325dd6a52234b2d0866259a2185edb0dd08674de725"),
           (3257077, "0f69bf75475596eb09d59e5b3e68a29a3dc7140f769e811bd00439444d0701a7")),
    25906:((265238, "a4f5c210cad4527f6f0a4271bb30f8bd55705b2644ac5cd43c68a2536e72d385"),
           (428757, "d9e58a104e31d9af21c167b03597fee2990f729495a5742bc998fe1b8232eaab"),
           (3226305, "ab43745c68e928b00b4237896bd8153b1d6c5a46df6c75b8632685985837256e")),
    25901:((265203, "c3aa2d87687fea6b9dcf6b538d1718b2ecb6b2783ef4a7ca67ddd5b5b931fb13"),
           (428674, "623b7e70461283ba25080d3de8c600cac1f00493d7546863de67ae1f6b948b23"),
           (3226038, "1da660622fd9693175fed1378619ac62171db32f393e0d01d99e7623c31bdba0")),
    25819:((263954, "4c8a25a2bf5f12f3953b5f319ae175cf5a4ec5a527609d806d740fb13fe3bde2"),
           (427234, "bda01a0bbd0cd8f131b71c1457c0cd1a2a08d0e8d5e8b13a92dba37baf4ecb5a"),
           (3221965, "814966f7554b7da5ee4b602350bd20cec99cbe88e2317847e4ce554237609574")),
    25293:((260272, "2154c07d31a0b1d0821808a99a702518dd42f054ab9ef8c5e34dd5857de64b5e"),
           (418049, "5c21bd3b5c78162862f290abb223cf001d6636854df052e9c0175e0662daf0d3"),
           (3193750, "57e1e20c55b16b9eb49001da6023aa34711f1f086aef86744026cd4a74146ad2")),
    25259:((259379, "f42ee07e6a0ce03d8c8294e3d123a153f1cb2f95bb289c88ceca8d4c5c7de717"),
           (417485, "c267f83bc10a818cf780118971e679c6fa0cc2c1df66ad9f257661b052b2d316"),
           (3189640, "1f8f61584070c7abd92ed4455c45cf9381fc7640b17ef92672f3d011524ea7f0")),
    25105:((255507, "a454b297e4a933a8cc2d8e3e48b3a0a80f5bfd24267b13e739cfd93772cb0ab5"),
           (415000, "4aa44e1fe33dae530b2acac3631f0034ef48e9357c7d625a123d34596d4ed21c"),
           (3172574, "02853ca2768b05f5faef4a93d200edc856aa8bf2bac890cb119794affb4b3d52")),
    25087:((255381, "7dcc422e4944f214750c7571a958d8564910e0ffc08f157d4d12c1cd2ab7c50b"),
           (414686, "016bb3ddfb4312aa139b42e1a95c507f7320006efc33bb249e53e2daeb3a2068"),
           (3171626, "5dcbb962d7afeac25089c81e277f6c4de72617330b6f6210b9f14f7276707f32")),
    25044:((253962, "7f26fb24109d837ec7f0056e9315a8086d01b37f004884095f531c2d588b0d8a"),
           (413993, "c605ccf27b8e7d02d48f19e4e6056ba0c0a7a9795bf1bf38eeb2610a08f8f32c"),
           (3162079, "3f465c67e7842bcf1a1f62980ce243069370db3e66733b03a0f6518c33418161")),
    25038:((253782, "4dd68fe53b4506f888c8665d8f338d0d169e1b04240ab207fae2ca8f1e33bcf0"),
           (413894, "2360c82142780c7a98da909238d696342c42c6787c0e42487c56a318458dc793"),
           (3160844, "06b913d5cb387a874f96a3c6d837e2715c3832b9308e21f42cf0c2ef37941ab2")),
    24841:((251024, "b1757a08bd81ddc9ac0b1e882a328be940bc69a7061bcc4213950f22019aa098"),
           (410652, "bff0f9290776b4e29adfeebbbfbbfff8d9aac35aec9d4edf4a81e8163ae6c978"),
           (3137792, "663fd1b914d814d7431d5ff13906b586625fb9213427650be121a34f1bccbef3")),
    24278:((243557, "2c1ee1c00d4ca39e9e19a3e326ae7183362ea6e224646b11e99ace6f78c899c4"),
           (400877, "5ac38c9e408436fc7238bad26b8748b05de212c64a80cc281f319e75749b97cb"),
           (3111461, "fbb44027e31164f3efd7a5cccadd0108f92d76844b0717d1cfb13382223e9fdc")),
    24111:((241856, "002192edda96a1e3de2e6451757a01772a4d9a9e221642372f7360fd910ec563"),
           (398039, "185acc7131d909491525974347171f2a8bae4265d495c1dfb2368802232bbc2e"),
           (3103173, "f90e8091de2d83b634fa070ee7070ceabb2d0e4777cf54737b02f7f95fec95fb")),
    23790:((235883, "f855832b5cffcb2ab10528b80af48738c32f49b130a5ad6a4dbc1fab70f65c66"),
           (392563, "798335b903d26e72953fda290822171c22e9bdf8a87029c12475519c2d9fdf4b"),
           (3081000, "c03ac9b2199cbd10a89e865f40fcb98e96248b8c9de2b07b8f439dd551bc1ded")),
    23049:((223922, "edf662a8002a393d881663dcc0fda2d521b4f4cd38be80e416471c6dbd39ef8c"),
           (379817, "a1772099ca8ec995d74463a4818d9fa6f4ff2386155edc0b4532200dbbe3d007"),
           (3040930, "cfcf1d33058cb93fe840e103ab96b5a0b9d29a0b561ef538304f4b1ba26b0dc8")),
    23006:((223569,"755ca8fbb59fe8477a74ccc688e227bb5a4f7739fe78f0d85cbfc55b4249c24b"),
           (379079,"6584282cb4d7e598d597360e5ee6001ea605b5a3fa66ae49aba9d8447117b233"),
           (3038469,"318991f982b13d7e40f56c85101a1f94e20f699ae64591172e0db25db0f2d05c")),
    22619:((216551,"cd98401e6a3b5239242b69f1b8ad07b4b23a451432edc143688e82bf0c47cd6e"),
           (372774,"0f41b6573387e4f0aa3028ea40b4449f167270500625b63b41bb8b199a4c4dcb"),
           (3000100,"7357e078fab6edddfe063ee5e186c137a70867016823ffb02ccd41d1a19076e5")),
    22433:((214133,"a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a"),
           (369466,"92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8"),
           (2990215,"5d4659dfaf7ed881103d849a9b2e3456ba019935bfba46c50d01d0e7d6a14299")),
    22368:((213002,"1908c617b89ab50aebccabeb35f8f5253831796581749d01c2dff97e8ad1d4ad"),
           (368371,"e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"),
           (2981920,"b71b719748386c4e66da1942ed4dcc339b5fd1288f9fd51873c77a8acdc21327")),
    22092:((208470,"6111d39987a70e84004b4721cc84636260b9551286fc678783a2c5d09d2c5d6c"),
           (363784,"dc55f8c180d9f71541e34771bb5030a541c6458f2249fe5b52f03c0398a0e4ad"),
           (2955244,"4454647ceaf9f7490d4c4282f0804100de4400bf91fb8c8db2e4519594b765ab")),
    22238:((211171,"f45dabd2f7955bf15877e400be42650afdf92d3af007b412f7911cbc8310cd7c"),
           (366166,"9fee20c985682033898b8ac392e7ab98a3460d976093414432988bd592468430"),
           (2969698,"816fc6fed948e62d23ab5223d320cf90690f6b033823c811e51fc0d5887c5891")),
    22326:((211787,"988377adc781492e7fb1ca7659d675aacdacdf1d77f8a2e267632f6095d35a00"),
           (367674,"1ad2a83446677ce17afab28bb4866f09e29f733a1c9a267a58c93cc644cab888"),
           (2974141,"d074424057a9e112e0fb1c66116661b91bb2ac96d8974114c646141c22730587")),
}


def verify(source,base_rows,baseline,result,branches):
    base_wire_pin,base_ledger_pin,base_account_pin=PARENTS[base_rows]
    base_wire=pinned(baseline/"game-inputs.private.bin",*base_wire_pin)
    before=json.loads(pinned(baseline/"ordinals.private.json",*base_ledger_pin))
    base_lines=pinned(baseline/"source-accounting.private.jsonl",*base_account_pin).splitlines()
    manifest=json.loads((result/"receipt.json").read_bytes())
    totals=manifest["branches"]
    new_ids={}
    new_ledgers={}
    detached={}
    new_values={n:[] for n in branches}
    for name,directory in branches.items():
        wpin,ipin=totals[name]
        detached[name]=pinned(directory/"game-inputs.private.bin",*wpin)
        rows=json.loads(pinned(directory/"ordinals.private.json",*ipin))
        new_ledgers[name]=rows
        for i,t,k in rows:
            check(i not in new_ids,"Duplicate additional ordinal")
            new_ids[i]=name
    old_ids={r[0] for r in before}
    former=set()
    if base_rows==23790:
        former={i for i,line in enumerate(base_lines) if json.loads(line)[4]==["manager_closes"]}
        retained={i for i,name in new_ids.items() if name=="corrected_manager_closes"}
        check(len(former)==88 and len(retained)==16 and former & new_ids.keys()==retained and
              "manager_closes" not in totals and "isolated_orders" in branches,"Unexpected close correction")
    if base_rows in (23790,24111,24278,24841,25038,25044,25087,25105,25259,25293,25819,25901,25906,26057,26099,26125,26365,26517,26639,26715,26763,26784,26861,27034,27067,27268,27470,27595):
        from compose_98858 import BRANCHES
        for name in branches:
            check(totals[name]==[list(pair) for pair in BRANCHES[name]],"Different addition pins")
    withdrawn=former-new_ids.keys()
    check(len(old_ids)==base_rows==len(before) and (old_ids-former).isdisjoint(new_ids),
          "Overlap with protected inputs")
    p,events=game(source,SOURCE,41810);target=target_protocol()
    emitted=[];ledger=[];protected=[];changes=Counter()
    lines=(result/"source-accounting.private.jsonl").read_bytes().splitlines()
    check(len(lines)==len(base_lines)==104257,"Source accounting length differs")
    for i,(r,prev,cur) in enumerate(zip(p.decode_replay_game_events(events),base_lines,lines,strict=True)):
        account=json.loads(cur)
        check(account[:4]==[i,r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]],"Source identity mismatch")
        if i in former:
            original=json.loads(prev)
            restored=deepcopy(r)
            restored.pop("_bits")
            for patch in original[5]:
                edit(restored,patch)
            protected.append(restored)
            expected=original[:4]+([None] if i in withdrawn else [["corrected_manager_closes"],original[5]])
            check(account==expected,"Unsupported close retained or supported edit changed")
        elif i in new_ids:
            check(json.loads(prev)==account[:4]+[None] and account[4]==[new_ids[i]],"New ordinal was not an omission")
        else:check(prev==cur,"Unrelated source accounting changed")
        if len(account)==5:
            check(account[4] is None,"Missing omitted marker")
            continue
        check(len(account)==6 and account[4],"Unrecognized represented row")
        r.pop("_bits")
        for patch in account[5]:
            edit(r,patch);changes[new_ids.get(i,"parent")]+=1
        emitted.append(r);ledger.append([i,r["_gameloop"],r["_eventid"]])
        if i in new_ids:new_values[new_ids[i]].append(r)
        else:protected.append(r)
    check(ledger==json.loads((result/"ordinals.private.json").read_bytes()) and
          [row for row in ledger if row[0] in old_ids]==[row for row in before if row[0] not in withdrawn],"Composed or prior ledger differs")
    encoded=encode_game_events(emitted,target)
    check(encoded==(result/"game-inputs.private.bin").read_bytes() and
          encode_game_events(protected,target)==base_wire,"Combined or recovered parent bytes differ")
    for name,rows in new_values.items():
        check([r for r in ledger if new_ids.get(r[0])==name]==new_ledgers[name] and
              encode_game_events(rows,target)==detached[name],"Detached stream or ledger differs")
    return dict(previous=base_rows,recovered_parent_bytes=len(base_wire),recovered_parent_sha256=digest(base_wire),
                source_rows=len(lines),combined=len(ledger),missing=len(lines)-len(ledger),old_accounting_unchanged=len(lines)-len(new_ids)-len(withdrawn),
                **(dict(withdrawn=len(withdrawn),requalified=len(former)-len(withdrawn)) if former else {}),
                added={name:len(rows) for name,rows in new_values.items() if name!="corrected_manager_closes"},changes=changes,field_changes=changes.total(),
                bytes=len(encoded),sha256=digest(encoded),sync_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path);cli.add_argument("base_rows",type=int,choices=PARENTS)
    for n in ("baseline","result","output"):cli.add_argument(n,type=Path)
    cli.add_argument("--branch",action="append",required=True)
    a=vars(cli.parse_args());file=a.pop("output");specs=a.pop("branch")
    branches={name:Path(path) for name,path in (s.split("=",1) for s in specs)}
    check(len(branches)==len(specs),"Duplicate branch")
    result=verify(**a,branches=branches)
    with file.open("xb") as f:f.write((json.dumps(result,indent=2)+"\n").encode())
    print(result)
