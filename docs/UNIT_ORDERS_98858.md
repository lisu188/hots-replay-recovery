# Orders that name a unit

[Units in 83 current recordings](../observations/target-situations-98858.json) · [Type numbers](../observations/unit-numbers-98858.json) · [Result](../observations/unit-orders-98858.json) · [Audit](../observations/audit-unit-orders-98858.json)

After the [stored targets](STORED_TARGETS_98858.md), most open commands of TEN had one thing in common: the unit they name. This stage adds 4,287 recorded inputs. The projection then places 101,532 of 104,257 inputs, and 2,467 stay open. The [next stage](ABILITY_ORDERS_98858.md) adds the orders whose ability had no number.

## Why these orders were open

Earlier stages accepted a unit only in the plain case: alive, visible, standing at the height of the ground, at one position per tick and with a known type number. That was too strict. All of the other cases occur regularly in genuine recordings of build 98858:

| What the order names | Records | In how many of 83 recordings |
| --- | ---: | ---: |
| An enemy that died at most 16 ticks ago | 4,352 orders, 66 later updates | 83 and 44 |
| An enemy out of sight, recorded without its tag | 2,165 orders, 226 later updates | 83 and 76 |
| An enemy with two positions in the same tick | 6,062 orders, 88 later updates | 83 and 48 |
| The same for allies, neutral units and clicks | see the measurement | |

The rule is simple: a unit of TEN is accepted if its situation occurs in at least 3 current recordings. A situation says whether the unit was seen, alive, just dead or dead, whose unit it was, and whether the same tick has a second position of it. No open unit of TEN needed a situation that current recordings lack.

The height condition is gone. In all 12 current recordings of Dragon Shire, some living heroes stand more than 1,024 units above or below the ground, 1,585 times in total.

A piloted Dragon Knight belongs to its pilot, but build 98858 also records the pilot's team. All 3,970 such targets in the current recordings show this, for either side of the lobby.

## Type numbers

A recorded unit carries the number of its type. The client hands these numbers out while it loads its catalogs. A type gets the next number when it is declared, or earlier, when a field that refers to units names it. Counting through the 3,461 catalog files in load order reproduces the order of the numbers.

A few constant steps between the count and the real numbers stay unexplained. A type therefore gets a number only if the nearest known types before and after it show the same step. To test this, each of the 150 known numbers was left out once: 135 came out right, 0 wrong, and 15 stayed undecided.

Four types of TEN occur in no current recording that we have. Their numbers are **derived, not observed**:

| Type | Number in 41810 | Number in 98858 | Known types around it |
| --- | ---: | ---: | --- |
| `TownCannonTowerL2Standalone` | 532 | 295 | 294 and 296 |
| `AbathurLocustBombardStrain` | 33 | 488 | 487 and 493 |
| `AbathurEvolvedMonstrosity` | 36 | 491 | 487 and 493 |
| `AbathurLocustNest` | 37 | 498 | 496 and 500 |

`NovaHoloCloneCloaked` is no longer declared, so it gets no number.

The names behind TEN's old numbers come from the recording: a unit's tag leads to its birth in the tracker. The resulting table agrees with every number that earlier stages had translated.

## Selections of two types

A selection lists its groups by falling priority, then by rising type number, and its units group by group. All 22 selections of several types follow this, 20 old and 2 current ones. Abathur's Monstrosity and Symbiote have the same priority, and their numbers stand in the other order now (36 and 302 became 491 and 438). The two groups change places, with their units and the position of the active group. This releases 12 selections and every order given while the Monstrosity was selected.

## What was added

| Recorded inputs | Count |
| --- | ---: |
| Repeated orders, with 810 separate targets | 1,622 |
| Later unit targets | 1,293 |
| Releases | 738 |
| Full orders | 297 |
| Later points | 238 |
| Clicks, selections and one ping | 99 |
| All | 4,287 |

## What stays open

| Reason | Commands and clicks |
| --- | ---: |
| The ability or its flags have no translation yet ([next stage](ABILITY_ORDERS_98858.md)) | 236 |
| A soldier of the first wave, whose tag must change ([why](WAVE_READY_98858.md)) | 115 |
| A cloaked clone of Nova, whose type no longer exists | 16 |
| No number, or a stored target that is a unit | 2 |

Heroes whose [revival time](INPUT_REVIVE_WINDOWS_98858.md) changed would also stay out, but no open input needed that rule.

## Checks

The audit does not call the converter. It walks through the records of every player, derives each row from the recording, the tracker, the revival times and the evidence, and requires exactly the same result. It replays all 158 selections of both streams and compares all 14,959 unit targets of the complete result, including those of earlier stages. A second codec reproduces all 86,194 frames. Two builds are identical. The audit refused 121 of 121 random corruptions, and the tests caught 79 of 79 broken variants of the code.

## Limits

* Tags are kept. This assumes that the new client creates the same units in the same order, which nobody has shown for the whole match.
* The four derived numbers were never seen on build 98858. Older builds support them, because all types near them had the same numbers there. Build 97605 records the Monstrosity as 491, and build 98348 records the other two types of Abathur as 488 and 498. For the tower, only the order of the three neighbours is known, from build 59799 ([measurement](../observations/ability-use-98858.json)).
* None of the 308 target synchronization values is known, and nothing was played back.

## Reproduction

```text
python target_situations_98858.py TEN INDEX observations CONTROLS PUBLIC DRAGON_SHIRE
python unit_numbers_98858.py CATALOGS CORE HEROESDATA observations/target-situations-98858.json TYPE...
python unit_orders_98858.py TEN PROJECTION INTERVALS observations PRIVATE_ZIP
python audit_unit_orders_98858.py TEN PROJECTION INTERVALS observations PRIVATE_ZIP
python -m unittest test_unit_orders_98858
```

INDEX comes from `reference_cohort_98858.py`. DRAGON_SHIRE is the map file of build 98858. CATALOGS is the private ZIP of the 5,518 catalog files of build 98858, CORE and HEROESDATA are the `gamedata.xml` lists of the two modules, and INTERVALS is the [revival evidence](INPUT_REVIVE_WINDOWS_98858.md).
