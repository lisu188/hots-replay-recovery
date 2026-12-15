from unittest import TestCase

from project_activation_pairs_98858 import continuations
from verify_activation_pairs_98858 import follow, point_conditions


def event(i,t,k,q=None,**values):
    return i,dict(_userid={"m_userId":1},_eventid=k,_gameloop=t,m_sequence=q,**values)


def stream(*,unit=False,jump=False):
    first = {"m_tag":20} if unit else {"x":0,"y":0}
    next_key = 13 if jump else 12
    items = [event(0,8,27,10,m_abil=None,m_cmdFlags=0x100108,m_otherUnit=None,m_unitGroup=None,
                   m_data={"TargetPoint":{"x":2000,"y":2000}}),
             event(1,10,103,m_state=0),event(2,13,105 if unit else 104,11,m_target=first),
             event(3,13,103,11,m_state=2),event(4,14,104,m_target={"x":500,"y":0}),
             event(5,15,103,m_state=0),event(6,16,104,next_key,m_target={"x":500,"y":800}),
             event(7,16,103,next_key,m_state=2)]
    orders = {2:dict(m_data={("TargetUnit" if unit else "TargetPoint"):first})}
    if not jump:
        orders[6] = dict(m_data={"TargetPoint":{"x":500,"y":800}})
    return items,orders


class ConditionalPairTests(TestCase):
    def test_timing(self):
        for gap,n,method in ((3,2,"point_three"),(2,0,"point_two_empty"),(2,5,"point_two_long")):
            point_conditions(method,11,n,gap,27,12,False)
        for args in ((1,1,27,12,False),(2,2,27,12,False),(3,2,27,13,False),(3,1,105,12,False)):
            with self.assertRaises(ValueError):
                point_conditions("point_three",11,args[1],args[0],*args[2:])

    def test_forward_and_reverse(self):
        for unit,jump,method,ids in ((False,False,"point_three",[4,5]),(True,False,"next",[5]),
                                     (False,True,"jump",[4,5]),(True,True,"jump",[4,5])):
            items,orders = stream(unit=unit,jump=jump)
            (i,events,b,name), = continuations(items,orders)
            self.assertEqual((i,name,[a for a,_ in events]),(2,method,ids))
            uses = {(1,13 if jump else 12):[6,7]}
            record = [i,0,None,method,b,ids]
            values = list(range(len(items)))
            self.assertEqual(follow(i,record,values,i,uses,dict(items),orders),ids)
            with self.assertRaises(ValueError):
                follow(i,record[:-1]+[ids[:-1]],values,i,uses,dict(items),orders)

    def test_no_alias_for_repeated_unit(self):
        items,orders = stream(unit=True,jump=True)
        items[4] = event(4,14,105,m_target={"m_tag":20})
        (start,parts,right,kind), = continuations(items,orders)
        self.assertEqual((start,right,kind,[n for n,_ in parts]),(2,7,"jump",[5]))

    def test_wrong_boundary_and_threshold(self):
        items,orders = stream()
        items[4][1]["m_target"]["x"] = 256
        with self.assertRaises(ValueError):
            list(continuations(items,orders))
        items,orders = stream(jump=True)
        items[6][1]["_gameloop"] = 15
        items[7][1]["_gameloop"] = 15
        self.assertFalse(list(continuations(items,orders)))
