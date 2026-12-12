from unittest import TestCase, main

from audit_interposed_closes_98858 import recover


def event(kind,tick,key=None,**extra):
    r=dict(_eventid=kind,_gameloop=tick,_userid={"m_userId":0},m_sequence=key)
    if kind==27:
        r.update(m_cmdFlags=0x100108,m_data={"TargetPoint":{"x":2000,"y":0,"z":1}},
                 m_abil=None,m_unitGroup=None,m_otherUnit=None)
    r.update(extra)
    return r


class InterpositionAuditTests(TestCase):
    def setUp(self):
        ability=dict(m_abilLink=31,m_abilCmdIndex=0,m_abilCmdData=None)
        self.rows=[event(27,4,7),event(104,4),event(103,5,m_state=0),
                   event(27,6,8,m_abil=ability,m_cmdFlags=0x100),event(27,6,9)]
        self.parent={i:dict(self.rows[i],m_cmdFlags=0x80108,m_vector=None) for i in (0,4)}
        self.parent[1]=dict(self.rows[1],m_sequence=7)
        self.parent[3]=dict(self.rows[3],m_vector=None,m_abil=dict(ability,m_abilLink=26))

    def test_exact_key_and_no_prefix(self):
        self.assertEqual(self.result()[2][1],[2,0,3,4,7,8,9,[1]])
        self.parent.pop(1)
        self.assertEqual(recover({0:[(i,r) for i,r in enumerate(self.rows) if i!=1]},self.parent)[2][1][-1],[])

    def result(self):
        return recover({0:list(enumerate(self.rows))},self.parent)

    def test_no_skipped_or_reused_key(self):
        self.rows[4]["m_sequence"]=10
        self.assertFalse(self.result())
        self.rows[4]["m_sequence"]=9
        self.rows.append(event(104,7,9))
        self.assertFalse(self.result())

    def test_negative_boundary(self):
        self.rows[2]["_gameloop"]=4
        self.assertFalse(self.result())
        self.rows[2]["_gameloop"]=6
        self.assertFalse(self.result())

    def test_prior_update_and_missing_order(self):
        self.rows[1]["m_sequence"]=6
        self.assertFalse(self.result())
        self.rows[1]["m_sequence"]=None
        self.parent.pop(3)
        self.assertFalse(self.result())

    def test_changed_ability_or_parent(self):
        self.parent[3]["m_abil"]["m_abilLink"]=27
        with self.assertRaisesRegex(ValueError,"interposed"):
            self.result()
        self.rows[3]["m_cmdFlags"]=0x100108
        self.assertFalse(self.result())

    def test_reset_or_mixed_update(self):
        for kind in (25,28,29,101,102,105):
            self.rows[1]["_eventid"]=kind
            self.assertFalse(self.result())

    def test_missing_last_issuer_and_nonzero_close(self):
        self.rows[2]["m_state"]=2
        self.assertFalse(self.result())
        self.rows[2]["m_state"]=0
        self.parent.pop(4)
        self.assertFalse(self.result())

    def test_following_order_can_have_its_own_subsequent_update(self):
        self.rows.append(event(104,7))
        self.parent[5]=event(104,7,9)
        self.assertIn(2,self.result())
        self.parent[5]["m_sequence"]=7
        self.assertFalse(self.result())


if __name__=="__main__":
    main()
