"""Write the orders of TEN whose ability had no current number until now.

`ability_numbers_98858.py` supplies the numbers. In build 41810 an active talent was an item, so its order named the item
and a command of it. In build 98858 the same talent is an ability of the hero with a number of its own. An order form is
accepted if old recordings show it for this ability and current recordings show its flags for this kind of target.
Units, selections and later records are treated as in `unit_orders_98858.py`.
"""
from argparse import ArgumentParser
import json
from pathlib import Path

from ability_numbers_98858 import USE, current_flags
import role_controls_98858 as roles
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, check, digest
from offline_checkpoint_98858 import record
from sparse_extension_98858 import baseline, extend
from fire_records_98858 import source_descriptor
from unit_orders_98858 import FEWEST, additions, evidence, order_forms

BASE = (12022269, "a7e08030a9dd4c5f5953c7ff960024d1d11b12f124754efc2430d977cd82796d")
ABILITIES = ("ability-numbers-98858.json", (11593, "420ca51f8618ad81b6f98c3a440be86b5e6218a702f289ce4661b900030c7462"))
BRANCH = "ability-orders-v1"


def abilities(folder):
    """Return the table of abilities and the order flags that enough current recordings contain."""
    def read(name, pin):
        raw = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        check((len(raw), digest(raw)) == pin, "Different evidence")
        return json.loads(raw)
    return read(*ABILITIES)["translations"], {form for form, (_, games) in read(*USE)["flags"].items() if games >= FEWEST}


def translations(old, states, table, seen):
    """Return the current form of every order descriptor with an ability of the table, and the accepted order shapes."""
    known, forms, shapes = order_forms(old), {}, set()
    for e in old["source"]:
        if e["_eventid"] != 27 or e["m_abil"] is None:
            continue
        item, ability = e["m_otherUnit"], e["m_abil"]
        what = ability["m_abilLink"] if item is None else states[divmod(item, 1 << 18)][0][1]
        found = table.get("%s/%d" % (what, ability["m_abilCmdIndex"]))
        if found is None:
            continue
        check(ability["m_abilCmdData"] is None and e["m_unitGroup"] is None, "Unexpected order")
        form = dict(m_cmdFlags=current_flags(e["m_cmdFlags"]), m_abil=dict(ability, m_abilLink=found["number"], m_abilCmdIndex=0),
                    m_vector=None, m_otherUnit=None, m_unitGroup=None)
        key = source_descriptor(e)
        check(known.get(key, form) == form, "An earlier stage used another number")
        forms[key] = form
        shapes.update("%s/%d/0/%s" % (flags, found["number"], kind) for kind, flags in (f.split("/") for f in found["forms"])
                      if kind + "/" + flags in seen)
    return forms, shapes


def build(source, projection, intervals, observations):
    old, view, proof = baseline(source, projection, BASE), roles.collect(source, SOURCE), evidence(observations)
    forms, shapes = translations(old, view["states"], *abilities(observations))
    proof["forms"] |= shapes
    records, updates, merged, info = additions(old, view, windows(source, intervals)[3:], proof, 42, forms)
    return extend(old, records, updates, merged, BRANCH, dict(info, references=[ABILITIES[1][1], USE[1][1]]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "intervals", "observations", "output"):
        cli.add_argument(name, type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    check(not output.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), indent=2, sort_keys=True))
