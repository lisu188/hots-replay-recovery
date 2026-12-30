"""Reject ambiguous, moved or unwitnessed selections without distributing match data."""
from copy import deepcopy
from unittest import TestCase

from audit_ten_hero_talents_98858 import check_stream
from talent_fourth_98858 import CONTROL, WITNESS
from ten_hero_effects_98858 import ALIAS, CHOICES
from ten_hero_talents_98858 import ADDITIONS, source_names, validate


def sample():
    source = [{"_eventid": 0}]*max(90000, max(ADDITIONS)+1)
    ids = list(range(62))+list(ADDITIONS)
    for i in ids:
        source[i] = dict(_eventid=110, _gameloop=i+1, _userid={"m_userId": 1}, m_index=1)
    previous = {i: 1 for i in range(41)}
    before = {i: (1, i+1, 1, 2, "Old") for i in previous}
    mapping = [None]*len(source)
    labels = ["not_a_command"]*len(source)
    for i in previous:
        mapping[i], labels[i] = i, "parent"
    baseline = dict(source=source, rows=source[:41], labels=labels, mapping=mapping)
    names = before.copy()
    selected = {i: source[i] for i in ids}
    coords = {"2/4/7": 1, "1/1/1": 5258}
    # Mix the two sequences in the same order as the recording.
    sequence = {"Barbarian": [23457, 36521, 50051, 67563, 83327], "Anubarak": [55188, 65350, 81111]}
    for who, (hero, steps) in enumerate(sequence.items(), 1):
        for i, (level, name) in zip(steps, CHOICES[hero], strict=True):
            tier = (1, 4, 7, 10, 13, 16, 20).index(level)+1
            names[i] = (who, i+1, tier, 1, name)
            coords[f"{tier}/1/{ADDITIONS[i]}"] = 1
    corpus = dict(build=98858, witness=CONTROL, choice=list(WITNESS), coordinates=coords)
    return baseline, previous, {**previous, **ADDITIONS}, before, names, selected, corpus


class Transfer(TestCase):
    def test_exact_tier_column_index(self):
        args = sample()
        rows = validate(*args)
        self.assertEqual([r["ordinal"] for r in rows], sorted(ADDITIONS))
        coords = args[-1]["coordinates"]
        coords["3/1/8"] = coords.pop("3/1/9")
        with self.assertRaises(ValueError):
            validate(*args)

    def test_previous_owner_index_and_award(self):
        for change in ("earlier", "index", "owner", "talent", "timing", "position"):
            base, previous, current, before, names, selected, corpus = sample()
            owner, loop, tier, col, talent = names[23457]
            if change == "earlier":
                previous[0] = 2
            elif change == "index":
                current[23457] -= 1
            elif change == "owner":
                owner = 2
            elif change == "talent":
                talent = "BarbarianBattleRage"
            elif change == "timing":
                loop -= 1
            else:
                base["mapping"][23457] = 0
            names[23457] = (owner, loop, tier, col, talent)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(base, previous, current, before, names, selected, corpus)

    def test_only_the_four_known_renames(self):
        reverse = {v: k for k, v in ALIAS.items()}
        data = {"choices": [dict(hero=h, level=level, current=name, source=reverse.get(name, name))
                            for h, picks in CHOICES.items() for level, name in picks]}
        self.assertEqual(source_names(data), ALIAS)
        for k in ("hero", "level", "current", "source"):
            wrong = deepcopy(data)
            wrong["choices"][0][k] = "Unknown"
            with self.subTest(k=k), self.assertRaises(ValueError):
                source_names(wrong)

    def test_output_must_be_one_to_one(self):
        event = dict(_eventid=110, _gameloop=42, m_index=9)
        rows = [{"_eventid": 27}, {**event, "_bits": 27}]
        check_stream(rows, [None, 1], {1: event})
        for altered in ([rows[1], rows[1]], rows[::-1], [rows[0], dict(rows[1], m_index=10)]):
            with self.assertRaises(ValueError):
                check_stream(altered, [None, 1], {1: event})
