"""Independently read the detached field values and test twelve separate non-Abathur recordings."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from first_tier_inputs_98785 import stripped
from literal_inputs_98785 import ROOT_KEY, check, digest, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from symbiote_instant_98785 import damage_witness

EXPECTED={
    "combined":(2415,"bbfdfed280db54dff707168a4bb04c0785f224925f684f4730d95374c58c504e",
                2707,"82eb8596ad90de0e1f3d97281ee092bafb23865dbf86ffa0ea942f4cf4812b17",166),
    "AbathurSymbioteSpikeBurst":(1421,"62713e47386a1ca0c760fb1617a6b2ebc85d4e7e554410322b3d1b90a4581b1f",
                1552,"7eb26d26fbb55c2a0f38db679ef7a9a805fd900ad08efad1058f5cd337c525a1",95),
    "AbathurSymbioteCarapace":(1064,"214ef900adf3f5a39e72160210f72af0da3c70a23b9f9ddf0a8e93906bc6c9b8",
                1156,"118cc0705ccee4c0cbe70031cb21d382ea816cbe87520de4f873c4c225817b2a",71)}


def verify(source, directory):
    p=target_protocol()
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        original=list(load_protocol(41810).decode_replay_game_events(arc.read_file("replay.game.events")))
    families={}
    for family,(n,h,size,ledger_hash,count) in EXPECTED.items():
        raw=pinned(directory/family/"game-inputs.private.bin",n,h)
        ledger=json.loads(pinned(directory/family/"ordinals.private.json",size,ledger_hash))
        ids=[i for i,t,e in ledger]
        check(ids==sorted(set(ids)) and len(ids)==count,"Different ledger")
        observed=list(p.decode_replay_game_events(raw))
        check(sum(e["_bits"] for e in observed)==8*len(raw) and len(observed)==count,"Different target extent")
        for target,(i,t,eid) in zip(observed,ledger,strict=True):
            old=stripped(original[i])
            link=old["m_abil"]["m_abilLink"]
            check(old["_gameloop"]==t and old["_eventid"]==eid==27 and old["m_cmdFlags"]==0x100100 and
                  old["m_data"]=={"None":None} and i!=6148,"Invalid admitted source")
            check(family=="combined" or link=={"AbathurSymbioteSpikeBurst":171,"AbathurSymbioteCarapace":170}[family],
                  "Different effect family")
            expected={**old,"m_abil":{**old["m_abil"],"m_abilLink":{170:200,171:201}[link]},
                      "m_vector":None,"m_cmdFlags":0x2080100}
            check(stripped(target)==expected,"Independent source/target field mismatch")
        families[family]=set(ids)
    a=families["AbathurSymbioteSpikeBurst"]
    b=families["AbathurSymbioteCarapace"]
    check(not a&b and a|b==families["combined"],"Family ledgers overlap or omit a combined row")


def negative(paths, manifest):
    refs=json.loads(manifest.read_bytes())["replays"]
    files={digest(f.read_bytes()):f for f in paths}
    check(len(refs)==len(paths)==12 and sorted(files)==sorted(refs),"Non-Abathur fixture set differs")
    p=target_protocol()
    total=Counter()
    for h,f in sorted(files.items()):
        with closing(MPQArchive(f)) as arc:
            header=p.decode_replay_header(arc.header["user_data_header"]["content"])
            check(header["m_version"]["m_build"]==header["m_version"]["m_baseBuild"]==header["m_dataBuildNum"]==98785 and
                  header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected control build/root")
            slots=p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
            players={s["m_userId"]:s["m_hero"] for s in slots if s["m_control"]==2 and not s["m_observe"]}
            check(len(players)==10 and b"Abathur" not in players.values(),"Unexpected roster")
            game=arc.read_file("replay.game.events")
        consumed=0
        for row in p.decode_replay_game_events(game):
            consumed+=row["_bits"]
            if row["_eventid"]==27 and row["_userid"]["m_userId"] in players and row["m_abil"]:
                total["all_typed_issues"]+=1
                if row["m_data"]=={"None":None}:
                    total["targetless_typed_issues"]+=1
                if row["m_abil"]["m_abilLink"] in (200,201):
                    total["either_link_issues"]+=1
        check(consumed==len(game)*8,"Incomplete negative recording")
    check(total["either_link_issues"]==0,"Link found in another roster")
    return dict(replays=sorted(files),player_seats=120,all_typed_issues=total["all_typed_issues"],
                targetless_typed_issues=total["targetless_typed_issues"],either_link_issues=total["either_link_issues"])


class WitnessTests(unittest.TestCase):
    def test_requires_single_exclusive_generation_issue(self):
        row=dict(_gameloop=110,m_abil={"m_abilLink":201,"m_abilCmdIndex":0,"m_abilCmdData":None},
                 m_data={"None":None},m_cmdFlags=0x2080100,m_unitGroup=None,m_otherUnit=None,m_sequence=1)
        life=SimpleNamespace(born=100)
        self.assertEqual(damage_witness(life,110,[row],[],{},0),(201,False))
        for additional in [dict(row,m_abil={**row["m_abil"],"m_abilLink":200}),dict(row,_gameloop=100),dict(row,_gameloop=106)]:
            self.assertIsNone(damage_witness(life,110,[additional,row],[],{},0))
        self.assertEqual(damage_witness(life,110,[dict(row,_gameloop=99),row],[],{},0),(201,False))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--readback",nargs=2,type=Path,metavar=("SOURCE","DETACHED_ROOT"))
    cli.add_argument("--negative",nargs=12,type=Path)
    cli.add_argument("--manifest",type=Path)
    args=cli.parse_args()
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(WitnessTests))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.readback:
        verify(*args.readback)
    if args.negative:
        print(json.dumps(negative(args.negative,args.manifest),indent=2))
