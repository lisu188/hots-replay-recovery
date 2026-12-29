"""Work out which number client 98858 gives to a unit type that no recording of this build shows.

A recorded unit target names its type by number. The client hands these numbers out while it loads its catalogs: a type
gets the next number when it is declared, or earlier, when a field that refers to units names it. Counting through the
catalogs in load order reproduces the order of the numbers. A few constant steps between the count and the real numbers
stay unexplained, so a type is only given a number if the nearest known types before and after it show the same step.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from literal_inputs_98785 import check, digest, pinned

CATALOGS = (10377149, "e6f5cb365585124eb9c01fbf8bfce68fdd9c4dd89a8c7fd4818c2df937bf593d")
INCLUDES = {"core": (116, "79bfc0b25f7e2ac70960bd4327d8cc61a08c23449a1800dec945f895881005dc"),
            "heroesdata": (310737, "1188cd9b6f86e266052c262f1a764109c001c42ff41df6cd2f22995aec843e66")}
SITUATIONS = "target-situations-98858.json"
BASE = "mods/%s.stormmod/base.stormdata/"
LAST = 950  # Types of heroes added later follow a different load order.
# Fields whose value is a unit type. Fields of actors name units too, but do not create numbers.
UNIT_FIELDS = {
    "CUnit@id", "CUnit@parent", "CUnit/LeaderAlias@value", "CUnit/SelectAlias@value", "CUnit/SubgroupAlias@value",
    "CUnit/ReviveType@value", "CUnit/HotkeyAlias@value", "CHero/Unit@value", "CHero/HeroAbilArray@Unit",
    "CHero/AlternateUnitArray@value", "CEffectLaunchMissile/AmmoUnit@value", "CEffectLaunchMissileAdvanced/AmmoUnit@value",
    "CEffectCreateUnit/SpawnUnit@value", "CAbilEffectTarget/ProducedUnitArray@value", "CAbilEffectTarget/PlaceUnit@value",
    "CAbilEffectTarget/Placeholder@value", "CAbilEffectInstant/ProducedUnitArray@value", "CAbilMorph/InfoArray@Unit",
    "CAbilArmMagazine/InfoArray@Unit", "CValidatorUnitType/Value@value", "CValidatorLocationPlacement/Unit@value",
    "CRequirementCountUnit/Count@Link", "CCharacter/Unit@value", "CRace/StartingUnitArray@Unit", "CPreloadUnit/Link@value",
    "CConfig/MapUnitArray@value", "CVODefinition/UnitKillInteractionArray@Target"}
# Entries that name a unit by default if they and their parents leave the field out.
DEFAULTS = {"CEffectLaunchMissile": ("AmmoUnit", "{}Weapon"), "CEffectLaunchMissileAdvanced": ("AmmoUnit", "{}Weapon"),
            "CHero": ("Unit", "Hero{}"), "CPreloadUnit": ("Link", "{}")}


def load_order(names, includes):
    """List the catalog files: each module's own files by name, then the files it includes in the listed order."""
    order = []
    for module, listed in includes.items():
        base = BASE % module
        listed = [base + path for path in listed]
        own = [n for n in names if n.startswith(base + "gamedata/") and "/" not in n[len(base + "gamedata/"):]]
        order += sorted(set(own) - set(listed)) + [n for n in listed if n in names]
    return order


def included(raw):
    return [e.get("path").lower().replace("\\", "/") for e in ElementTree.fromstring(raw) if e.tag == "Catalog"]


def fields(element, path):
    """Yield every (field, value) of an entry in the order of the file."""
    for name, value in element.attrib.items():
        yield path + "@" + name, value
    for child in element:
        yield from fields(child, path + "/" + child.tag)


def count(documents):
    """Return {unit type: position} for the order in which the catalogs first mention each type."""
    position, inherited = {}, {}
    for document in documents:
        for entry in ElementTree.fromstring(document):
            name, template = entry.get("id"), entry.get("default") == "1"
            if entry.tag in DEFAULTS and name:
                field, form = DEFAULTS[entry.tag]
                own = [e.get("value") for e in entry.findall(field)]
                value = own[-1] if own else inherited.get((form, entry.get("parent")))
                if value is None and not template:
                    value = form.format(name)
                    position.setdefault(value, len(position))
                inherited[form, name] = value
            if template and entry.tag != "CUnit":
                continue
            for field, value in fields(entry, entry.tag):
                if field in UNIT_FIELDS and value and "##" not in value:
                    position.setdefault(value, len(position))
    return position


def place(name, position, known):
    """Return (number, type before, type after), or None unless both neighbours show the same step."""
    if name not in position:
        return None
    rows = [(position[n], n) for n in known if n in position]
    before = max((r for r in rows if r[0] < position[name]), default=None)
    after = min((r for r in rows if r[0] > position[name]), default=None)
    if before is None or after is None or known[before[1]] - before[0] != known[after[1]] - after[0]:
        return None
    return position[name] + known[before[1]] - before[0], before[1], after[1]


def observed(situations):
    """Take the types that recordings show with one number, unless other types have it too.

    A unit that changes its type keeps the number it was created with, so a ruin shows the number of the tower.
    """
    seen = {name: int(*numbers) for name, numbers in situations["builds"]["98858"]["type_numbers"].items() if len(numbers) == 1}
    types = Counter(seen.values())
    return {name: number for name, number in seen.items() if types[number] == 1 and number < LAST}


def measure(catalogs, core, heroesdata, situations, wanted):
    lists = {"core": included(pinned(core, *INCLUDES["core"])), "heroesdata": included(pinned(heroesdata, *INCLUDES["heroesdata"]))}
    check((catalogs.stat().st_size, digest(catalogs.read_bytes())) == CATALOGS, "Other catalogs")
    with ZipFile(catalogs) as archive:
        order = load_order(set(archive.namelist()), lists)
        position = count(map(archive.read, order))
    known = observed(json.loads(situations.read_bytes()))
    tests = Counter()
    for name, number in known.items():
        result = place(name, position, known)
        tests["undecided" if result is None else "right" if result[0] == number else "wrong"] += 1
    check(tests["wrong"] == 0, "A known number is predicted wrongly")
    found = {}
    for name in wanted:
        check(name not in known, "The number is already known")
        result = place(name, position, known)
        found[name] = result and dict(number=result[0], before={result[1]: known[result[1]]}, after={result[2]: known[result[2]]})
    return dict(format="unit-numbers-v1", build=98858, catalogs_sha256=CATALOGS[1], files=len(order), types=len(position),
                known_numbers=len(known), held_out={k: tests[k] for k in ("right", "wrong", "undecided")}, derived=found)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("catalogs", "core", "heroesdata", "situations"):
        cli.add_argument(name, type=Path)
    cli.add_argument("wanted", nargs="+", help="unit types without a recorded number")
    print(json.dumps(measure(**vars(cli.parse_args())), indent=2, sort_keys=True))
