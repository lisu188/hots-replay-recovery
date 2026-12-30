"""Exercise source ranking, provenance and tree invariants without private replays."""
from copy import deepcopy
from unittest import TestCase

from talent_fourth_98858 import CONTROL, WITNESS
from talent_path_98785 import Choice
from ten_talent_steps_98858 import KAEL, LEVELS, verify


def fixture():
    ordinals = set(range(63)) | set(KAEL.ordinals)
    start = {i: 0 for i in range(51)}
    names = {i: (4, i+10, 1, 1, "T0") for i in start}
    tree = [Choice(f"T{i}", i+1, 1, ()) for i in range(7)]
    predicted = {**start, **{n: t for t, n in enumerate(KAEL.ordinals)}}
    awards = names.copy()
    records = {n: dict(_eventid=110, m_index=0, _gameloop=n+10, _userid={"m_userId": 3}) for n in ordinals}
    trace = []
    cells = {"2/4/7": 1, "1/2/1": 5259}
    for t, n in enumerate(KAEL.ordinals):
        awards[n] = (4, n+10, t+1, 1, tree[t].talent)
        records[n]["m_index"] = t
        trace.append(dict(player=4, ordinal=n, loop=n+10, level=LEVELS[t], index=t, talent=tree[t].talent))
        cells[f"{t+1}/1/{t}"] = 1
    old = dict(rows=[deepcopy(records[n]) for n in start],
               labels={n: "parent" if n in start else "not_a_command" for n in ordinals},
               mapping={n: n if n in start else None for n in ordinals})
    corpus = dict(build=98858, witness=CONTROL, choice=list(WITNESS), coordinates=cells)
    return KAEL, old, records, (start, names, {}), (predicted, awards, {}), dict(choices=trace), corpus, tree


class LaterSelections(TestCase):
    def test_restore_all_earlier_selections(self):
        (ev, awards), extra = verify(*fixture())
        self.assertEqual(len(ev), len(awards))
        self.assertEqual(len(ev), 51)
        self.assertEqual(tuple(r["ordinal"] for r in extra), KAEL.ordinals)
        self.assertEqual((KAEL.inputs, KAEL.total), (101940, 58))

    def test_reject_different_trace(self):
        for name in ("player", "index", "loop", "level", "talent", "ordinal"):
            case = fixture()
            target = case[5]["choices"][-1]
            target[name] = "Unknown" if name == "talent" else target[name]-1
            with self.subTest(field=name), self.assertRaises(ValueError):
                verify(*case)

    def test_reject_different_parent_witness_or_variant(self):
        for part in ("old", "missing", "extra", "coordinate", "target", "row", "sender", "slot", "choice"):
            step, old, records, prior, proposed, trace, corpus, tree = fixture()
            n = step.ordinals[0]
            if part == "old":
                prior[0][0] = 2
            elif part == "missing":
                del proposed[1][n]
            elif part == "extra":
                old["mapping"][n] = 0
            elif part == "coordinate":
                coords = corpus["coordinates"]
                coords["1/1/1"] = coords.pop("1/1/0")
            elif part == "target":
                proposed[0][n] = 1
            elif part == "row":
                old["rows"][3]["m_index"] = 5
            elif part == "sender":
                records[n]["_userid"]["m_userId"] += 1
            elif part == "slot":
                tree[0] = Choice("Other", 1, 1, ())
            else:
                trace["choices"].append(trace["choices"][0])
            with self.subTest(part=part), self.assertRaises(ValueError):
                verify(step, old, records, prior, proposed, trace, corpus, tree)
