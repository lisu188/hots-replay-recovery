"""Synthetic tests for vehicle activation, link uniqueness and output integrity."""
import json
from unittest import TestCase, main
from unittest.mock import patch, MagicMock

from audit_dragon_orders_98858 import compare, periods, roles
from dragon_orders_98858 import activation


def tracker(old=True):
    tr=[]
    for i in range(4):
        t=i*20
        tag=dict(m_unitTagIndex=5+i,m_unitTagRecycle=1,_bits=8)
        tr.extend([dict(tag,_eventid=1,_gameloop=t,m_unitTypeName=b"VehicleDragon",m_controlPlayerId=0),
                   dict(tag,_eventid=3,_gameloop=t+2,m_controlPlayerId=1,m_upkeepPlayerId=1 if old else 11),
                   dict(_bits=8,_eventid=10,_gameloop=t+2,m_eventName=b"DragonKnightActivated",
                        m_fixedData=[dict(m_key=b"TeamID",m_value=4096)]),
                   dict(tag,_eventid=2,_gameloop=t+15)])
    return tr


class TestDragonOrders(TestCase):
    def validate(self,tr,old,raw=b"x"*16):
        with patch("dragon_orders_98858.encode_tracker_events",return_value=b"x"):
            return activation(tr,raw,None,{1:0},old)

    def test_upkeep_differs(self):
        for old in (True,False):
            self.assertEqual(self.validate(tracker(old),old)[8,1],(62,1))
            with self.assertRaisesRegex(ValueError,"upkeep"):
                self.validate(tracker(old),not old)

    def test_wrong_team(self):
        tr=tracker()
        tr[2]["m_fixedData"][0]["m_value"]=8192
        with self.assertRaisesRegex(ValueError,"team"):
            self.validate(tr,True)

    def test_wrong_tracker_bytes(self):
        with self.assertRaisesRegex(ValueError,"Tracker witness"):
            self.validate(tracker(),True,b"x"*15+b"y")

    def test_activation_tick(self):
        tr=tracker()
        tr[2]["_gameloop"]+=1
        with self.assertRaisesRegex(ValueError,"Unmatched activation"):
            self.validate(tr,True)
        with self.assertRaisesRegex(ValueError,"owner interval"):
            periods(tr,{3:(None,1)})

    def test_owner_interval(self):
        self.assertEqual(periods(tracker(),{3:(None,1)})[5,1],(2,15,3))
        with self.assertRaisesRegex(ValueError,"Incomplete intervals"):
            periods(tracker(),{3:(None,2)})

    def test_mode_collision(self):
        modes={("TargetPoint",2):3,("TargetUnit",1):9}
        self.assertEqual(roles(modes),{"TargetPoint":2,"TargetUnit":1})
        for bad in (modes|{("TargetUnit",3):1},{("TargetUnit",2):1,("TargetPoint",2):1},
                    {("TargetPoint",1):1,("TargetUnit",2):0}):
            with self.assertRaisesRegex(ValueError,"Nonunique"):
                roles(bad)

    def test_damaged_projection(self):
        output=MagicMock()
        ledger=[[i,i,27] for i in range(31)]
        read=output.__truediv__.return_value.read_bytes
        read.side_effect=[json.dumps(ledger[:-1]).encode()]
        with self.assertRaisesRegex(ValueError,"ordinal"):
            compare(output,[],ledger)
        read.side_effect=[json.dumps(ledger).encode(),b"x"]
        with self.assertRaisesRegex(ValueError,"payload"):
            compare(output,[],ledger)


if __name__=="__main__":
    main()
