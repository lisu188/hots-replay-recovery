from collections import Counter
from unittest import TestCase

from soldier_schedule_98858 import inputs, schedule


def match():
    events=[dict(_eventid=10,_gameloop=610,m_eventName=b"GatesOpen")]
    events.extend(dict(_eventid=1,_gameloop=0,m_unitTypeName=b"KingsCore",
                       m_unitTagIndex=x,m_unitTagRecycle=1) for x in (4,8))
    for name,tick in ((b"GatesAreOpen",610),(b"MinionsAreSpawning",690)):
        events.extend(dict(_eventid=8,_gameloop=tick,m_upgradeTypeName=name,m_playerId=p,m_count=1)
                      for p in range(1,11))
    events.append(dict(_eventid=2,_gameloop=19521,m_unitTagIndex=8,m_unitTagRecycle=1))
    return events


class SoldierClock(TestCase):
    def test_wave_roles(self):
        plan=list(schedule([691],699))
        self.assertEqual(len(plan),42)
        self.assertEqual(Counter(row[1] for row in plan),
                         {"FootmanMinion":18,"WizardMinion":6,"RangedMinion":18})
        self.assertEqual([x[2:] for x in plan[:6]],[(12,12)]*3+[(11,11)]*3)
        self.assertEqual([t for t,*_ in plan[6:8]],[692,692])
        self.assertEqual(list(schedule([691],692)),plan[:8])
        self.assertEqual(list(schedule([691],690)),[])

    def test_legacy_and_stock_start_at_different_upgrades(self):
        rows=match()
        _,end,starts=inputs(rows,19732,41810)
        self.assertEqual((end,len(starts),starts[0],starts[-1]),(19521,40,691,19450))
        with self.assertRaises(ValueError):
            inputs(rows,19732,98348)
        for e in rows:
            if e.get("m_upgradeTypeName")==b"MinionsAreSpawning":
                e["_gameloop"]=611
        _,_,starts=inputs(rows,19732,98348)
        self.assertEqual((starts[0],starts[1]),(612,1092))

    def test_clock_rejects_mixed_signals(self):
        rows=match()
        rows[-2]["m_playerId"]=9
        with self.assertRaises(ValueError):
            inputs(rows,19732,41810)
        rows=match()
        rows.append(dict(rows[-1],m_unitTagIndex=4))
        with self.assertRaises(ValueError):
            inputs(rows,19732,41810)
