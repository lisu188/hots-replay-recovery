from collections import Counter, defaultdict
from unittest import TestCase

from activation_boundaries_98858 import collect, intervals
from activation_bound_inputs_98858 import point_additions, windows
from audit_activation_bound_inputs_98858 import recover


def event(n,t,k,q,**extra):
    return dict(i=n,_gameloop=t,_eventid=k,_userid={"m_userId":3},m_sequence=q,**extra)


def history(key=15):
    return [event(0,100,27,12,m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,m_otherUnit=None,
                  m_data={"TargetPoint":{"x":2000,"y":4000,"z":0}}),
            event(1,101,104,None,m_target={"x":1743,"y":4000,"z":0}),
            event(2,101,103,None,m_state=0),
            event(4,104,104,key,m_target={"x":4000,"y":5000,"z":0}),
            event(5,104,103,key,m_state=2)]


def adapt(stream):
    items = [(e["i"],{k:v for k,v in e.items() if k!="i"}) for e in stream]
    return items,{0:dict(items[0][1],m_cmdFlags=0x80108,m_vector=None)}


class BoundaryChecks(TestCase):
    def test_key_gap_and_recorded_points(self):
        for key,kind,size in ((13,"next",1),(15,"jump",2)):
            records = history(key)
            self.assertEqual(list(intervals(records,41810)),[(0,0,3,4,"issue","point",kind)])
            items,base = adapt(records)
            held, = windows(items,base)
            self.assertEqual(held[2],2)
            actual,ledger,links,stats = recover({3:items},base)
            self.assertEqual(len(actual),size)
            self.assertEqual(links[0][:5],[0,2,5,12,key])
            self.assertTrue(all(v["m_sequence"]==12 for v in actual))
            added = list(point_additions(items[0][1],held[1],kind,base))
            self.assertEqual(len(added),size-1)
            self.assertEqual(len(ledger),len(actual))
            self.assertEqual(stats,{kind:1})

    def test_inventory_does_not_assume_one_close(self):
        for n in (0,1,2):
            rows = history()
            rows[2:3] = [rows[2]]*n
            data = defaultdict(Counter)
            collect(rows,41810,data,{})
            self.assertEqual(data["issue/jump"][("none","one","many")[n]],1)
            items,base = adapt(rows)
            self.assertEqual(len(list(windows(items,base))),int(n==1))

    def test_deny_broken_epochs(self):
        for idx,change in ((4,dict(i=6)),(4,dict(m_state=1)),(4,dict(_gameloop=105)),
                           (3,dict(m_sequence=16)),(1,dict(m_sequence=11)),
                           (2,dict(m_sequence=12)),(0,dict(m_cmdFlags=0x108)),
                           (0,dict(m_sequence=16))):
            records = history()
            records[idx].update(change)
            items,base = adapt(records)
            self.assertEqual(list(windows(items,base)),[])
            self.assertEqual(recover({3:items},base)[0],[])

    def test_bare_and_same_tick(self):
        records = history()
        del records[3]
        items,base = adapt(records)
        window, = windows(items,base)
        self.assertEqual(window[-2:],("bare","jump"))
        records[2]["_gameloop"] = records[-1]["_gameloop"]
        items,base = adapt(records)
        self.assertFalse(list(windows(items,base)))

    def test_mixed_and_too_short(self):
        items,base = adapt(history())
        head = items[0][1]
        point = items[1]
        changed = (2,dict(point[1],_eventid=105))
        self.assertEqual(list(point_additions(head,[point,changed],"jump",base)),[])
        point[1]["m_target"]["x"] += 1
        with self.assertRaises(ValueError):
            list(point_additions(head,[point],"jump",base))
