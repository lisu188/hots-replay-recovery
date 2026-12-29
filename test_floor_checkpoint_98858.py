from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from compose_98858 import BRANCHES, generate
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from package_checkpoint_98858 import FLOOR_FIELDS, LANE_FIELDS, digest, validate_defender_orders


class FloorPackage(TestCase):
    def test_composition_needs_parent(self):
        with self.assertRaisesRegex(ValueError,"27,470"):
            generate(None,dict(point=None,phoenix=None,floor_orders=None),Path("unused-floor-test-output"))

    def test_projected_payload_and_latest_field_receipt_must_both_match(self):
        p=target_protocol()
        labels=["defender_orders"]*201+["lane_orders"]*202+["floor_orders"]*125
        ids=[[i,i*3,27] for i in range(len(labels))]
        events=[dict(_event=p.game_event_types[27][1],_eventid=k,_gameloop=t,_userid=dict(m_userId=1),
                     m_sequence=i+1,m_cmdFlags=524552,m_abil=None,m_data={"None":None},m_unitGroup=None,
                     m_vector=None,m_otherUnit=None) for i,t,k in ids]

        def compact(rows):
            return json.dumps(rows,separators=(",",":")).encode()
        def pins(name):
            chosen=[i for i,n in enumerate(labels) if n==name]
            parts=encode_game_events([events[i] for i in chosen],p),compact([ids[i] for i in chosen])
            return [[len(b),digest(b)] for b in parts]

        hashes={name:pins(name) for name in set(labels)}
        branches=dict(hashes,tyrande_heal=True,talent_extension=True)
        records=[compact([i,t,1,k,[labels[i]],[]]) for i,t,k in ids]
        account=b"\n".join(records)+b"\n"+b"[0,0,0,0,null]\n"*(104257-len(records))
        wire,ledger=encode_game_events(events,p),compact(ids)

        def run(b=branches,data=wire,a=account,h=FLOOR_FIELDS):
            validate_defender_orders({"branches":b},data,ledger,a,h)

        with patch.dict(BRANCHES,hashes):
            run()
            for name in hashes:
                with self.assertRaises(ValueError):
                    run(b={k:v for k,v in branches.items() if k!=name})
            with self.assertRaises(ValueError):
                run(h=LANE_FIELDS)
            with self.assertRaises(ValueError):
                run(a=account.replace(b"floor_orders",b"lane_orders",1))
            events[-1]["m_sequence"]+=1
            with self.assertRaises(ValueError):
                run(data=encode_game_events(events,p))
