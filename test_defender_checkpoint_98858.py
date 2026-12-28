import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from compose_98858 import BRANCHES, generate
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from package_checkpoint_98858 import DEFENDER_FIELDS, digest, validate_defender_orders


def sample():
    p=target_protocol()
    name=p.game_event_types[27][1]
    rows=[dict(_event=name,_eventid=27,_gameloop=2*i,_userid=dict(m_userId=1),m_sequence=i+1,
               m_cmdFlags=524552,m_abil=None,m_data={"None":None},m_unitGroup=None,
               m_vector=None,m_otherUnit=None) for i in range(201)]
    data=encode_game_events(rows,p)
    ids=[[i,i*2,27] for i in range(201)]
    ledger=json.dumps(ids,separators=(",",":")).encode()
    pins=[[len(b),digest(b)] for b in (data,ledger)]
    receipt=dict(branches=dict(tyrande_heal=True,talent_extension=True,defender_orders=pins))
    records=[json.dumps([i,t,1,k,["defender_orders"],[]]).encode() for i,t,k in ids]
    accounting=b"\n".join(records)+b"\n"+b"[0,0,0,0,null]\n"*(104257-201)
    return receipt,data,ledger,accounting


class DefenderPackage(TestCase):
    def test_composition_needs_parent(self):
        with self.assertRaisesRegex(ValueError,"27,067"):
            generate(None,dict(point=None,phoenix=None,defender_orders=None),Path("unused-defender-test-output"))

    def test_binding_and_accounting(self):
        receipt,data,ledger,account=sample()
        with patch.dict(BRANCHES,defender_orders=receipt["branches"]["defender_orders"]):
            validate_defender_orders(receipt,data,ledger,account,DEFENDER_FIELDS)
            for args in ((data,ledger,account,""),
                         (data,ledger,account[:-17],DEFENDER_FIELDS),
                         (data,ledger,account.replace(b"defender_orders",b"other",1),DEFENDER_FIELDS),
                         (data,ledger,account.replace(b"defender_orders",b'defender_orders", "old',1),DEFENDER_FIELDS),
                         (data,ledger.replace(b"[0,0,27]",b"[0,1,27]",1),account,DEFENDER_FIELDS),
                         (data,ledger.replace(b"[0,0,27]",b"[1,0,27]",1),account,DEFENDER_FIELDS)):
                with self.assertRaises(ValueError):
                    validate_defender_orders(receipt,*args)
            del receipt["branches"]["tyrande_heal"]
            with self.assertRaises(ValueError):
                validate_defender_orders(receipt,data,ledger,account,DEFENDER_FIELDS)
