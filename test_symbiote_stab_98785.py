import argparse
from contextlib import closing
import json
from pathlib import Path
import unittest

from first_tier_inputs_98785 import stripped
from literal_inputs_98785 import CONTROLS as ORIGINAL_THREE, ROOT_KEY, check, digest, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from symbiote_stab_98785 import eligible


class ActiveAttachmentTests(unittest.TestCase):
    def setUp(self):
        self.issue=dict(m_data={"TargetPoint":{"x":1,"y":2,"z":0}},m_abil={"m_abilCmdIndex":0,"m_abilCmdData":None},
                        m_unitGroup=None,m_otherUnit=None,m_sequence=1)

    def test_requires_unique_selected_lifetime(self):
        self.assertTrue(eligible(self.issue,[23],{7,23}))
        for active,held in [([],{23}),([23],{7}),([23,24],{23})]:
            self.assertFalse(eligible(self.issue,active,held))

    def test_requires_explicit_typed_point_and_original_sequence(self):
        for difference in [dict(m_abil=None),dict(m_data={"TargetUnit":{}}),dict(m_sequence=None),
                           dict(m_unitGroup=1),dict(m_otherUnit=9),dict(m_vector={}),
                           dict(m_abil={"m_abilCmdIndex":1,"m_abilCmdData":None})]:
            self.assertFalse(eligible(dict(self.issue,**difference),[23],{23}))


def independent(source, directory):
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw=arc.read_file("replay.game.events")
    target=pinned(directory/"game-inputs.private.bin",2428,"ee9e562b5a373de862c27d545134b4625ced584ee40062688475948c315630cd")
    ledger=json.loads(pinned(directory/"ordinals.private.json",1661,"04d9b8cc1d0b464f469ee3d8244cd5220b613c8f85166cc34c4f58b7d9404397"))
    ordinals=[i for i,t,e in ledger]
    check(len(ordinals)==102 and ordinals==sorted(set(ordinals)),"Invalid ledger")
    selected=set(ordinals)
    expected=[]
    for i,raw_row in enumerate(load_protocol(41810).decode_replay_game_events(raw)):
        if i not in selected:
            continue
        row=stripped(raw_row)
        check(row["_eventid"]==27 and row["m_abil"]["m_abilLink"]==172 and row["m_cmdFlags"]==0x100 and
              set(row["m_data"])=={"TargetPoint"} and ledger[len(expected)]==[i,row["_gameloop"],27],
              "Unexpected original event")
        # Rewrite the three declared fields and compare every remaining logical
        # value, including original position, sequence, issuer and absolute loop.
        row["m_vector"]=None
        row["m_cmdFlags"]=0x2100100
        row["m_abil"]["m_abilLink"]=202
        expected.append(row)
    actual=list(target_protocol().decode_replay_game_events(target))
    check(sum(r["_bits"] for r in actual)==8*len(target) and [stripped(r) for r in actual]==expected,
          "Independent source/target logical-field readback differs")
    print("102 source ordinals and all reconstructed fields verified.")


def generic_order_controls(paths):
    """Test whether numerical link 202 appears among other heroes' ordinary point inputs."""
    known=ORIGINAL_THREE | MORE | {
        "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":1191738,
        "23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb":1574655,
        "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093":1235078,
        "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734":1081143,
        "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa":1351155}
    seen=set()
    totals={"human_player_seats":0,"implicit_point_issues":0,"typed_point_issues":0,"typed_202_point_issues":0}
    links={}
    protocol=target_protocol()
    for path in paths:
        key=digest(path.read_bytes())
        check(key in known and key not in seen and path.stat().st_size==known[key],"Unexpected control")
        seen.add(key)
        with closing(MPQArchive(path)) as arc:
            h=protocol.decode_replay_header(arc.header["user_data_header"]["content"])
            check(h["m_version"]["m_build"]==h["m_version"]["m_baseBuild"]==h["m_dataBuildNum"]==98785 and
                  h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected control build/root")
            slots=protocol.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
            participants={s["m_userId"]:s["m_hero"] for s in slots if s["m_control"]==2 and not s["m_observe"]}
            check(len(participants)==10 and b"Abathur" not in participants.values(),"Control contains Abathur")
            raw=arc.read_file("replay.game.events")
        totals["human_player_seats"]+=len(participants)
        consumed=0
        for r in protocol.decode_replay_game_events(raw):
            consumed+=r["_bits"]
            if r["_eventid"]==27 and r["_userid"]["m_userId"] in participants and "TargetPoint" in r["m_data"]:
                if r["m_abil"] is None:
                    totals["implicit_point_issues"]+=1
                else:
                    link=r["m_abil"]["m_abilLink"]
                    totals["typed_point_issues"]+=1
                    totals["typed_202_point_issues"]+=link==202
                    links.setdefault(link,set()).add(participants[r["_userid"]["m_userId"]])
        check(consumed==len(raw)*8,"Incomplete negative control")
    check(seen==known.keys() and totals["typed_202_point_issues"]==0,"Link appears for another hero")
    result=dict(target_build=98785,replays=sorted(seen),**totals,
                distinct_hero_names_with_competing_typed_link_26=len(links.get(26,set())))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description="Run admission tests and optional independent physical readback")
    cli.add_argument("--readback",nargs=2,type=Path,metavar=("SOURCE","DETACHED_DIRECTORY"))
    cli.add_argument("--negative",nargs=12,type=Path)
    args=cli.parse_args()
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(ActiveAttachmentTests))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.readback:
        independent(*args.readback)
    if args.negative:
        generic_order_controls(args.negative)
