from unittest import TestCase, main
from unittest.mock import Mock

from click_extension_98858 import subject


class PrimaryNovaClickTests(TestCase):
    def setUp(self):
        self.tag = (171,1)
        self.row = dict(_eventid=39,_gameloop=51,m_unitTag=(171 << 18) | 1)
        self.states = {self.tag:[(50,"HeroNova",6,True),(55,"HeroNova",6,False),(70,"HeroNova",6,True)]}
        self.owners = Mock()
        self.owners.lookup.return_value = (6,6),"alive"

    def click(self, bits=18, blocked=()):
        return subject(self.row,bits,self.tag,6,self.states,self.owners,blocked)

    def test_strictly_prior_live_birth(self):
        self.assertEqual(self.click(),"alive")
        for t in (49,50,55,56,70):
            self.row["_gameloop"] = t
            self.assertIsNone(self.click())

    def test_revived_and_conflict_boundaries(self):
        self.owners.lookup.return_value = (6,6),"revived"
        self.row["_gameloop"] = 71
        self.assertEqual(self.click(),"revived")
        for block in ((70,71),(71,72)):
            self.assertIsNone(self.click(blocked=[block]))

    def test_tag_layout(self):
        self.assertIsNone(self.click(22))
        self.row["m_unitTag"] = (171 << 22) | 1
        self.assertEqual(self.click(22),"alive")
        for change in (1,1 << 22):
            self.row["m_unitTag"] ^= change
            self.assertIsNone(self.click(22))
            self.row["m_unitTag"] ^= change

    def test_primary_only(self):
        self.states[self.tag][0] = (50,"NovaHoloClone",6,True)
        self.assertIsNone(self.click())
        self.states[self.tag][0] = (50,"HeroNova",5,True)
        self.assertIsNone(self.click())

    def test_role_changes(self):
        for pair,status in (((6,5),"alive"),((5,6),"alive"),((6,6),"ownership_changed")):
            self.owners.lookup.return_value = pair,status
            self.assertIsNone(self.click())

    def test_unrelated_event(self):
        self.row["_eventid"] = 27
        self.assertIsNone(self.click())


if __name__ == "__main__":
    main()
