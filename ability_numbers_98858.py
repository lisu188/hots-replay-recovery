"""Work out which number client 98858 gives to an ability, and test the answer on recordings.

An order names its ability by number. The client hands these numbers out while it loads its catalogs: an ability gets the
next number when it is declared, or earlier, when a field that refers to abilities names it. The catalogs give the order
of the numbers, and recordings give the distance between the count and the real numbers.

The ability behind a recorded number must fit in four ways: the hero of the sender owns it, the target is of the right
kind, the flags say "held" if its button works that way, and if a talent unlocks it, every sender had chosen this talent.
Within a range of numbers, only one distance passes these tests for all recorded numbers.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from literal_inputs_98785 import check, digest, pinned
from unit_numbers_98858 import CATALOGS, INCLUDES, fields, included, load_order

USE = ("ability-use-98858.json", (186140, "a92966ceabb01204d1b16e90064c0f45e270be3af0f2c2c1db16f21a6771aa77"))
LAST = 707  # Abilities of heroes added later follow a different load order.
# Fields whose value is an ability. Other fields name abilities too, but only after one of these.
FIELDS = {
    "CAbilEffectInstant/ParentAbil@value", "CAbilEffectTarget/ParentAbil@value", "CActorRange@abil", "CActorRange/Abil@Link",
    "CActorUnit/AbilSoundArray@AbilCmd", "CBehaviorAbility/Buttons@AbilCmd", "CBehaviorBuff/Modification/AbilLinkDisableArray@value",
    "CBehaviorBuff/Modification/AbilLinkEnableArray@value", "CEffectIssueOrder/Abil@value", "CEffectModifyPlayer/Cost@Abil",
    "CEffectModifyUnit/Cost@Abil", "CHero/LevelScalingArray@Ability", "CTalent/Abil@value", "CUnit/AbilArray@Link",
    "CUnit/CardLayouts/LayoutButtons@AbilCmd", "CValidatorUnitOrder/AbilLink@value", "CValidatorUnitOrderQueue/AbilLink@value"}
REFERENCE = "CEffectModifyPlayer/EffectArray@Reference"  # "Abil,NAME,FIELD"
HERO_MODULES = "mods/heromods/"
INSTANT, TARGET = "CAbilEffectInstant", "CAbilEffectTarget"
QUEUED, SELF, HELD = 1 << 1, 1 << 18, 1 << 19  # flags: waits for other orders, aimed at oneself, lasts until its release
COPIES = "HeroAbathur"  # can turn into an ally and then uses that hero's abilities
OLD = "41810"

# Abilities of build 41810 that earlier stages left open: the old number, or the item that carried the ability, and the
# command. Then its current name and, if a talent unlocked it, the talent of build 41810.
OPEN = {
    "279/0": ("NovaTripleTap", "NovaHeroicAbilityTripleTap"),
    "378/0": ("NovaPinningShot", None),
    "285/0": ("NovaSnipeStorm", None),
    "244/0": ("NovaHoloDecoy", None),
    "492/0": ("AnubarakLocustSwarm", "AnubarakHeroicAbilityCarrionSwarm"),
    "411/0": ("FaerieDragonEmeraldWind", "FaerieDragonHeroicAbilityEmeraldWind"),
    "576/0": ("KaelthasPyroblast", "KaelthasHeroicAbilityPyroblast"),
    "577/0": ("KaelthasVerdantSpheres", None),
    "61/0": ("BarbarianWrathoftheBerserker", "BarbarianHeroicAbilityWrathoftheBerserker"),
    "245/0": ("TyrandeShadowstalk", "TyrandeHeroicAbilityShadowstalk"),
    "351/0": ("TyrandeLightofElune", None),
    "242/0": ("TyrandeSentinelShot", None),
    "555/0": ("GreymaneGoForTheThroat", "GreymaneHeroicAbilityGoForTheThroat"),
    "45/0": ("AbathurEvolveMonstrosity", "AbathurHeroicAbilityEvolveMonstrosity"),
    "44/0": ("AbathurEvolveMonstrosityActiveSymbiote", "AbathurHeroicAbilityEvolveMonstrosity"),
    "AbathurLocustSwarm/4": ("AbathurLocustSwarm", "AbathurCombatStyleLocustSwarm"),
    "AbathurLocustNestItem/4": ("AbathurLocustNest", "AbathurMasteryLocustMaster"),
    "SonyaTalentNervesOfSteel/3": ("BarbarianNervesOfSteel", "SonyaTalentNervesOfSteel"),
    "SonyaTalentIgnorePain/3": ("BarbarianIgnorePain", "SonyaTalentIgnorePain"),
    "KaelthasArcaneBarrierItem/3": ("KaelthasArcaneBarrier", "KaelthasManaAddict"),
    "TalentArcanePower/3": ("TalentArcanePower", "GenericArcanePower"),
    "TalentRewind/3": ("TalentRewind", "GenericTalentRewind"),
    "TalentBucketShrinkRay/4": ("TalentBucketShrinkRay", "GenericTalentShrinkRay")}


def current_flags(old):
    """Translate order flags of build 41810. The bits from 0x10000 on have moved down by one place."""
    check(not old & 0x8000, "Unknown flag")
    return old & 0x7FFF | old >> 16 << 15


def home(path):
    """Name the folder or module of one hero that a catalog file belongs to, or None for files that all heroes share."""
    for folder in ("/heroes/", "/heromods/"):
        if folder in path:
            return path.split(folder)[1].split("/")[0]


def mentions(entry):
    """Yield the abilities that a catalog entry names, in the order of the file."""
    for field, value in fields(entry, entry.tag):
        if field in FIELDS or entry.tag.startswith("CAbil") and field in (entry.tag + "@id", entry.tag + "@parent"):
            yield value.split(",")[0]
        elif field == REFERENCE and value.startswith("Abil,"):
            yield value.split(",")[1]


def count(files):
    """List all abilities in the order in which the catalogs first mention them."""
    return list(dict.fromkeys(name for _, root in files for entry in root for name in mentions(entry) if name))


class Catalogs:
    """Who owns an ability, how it is aimed, whether it is held and which talents unlock it. The last entry counts."""

    def __init__(self, files):
        self.entries, self.units, self.unlocks = defaultdict(list), defaultdict(set), {}
        offered, talents = set(), defaultdict(set)
        for path, root in files:
            for entry in root:
                name = entry.get("id")
                if entry.tag.startswith("CAbil"):
                    self.entries[name or entry.tag].append((home(path), entry))
                elif entry.tag == "CUnit" and name:
                    self.units[home(path)].add(name)
                elif entry.tag == "CHero":
                    offered.update(e.get("Talent") for e in entry.findall("TalentTreeArray"))
                elif entry.tag == "CTalent" and name and any(e.get("value") == "1" for e in entry.findall("Active")):
                    for e in entry.findall("Abil"):
                        talents[e.get("value")].add(name)
        self.unlocks = {ability: names & offered for ability, names in talents.items() if names & offered}

    def held(self, name):
        """Does the button keep the order active while its key is down? An entry inherits this from its parent or its class."""
        for _, entry in reversed(self.entries.get(name, [])):
            for flag in reversed(entry.findall("CmdButtonArray[@index='Execute']/Flags[@index='Continuous']")):
                return flag.get("value") == "1"
            if name != entry.tag:
                return self.held(entry.get("parent") or entry.tag)
        return False

    def fits(self, name, use):
        """Can the recorded uses of a number be uses of this ability?"""
        if name not in self.entries or name.startswith("CAbil"):
            return False
        where, entry = self.entries[name][-1]
        if where and not use["heroes"].keys() - {COPIES} <= self.units[where]:
            return False
        if name in self.unlocks and not self.unlocks[name] & set(use["talents"]):
            return False
        if entry.tag not in (INSTANT, TARGET):
            return True
        for form in use["forms"]:
            kind, flags = form.split("/")[0], int(form.split("/")[1], 16)
            if (kind == "None") != (entry.tag == INSTANT or bool(flags & SELF)):
                return False
            if not flags & QUEUED and bool(flags & HELD) != self.held(name):
                return False
        return True


def merge(uses):
    """Join the commands of each ability number. Items have no number."""
    found = {}
    for key, use in uses.items():
        number = key.split("/")[0]
        if number.isdecimal() and int(number) <= LAST:
            one = found.setdefault(int(number), dict(forms={}, heroes={}, talents=set(use["talents"])))
            one["forms"].update(use["forms"])
            one["heroes"].update(use["heroes"])
            one["talents"] &= set(use["talents"])
    return found


def ranges(names, uses, catalogs):
    """Split the recorded numbers into the fewest ranges with one distance between position and number."""
    found = []
    for number in sorted(uses):
        steps = {number - n for n, name in enumerate(names) if catalogs.fits(name, uses[number])}
        check(steps, "No ability fits a recorded number")
        if found and found[-1]["distances"] & steps:
            found[-1].update(last=number, distances=found[-1]["distances"] & steps)
        else:
            found.append(dict(first=number, last=number, distances=steps))
    for part in found:
        check(len(part["distances"]) == 1, "More than one distance is possible")
        part["distance"], = part.pop("distances")
        inside = [k for k in uses if part["first"] <= k <= part["last"]]
        others = [sum(0 <= k - step < len(names) and catalogs.fits(names[k - step], uses[k]) for k in inside)
                  for step in range(part["distance"] - 20, part["distance"] + 21) if step != part["distance"]]
        part.update(recorded_numbers=len(inside), best_of_40_other_distances=max(others),
                    unlocked_by_a_talent=sum(names[k - part["distance"]] in catalogs.unlocks for k in inside))
    return found


def place(name, names, parts, uses):
    """Return the number of an ability and the nearest recorded numbers around it."""
    number, = (n for part in parts for n in [names.index(name) + part["distance"]] if part["first"] <= n <= part["last"])
    part = next(part for part in parts if part["first"] <= number <= part["last"])
    around = [max((k for k in uses if k < number), default=None), min((k for k in uses if k > number), default=None)]
    return dict(number=number, recorded=number in uses,
                between={str(k): names[k - part["distance"]] for k in around if part["first"] <= (k or 0) <= part["last"]})


def elsewhere(names, uses, hero, catalogs):
    """Explain a hero's numbers in recordings of another build by one distance from the count in the current catalogs."""
    where, = (home for home, units in catalogs.units.items() if home and hero in units)
    def explained(step):
        named = {number: names[number - step] for number, use in uses.items()
                 if use["heroes"].keys() == {hero} and 0 <= number - step < len(names) and catalogs.fits(names[number - step], use)}
        return {number: name for number, name in named.items() if catalogs.entries[name][-1][0] == where}
    (best, most), (_, second) = Counter({step: len(explained(step)) for step in range(-60, 61)}).most_common(2)
    check(most > second, "Two distances explain the same number of abilities")
    found = explained(best)
    check(all(number in found for number, use in uses.items() if use["heroes"].keys() == {hero} and
              min(found) < number < max(found)), "A number between two others stays unexplained")
    return dict(distance=best, best_of_120_other_distances=second, numbers={name: number for number, name in found.items()})


def translate(names, parts, use, catalogs):
    """Find the current number of every open ability and test the pair in both builds."""
    now, found = merge(use["98858"]), {}
    for key, (name, talent) in OPEN.items():
        old = use[OLD][key]
        where = catalogs.entries[name][-1][0]
        check(talent is None or talent in old["talents"], "A player used an ability before choosing its talent")
        check(where is None or old["heroes"].keys() & catalogs.units[where], "Another hero used the ability")
        forms = ["%s/%#x" % (kind, current_flags(int(flags, 16))) for kind, flags in (form.split("/") for form in old["forms"])]
        check(catalogs.fits(name, dict(old, forms=forms, talents=catalogs.unlocks.get(name, ()))), "The old uses do not fit")
        found[key] = dict(place(name, names, parts, now), ability=name, forms=sorted(forms),
                          unlocked_by=sorted(catalogs.unlocks.get(name, ())))
    return found


def measure(catalogs, core, heroesdata, observations):
    lists = {"core": included(pinned(core, *INCLUDES["core"])), "heroesdata": included(pinned(heroesdata, *INCLUDES["heroesdata"]))}
    check((catalogs.stat().st_size, digest(catalogs.read_bytes())) == CATALOGS, "Other catalogs")
    raw = (observations/USE[0]).read_bytes().replace(b"\r\n", b"\n")
    check((len(raw), digest(raw)) == USE[1], "Different evidence")
    use = json.loads(raw)["abilities"]
    with ZipFile(catalogs) as archive:
        listed = set(archive.namelist())
        order = load_order(listed, lists) + sorted(n for n in listed if n.startswith(HERO_MODULES))
        files = [(path, ElementTree.fromstring(archive.read(path))) for path in order]
    names = count([(path, root) for path, root in files if not path.startswith(HERO_MODULES)])
    facts, now = Catalogs(files), merge(use["98858"])
    parts = ranges(names, now, facts)
    named = {number: names[number - part["distance"]] for part in parts for number in now if part["first"] <= number <= part["last"]}
    tested = [name for name in named.values() if name in facts.entries and facts.entries[name][-1][1].tag in (INSTANT, TARGET)]
    others = {}
    for build in ("98348", "97605", "66488"):
        uses = merge(use[build])
        heroes = Counter(hero for one in uses.values() for hero in one["heroes"] if len(one["heroes"]) == 1)
        others[build] = {hero: elsewhere(names, uses, hero, facts) for hero, n in sorted(heroes.items()) if n > 3}
    return dict(format="ability-numbers-v1", build=98858, catalogs_sha256=CATALOGS[1], use_sha256=USE[1][1], abilities_counted=len(names),
                recorded_numbers=len(now), ranges=parts, held_rule=dict(abilities=len(tested), held=sum(map(facts.held, tested))),
                other_builds=others, translations=translate(names, parts, use, facts))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("catalogs", "core", "heroesdata", "observations"):
        cli.add_argument(name, type=Path)
    print(json.dumps(measure(**vars(cli.parse_args())), indent=2, sort_keys=True))
