from unittest import TestCase, main

from spaced_points_98858 import runs, actor, verify_points


def event(kind,tick,key=None,state=None):
    e=dict(_eventid=kind,_gameloop=tick,m_sequence=key)
    if kind==27:
        e.update(m_cmdFlags=0x100108,m_data={"TargetPoint":{"x":2000,"y":0,"z":1}},
                 m_abil=None,m_unitGroup=None,m_otherUnit=None)
    if state is not None:
        e["m_state"]=state
    return e


class Flat:
    width=height=2
    raw=bytes(80)
    def sample(self,x,y):
        return 0,0


class SpacedPointTests(TestCase):
    def setUp(self):
        self.items=list(enumerate([event(103,1,state=0),event(27,4,7),event(104,4),event(104,5),
                                   event(103,5,state=0),event(105,6,8),event(103,6,8,2)]))
        self.parent={1:dict(self.items[1][1],m_cmdFlags=0x80108,m_vector=None)}
        self.tracks={7:[1]}

    def links(self):
        return [v for _,v in runs(self.items,self.parent,self.tracks)]

    def test_strict_gap(self):
        self.assertEqual(self.links(),[[1,4,6,7,8,[2,3],[2,3]]])
        self.items[0][1]["_gameloop"]=2
        self.assertFalse(self.links())

    def test_existing_points_checked(self):
        self.parent[2]=dict(self.items[2][1],m_sequence=7)
        self.tracks[7].append(2)
        self.assertEqual(self.links()[0][-1],[3])
        self.parent[2]["m_sequence"]=6
        with self.assertRaises(ValueError):
            self.links()

    def test_exclude_foreign_and_mixed_updates(self):
        self.items[2][1]["m_sequence"]=6
        self.assertFalse(self.links())
        self.items[2]=(2,event(105,4))
        self.assertFalse(self.links())

    def test_reused_orders_and_bare_boundary(self):
        self.items.pop(5)
        self.assertTrue(self.links())
        self.items.append((7,event(27,8,8)))
        self.assertFalse(self.links())

    def test_end_gap_and_prior_state(self):
        self.items[4][1]["_gameloop"]=6
        self.assertFalse(self.links())
        self.items[4][1]["_gameloop"]=5
        self.items[0][1]["m_state"]=1
        self.assertFalse(self.links())

    def test_distance_ignores_z_and_rejects_exact_boundary(self):
        points=[dict(x=0,y=0,z=120),dict(x=256,y=0,z=1400)]
        gaps,offsets=[],[]
        with self.assertRaises(ValueError):
            verify_points(points,[Flat(),Flat()],gaps,offsets)
        points[1]["y"]=1
        verify_points(points,[Flat(),Flat()],gaps,offsets)
        self.assertEqual((gaps,offsets),([65537],[1400]))

    def test_lifetime_and_revive_conflict(self):
        states={(2,1):[(1,"HeroExample",4,True)]}
        choices={(2<<18)+1}
        body=self.items[1:5]
        self.assertEqual(actor(body,choices,4,states,{}),"HeroExample")
        with self.assertRaises(ValueError):
            actor(body,choices,4,states,{(2,1):[(3,9)]})
        states[2,1].append((5,"HeroExample",4,False))
        with self.assertRaises(ValueError):
            actor(body,choices,4,states,{})


if __name__=="__main__":
    main()
