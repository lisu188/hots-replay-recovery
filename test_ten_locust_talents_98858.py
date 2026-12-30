"""Exercise the position evidence and earlier stream checks without any recorded matches."""
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase

from talent_fourth_98858 import CONTROL, WITNESS
from ten_locust_talents_98858 import NEW, coordinates, prove_prior


def sample():
    original = {i: 1 for i in range(49)}
    proposed = {**original, 67599: 18, 85330: 23}
    before = {i: (1, i+1, 1, 1, "Original") for i in original}
    after = {**before, **NEW}
    chosen = {i: dict(_eventid=110, _gameloop=i+1, _userid={"m_userId": 0}, m_index=1) for i in range(68)}
    for n, old in zip(NEW, (20, 25), strict=True):
        chosen[n] = dict(_eventid=110, _gameloop=NEW[n][1], _userid={"m_userId": 8}, m_index=old)
    baseline = dict(mapping={i: i if i in original else None for i in chosen},
                    labels={i: "parent" if i in original else "not_a_command" for i in chosen},
                    rows=[deepcopy(chosen[i]) for i in original])
    return baseline, original, proposed, before, after, chosen


def position_fixture():
    _, _, proposed, _, current, chosen = sample()
    coords = {"2/4/7": 1, "1/1/1": 5262, "6/3/17": 1, "7/4/23": 3}
    corpus = dict(build=98858, witness=CONTROL, choice=list(WITNESS), coordinates=coords)
    tree = [SimpleNamespace(tier=1, column=1, talent="Other", requires=()) for _ in range(24)]
    for n, (_, _, t, c, name) in NEW.items():
        tree[proposed[n]] = SimpleNamespace(tier=t, column=c, talent=name, requires=())
    return corpus, proposed, current, chosen, tree


class LocustChoices(TestCase):
    def test_exact_parent(self):
        for case in ("original", "loop", "old_name", "index", "mapping", "sender", "label", "talent", "prior"):
            values = sample()
            raw, before, after, labels, names, selection = values
            if case == "original":
                events, awards = prove_prior(*values)
                self.assertEqual(len(events), 49)
                self.assertEqual(len(awards), 49)
                continue
            if case == "loop":
                selection[85330]["_gameloop"] -= 1
            elif case == "old_name":
                labels[0] = names[1]
            elif case == "index":
                after[0] += 1
            elif case == "mapping":
                raw["mapping"][67599] = 0
            elif case == "sender":
                selection[67599]["_userid"]["m_userId"] += 1
            elif case == "label":
                raw["labels"][85330] = "parent"
            elif case == "talent":
                names[67599] = names[85330]
            else:
                raw["rows"][3]["m_index"] = 2
            with self.subTest(case=case), self.assertRaises(ValueError):
                prove_prior(raw, before, after, labels, names, selection)

    def test_distinguish_position_from_exact_index(self):
        entries = coordinates(*position_fixture())
        self.assertEqual([(r["source_index"], r["selector"], r["coordinate_and_index_count"]) for r in entries],
                         [(20, 18, 0), (25, 23, 3)])

    def test_no_guessing_from_nearby_cells(self):
        for case in ("missing", "ambiguous", "prerequisite", "witness", "title", "index", "different_tree"):
            values = position_fixture()
            corpus, proposed, _, _, tree = values
            if case == "missing":
                tree[18].column = 2
            elif case == "ambiguous":
                tree[17] = tree[18]
            elif case == "prerequisite":
                tree[23].requires = ("Other",)
            elif case == "witness":
                coords = corpus["coordinates"]
                coords["6/2/17"] = coords.pop("6/3/17")
            elif case == "title":
                tree[23].talent = tree[18].talent
            elif case == "index":
                proposed[67599] = 17
            else:
                tree[17], tree[18] = tree[18], tree[17]
                proposed[67599] = 17
            with self.subTest(case=case), self.assertRaises(ValueError):
                coordinates(*values)
