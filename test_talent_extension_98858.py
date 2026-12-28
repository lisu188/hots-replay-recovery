"""Positive and adversarial checks for the TEN fourth-column extension."""
from collections import Counter
import json
from pathlib import Path
from unittest import TestCase

from audit_talent_extension_98858 import validate
from talent_extension_98858 import DIRECT, cell_coverage, qualify, rows_for
from talent_fourth_98858 import CONTROL, WITNESS, collect


def report():
    here = Path(__file__).parent
    folder = here/"observations" if (here/"observations").is_dir() else here
    return json.loads((folder/"talent-fourth-98858.json").read_bytes())


def fixture():
    # The test represents only the gating relationships. The map pins and the
    # actual owner, name and level checks are exercised by the full audit.
    early = set(range(28))
    extra = set(range(100,110))
    all_rows = early | DIRECT | extra
    named, indices, prior = {}, {}, []
    for n in range(70-len(all_rows)):
        prior.append(dict(source_ordinal=200+n,result="missing_talent"))
    for n in sorted(all_rows):
        if n in DIRECT:
            who, tick, tier, col, flag = sorted(DIRECT).index(n)+1, 200, 2, 4, "no_physical_tier_column_reference"
        elif n in extra:
            who, tick, tier, col, flag = 1, 500, 3, 1, "earlier_tier_unresolved"
        else:
            who, tick, tier, col, flag = 1, 10, 1, 1, "projected"
        name = f"choice{n}"
        named[n] = (who,tick,tier,col,name)
        indices[n] = 6 if n in DIRECT else 0
        prior.append(dict(source_ordinal=n,result=flag,target_index=indices[n],target_tier=tier,
                          target_column=col,target_talent=name))
    return dict(purchases=prior), indices, named, Counter({(2,4):1,(3,1):10})


class FourthTests(TestCase):
    def test_exact_recorded_coordinate(self):
        record = report()
        cells = cell_coverage(record)
        self.assertEqual(cells[2,4], 1)
        self.assertEqual(cells[7,5], 12)
        self.assertEqual((record["witness"],tuple(record["choice"])), (CONTROL,WITNESS))

    def test_other_columns_cannot_substitute(self):
        data = report()
        vals = data["coordinates"]
        vals["2/3/6"] += vals.pop("2/4/7")
        with self.assertRaisesRegex(ValueError, "fourth column"):
            cell_coverage(data)
        vals["2/5/7"] = 1
        with self.assertRaisesRegex(ValueError, "Invalid stock cell"):
            cell_coverage(data)

    def test_stock_index_not_a_map_index(self):
        args = fixture()
        earlier, added = qualify(*args)
        self.assertEqual((len(earlier), len(added)), (28,13))
        args[1][14242] = WITNESS[1]
        with self.assertRaisesRegex(ValueError, "map-specific"):
            qualify(*args)

    def test_wrong_owner_or_loop(self):
        for who, tick in ((4,500), (1,200), (1,10)):
            args = fixture()
            args[2][100] = (who,tick,*args[2][100][2:])
            with self.assertRaisesRegex(ValueError, "dependent"):
                qualify(*args)

    def test_earlier_gap(self):
        args = fixture()
        next(r for r in args[0]["purchases"] if r["source_ordinal"] == 100)["result"] = "missing_talent"
        with self.assertRaisesRegex(ValueError, "dependent"):
            qualify(*args)

    def test_no_physical_cell(self):
        for key in ((3,1),(2,4)):
            args = fixture()
            del args[-1][key]
            with self.assertRaisesRegex(ValueError, "stock coordinate"):
                qualify(*args)

    def test_selector_ordinal_and_owner(self):
        _, predicted, named, _ = fixture()
        source = {14242:dict(_gameloop=200,_eventid=110,m_index=7)}
        rows, awards = rows_for([14242], predicted, named, source)
        self.assertEqual((rows[14242]["m_index"],source[14242]["m_index"],awards[0]["_gameloop"]), (6,7,201))
        source[14242]["_gameloop"] = 199
        with self.assertRaisesRegex(ValueError, "timing"):
            rows_for([14242], predicted, named, source)

    def test_change_in_receipt(self):
        _, predicted, _, _ = fixture()
        previous = set(range(28))
        result = dict(files={}, extension={}, direct=list(DIRECT),dependent=list(range(100,110)),
                      changes=[dict(ordinal=n,after=i) for n,i in predicted.items() if n not in previous])
        rows = {n:dict(m_index=i) for n,i in predicted.items()}
        validate(result, {}, {}, rows, previous)
        result["changes"][0]["after"] += 1
        with self.assertRaisesRegex(ValueError, "indices"):
            validate(result, {}, {}, rows, previous)

    def test_missing_new_control(self):
        data = report()
        prior = dict(build=98858,root=data["root"],captures={i:{"game":i} for i in range(72)},
                     summary=dict(recordings=72,tier_two_fourth=0,pairs=4726,coordinates={"1/1/0":4726}))
        with self.assertRaisesRegex(ValueError,"fourth column"):
            collect(prior, [])
