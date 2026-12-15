from unittest import TestCase

from command_bearings_98858 import angle, contrasts, edges, preference
from modern_command_bearings_98858 import repeated


def event(n,t,k,q=None,**rest):
    return dict(i=n,_gameloop=t,_eventid=k,m_sequence=q,**rest)


def order(n,t,q,flags):
    return event(n,t,27,q,m_cmdFlags=flags,m_abil=None,m_unitGroup=None,m_otherUnit=None,
                 m_data={"TargetPoint":{"x":200,"y":0}})


def scenario(width):
    word = (17<<width)+1
    actor = 3,"HeroTest",word
    life = {(17,1):[(5,"HeroTest",3,True)]}
    select = event(0,8,28,m_controlGroupId=10,
                   m_delta=dict(m_removeMask={"None":None},m_addUnitTags=[word]))
    prior = order(1,10,9,0x100108 if width==18 else 0x80108)
    end = event(2,12,103,None if width==18 else 9,m_state=0)
    if width==18:
        point = event(3,14,104,10,m_target={"x":0,"y":200})
        return actor,life,[select,prior,end,point,event(4,14,103,10,m_state=2)]
    issue = order(3,14,10,0x80108)
    issue["m_data"]["TargetPoint"].update(x=0,y=200)
    return actor,life,[select,prior,end,issue]


class BearingTests(TestCase):
    def test_integer_tolerances(self):
        origin = 0,0
        self.assertIsNone(angle(origin,origin,(5,2)))
        self.assertIsNone(angle(origin,(1,0),origin))
        for point,expected in [((128,1),"near"),((127,1),"between"),((15,1),"far"),
                               ((16,1),"between"),((-500,0),"far"),((0,-1),"far")]:
            self.assertEqual(angle(origin,(1,0),point),expected)
        self.assertEqual(preference(origin,(0,3),(8,0),(0,4)),"current")
        self.assertEqual(preference(origin,(8,0),(8,0),(0,4)),"previous")
        self.assertEqual(preference(origin,(5,0),(80,0),(200,1)),"both")

    def test_different_grammars_same_points(self):
        old,life,stream = scenario(18)
        modern,life2,other = scenario(22)
        one, = contrasts(stream,old,life)
        two, = repeated(other,modern,life2)
        self.assertEqual(one[1],"pair")
        self.assertEqual(two[1],"repeat")
        self.assertEqual(one[2:],two[2:])
        self.assertEqual(list(repeated(stream,modern,life2)),[])
        self.assertEqual(list(contrasts(other,old,life)),[])

    def test_require_physical_adjacency_and_actor(self):
        for index,change in ((4,dict(i=7)),(4,dict(m_sequence=11)),(4,dict(m_state=1)),
                             (2,dict(_gameloop=14)),(0,dict(m_controlGroupId=9)),
                             (1,dict(m_cmdFlags=0x100))):
            actor,life,items = scenario(18)
            items[index].update(change)
            self.assertEqual(list(contrasts(items,actor,life)),[])
        actor,life,items = scenario(18)
        items.append(event(8,16,104,10,m_target={"x":443,"y":88}))
        self.assertEqual(list(contrasts(items,actor,life)),[])

    def test_observer_must_be_continuous(self):
        actor,life,_ = scenario(18)
        def snap(t,x):
            return event(t,t,105,m_target=dict(m_tag=actor[2],m_snapshotControlPlayerId=3,
                         m_snapshotUpkeepPlayerId=3,m_snapshotPoint={"x":x,"y":5}))
        def pairs(h):
            return edges(h,{4:actor},{4:3,2:1,5:7},life)[4]
        a,b = snap(11,10),snap(12,21)
        self.assertEqual(pairs({4:[a,b]}),{})
        self.assertEqual(pairs({2:[a],5:[b]}),{})
        self.assertEqual(pairs({2:[a,snap(11,56),b]}),{})
        self.assertEqual(pairs({2:[a,a,b]})[11],(2,(10,5),(21,5),5))
        life[(17,1)].append((12,"HeroTest",3,False))
        self.assertEqual(pairs({2:[a,b]}),{})

    def test_modern_key_and_previous_descriptor(self):
        for index,change in ((3,dict(m_sequence=9)),(2,dict(m_sequence=8)),
                             (3,dict(m_cmdFlags=1)),(1,dict(m_cmdFlags=1))):
            actor,life,items = scenario(22)
            items[index].update(change)
            self.assertEqual(list(repeated(items,actor,life)),[])
