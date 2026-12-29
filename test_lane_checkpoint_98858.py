import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from compose_98858 import BRANCHES, generate
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from package_checkpoint_98858 import DEFENDER_FIELDS, LANE_FIELDS, digest, validate_defender_orders


def sample():
    p=target_protocol()
    name=p.game_event_types[27][1]
    ids=[[i,i*2,27] for i in range(403)]
    events=[dict(_event=name,_eventid=k,_gameloop=t,_userid=dict(m_userId=1),m_sequence=i+1,
                 m_cmdFlags=524552,m_abil=None,m_data={"None":None},m_unitGroup=None,
                 m_vector=None,m_otherUnit=None) for i,t,k in ids]
    def compact(rows):
        return json.dumps(rows,separators=(",",":")).encode()
    def pins(selected):
        return [[len(b),digest(b)] for b in (encode_game_events(events[selected],p),compact(ids[selected]))]
    branches={"defender_orders":pins(slice(1,None,2)),"lane_orders":pins(slice(0,None,2))}
    records=[json.dumps([i,t,1,k,["defender_orders" if i%2 else "lane_orders"],[]]).encode() for i,t,k in ids]
    accounting=b"\n".join(records)+b"\n"+b"[0,0,0,0,null]\n"*(104257-403)
    return branches,encode_game_events(events,p),compact(ids),accounting


class LanePackage(TestCase):
    def test_composition_needs_parent(self):
        with self.assertRaisesRegex(ValueError,"27,268"):
            generate(None,dict(point=None,phoenix=None,lane_orders=None),Path("unused-lane-test-output"))

    def test_interleaved_orders_are_bound_independently(self):
        pins,data,ledger,account=sample()
        branches=dict(pins,tyrande_heal=True,talent_extension=True)
        def run(b=branches,l=ledger,a=account,h=LANE_FIELDS):
            validate_defender_orders({"branches":b},data,l,a,h)
        with patch.dict(BRANCHES,pins):
            run()
            for field in (DEFENDER_FIELDS,""):
                with self.assertRaises(ValueError):
                    run(h=field)
            for name in branches:
                with self.assertRaises(ValueError):
                    run(b={k:v for k,v in branches.items() if k!=name})
            for name in pins:
                with self.assertRaises(ValueError):
                    run(b={**branches,name:[]})
            for change in (account.replace(b"lane_orders",b"defender_orders",1),
                           account.replace(b"lane_orders",b'lane_orders", "old',1),
                           account.replace(b"lane_orders",b"other",1)):
                with self.assertRaises(ValueError):
                    run(a=change)
            with self.assertRaises(ValueError):
                run(l=ledger.replace(b"[0,0,27]",b"[404,0,27]",1))
