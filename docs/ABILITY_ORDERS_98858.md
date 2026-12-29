# Orders with an ability that had no current number

[Ability use in 162 recordings](../observations/ability-use-98858.json) · [Ability numbers](../observations/ability-numbers-98858.json) · [Result](../observations/ability-orders-98858.json) · [Audit](../observations/audit-ability-orders-98858.json)

After the [unit orders](UNIT_ORDERS_98858.md), 236 orders of TEN were still open because nobody knew the current number of their ability, or because its flags had not been seen. All 236 are converted now. With their releases and separate targets this adds 334 recorded inputs. The projection places 101,866 of 104,257 inputs, and 2,133 stay open.

## How the client numbers abilities

An order names its ability by number, never by name. The client hands the numbers out while it loads its catalogs. An ability gets the next number when it is declared, or earlier, when a field that refers to abilities names it. Counting through the same 3,461 files as for the [unit types](UNIT_ORDERS_98858.md#type-numbers) gives 749 abilities in order. The recordings then give the distance between the count and the real numbers:

| Numbers | Distance | Recorded numbers that fit | With the best of 40 other distances |
| --- | ---: | ---: | ---: |
| 22 to 290 | 17 | 97 of 97 | 33 |
| 293 to 707 | 19 | 246 of 246 | 94 |

A number fits if the ability behind it could have been used the way recordings show it:

* The hero of the sender owns the ability.
* The target is of the right kind: a point or unit, or none.
* The flags say "held" exactly if the button of the ability works that way. This holds for all 335 abilities that the test covers, 119 of them held.
* If a talent unlocks the ability, every sender had chosen that talent before. This applies to 124 of the numbers.

The distance changes between 290 and 293, so two names are missing from the count there. No ability of TEN lies in between.

## The abilities

| In build 41810 | Orders | Ability | Number now | Recorded in |
| --- | ---: | --- | ---: | --- |
| 279 | 5 | `NovaTripleTap` | 522 | 98858 |
| 378 | 47 | `NovaPinningShot` | 182 | 98858 |
| 285 | 47 | `NovaSnipeStorm` | 523 | 98858 |
| 244 | 15 | `NovaHoloDecoy` | 521 | 98858 |
| 555 | 11 | `GreymaneGoForTheThroat` | 357 | 98858 |
| 576 | 11 | `KaelthasPyroblast` | 392 | 98858 |
| 577 | 2 | `KaelthasVerdantSpheres` | 393 | 98858 |
| 245 | 11 | `TyrandeShadowstalk` | 673 | 98858 |
| 351, on oneself | 7 | `TyrandeLightofElune` | 674 | 98858 |
| 242, on the minimap | 3 | `TyrandeSentinelShot` | 672 | 98858 |
| item `SonyaTalentNervesOfSteel` | 4 | `BarbarianNervesOfSteel` | 252 | 98858 |
| item `SonyaTalentIgnorePain` | 3 | `BarbarianIgnorePain` | 262 | 98858 |
| item `KaelthasArcaneBarrierItem` | 5 | `KaelthasArcaneBarrier` | 383 | 98858 |
| item `TalentRewind` | 3 | `TalentRewind` | 77 | 98858 |
| 61 | 12 | `BarbarianWrathoftheBerserker` | 257 | 98348, as 259 |
| item `AbathurLocustSwarm` | 10 | `AbathurLocustSwarm` | 197 | 98348, as 199 |
| item `AbathurLocustNestItem` | 4 | `AbathurLocustNest` | 206 | 98348, as 208 |
| 45 | 6 | `AbathurEvolveMonstrosity` | 196 | 97605, as 197 |
| 44 | 5 | `AbathurEvolveMonstrosityActiveSymbiote` | 195 | 97605, as 196 |
| 411 | 12 | `FaerieDragonEmeraldWind` | 273 | 66488, as 266 |
| 492 | 6 | `AnubarakLocustSwarm` | 214 | none |
| item `TalentArcanePower` | 4 | `TalentArcanePower` | 49 | none |
| item `TalentBucketShrinkRay` | 3 | `TalentBucketShrinkRay` | 106 | none |

The first 14 numbers, with 174 orders, occur in recordings of build 98858. The other nine, with 62 orders, are **derived** from the count. Older builds support six of them. In 98348 and 97605, all recorded abilities of Abathur, Sonya and Brightwing have numbers that are higher by 2 and by 1. In 66488, one distance per hero explains the numbers of Sonya and Brightwing. For the last three there is no recording. The recorded numbers around them fit the count, and 214 lies directly between two of them.

The old numbers were identified in the 24 recordings of build 41810:

* **By talent.** Every player who used 279, 555, 576, 245, 61, 45, 44, 411 or 492 had chosen the talent for this heroic ability. Of Abathur's two numbers, 45 is aimed at a unit and 44 has no target.
* **By effect.** 210 of 215 uses of 244 are followed by a Holo Decoy of the same player within 24 ticks.
* **By what is left.** Nova has two other basic abilities. 378 is aimed at units and 285 at points. 577 is the only ability of Kael'thas without a target, and each of the three players used it only once. This is [the start of a bug](LIVING_BOMB_BUG_41810.md) that shapes the whole match.
* **By item.** The recording contains the birth of the item unit, with its name.
* **Earlier.** 351 and 242 already had their numbers. Only these flags were open.

## Flags and items

The flag bits from `0x10000` on have moved down by one place. All 4,364 orders that earlier stages had translated follow this rule, apart from 196 uses of the mount and the Hearthstone, whose buttons are no longer held.

In build 41810 an active talent was an item, and its order named the item and one of its commands. In build 98858 the same talent is an ability of the hero. None of the 557,534 orders with an ability in 83 current recordings names an item, so the new orders do not either ([example](ARCANE_BARRIER_COMMAND_LINK.md)).

An order is accepted only if at least 3 current recordings contain its flags with the same kind of target.

## What was added

| Recorded inputs | Count |
| --- | ---: |
| Full orders | 180 |
| Repeated orders, with 50 separate targets | 106 |
| Releases | 48 |
| All | 334 |

## What stays open

| Commands and clicks | Count |
| --- | ---: |
| A soldier of the first wave, whose tag must change ([why](WAVE_READY_98858.md)) | 115 |
| A cloaked clone of Nova, whose type no longer exists | 16 |
| No number, or a stored target that is a unit | 2 |

With their releases and separate targets these are 440 inputs. The other 1,693 open inputs are not commands: sounds, dialogs, cutscenes and 29 talent choices.

## Checks

The audit does not call the converter. It finds each ability itself, by number or by the birth of the item, and checks that the item belongs to the sender. It uses a fixed flag table that must explain all earlier orders. For numbers that current recordings contain, those recordings must show the same kind of target and the same held flag. It then derives every new row and requires exactly the same result. A second codec reproduces all 86,478 frames. Two builds are identical. The audit refused 132 of 132 random corruptions, among them 12 exchanged pairs of ability numbers, and the tests caught 85 of 85 broken variants of the code.

The private archive has 13,367,537 bytes, SHA-256 `8550682ea0b84301edef3ff27a1ec3370067c4e5eb81f662cd713ba9281216e3`. The [recorder form](RECORDER_FORM_98858.md) is built from it.

## Limits

* Nine numbers are derived, and three of them have no direct sighting in any build.
* `TalentArcanePower` and `TalentBucketShrinkRay` still exist, but no current hero can choose their talents. The adapted map must offer them again, or these seven orders have no effect.
* None of the 308 target synchronization values is known, and nothing was played back.

## Reproduction

```text
python ability_use_98858.py TEN INDEX observations CONTROLS PUBLIC OTHERS
python ability_numbers_98858.py CATALOGS CORE HEROESDATA observations
python ability_orders_98858.py TEN PROJECTION INTERVALS observations PRIVATE_ZIP
python audit_ability_orders_98858.py TEN PROJECTION INTERVALS observations PRIVATE_ZIP
python -m unittest test_ability_orders_98858
```

OTHERS is a private list of 55 recordings of builds 98348, 97605, 66488 and 59799. The other inputs are the same as for the [unit orders](UNIT_ORDERS_98858.md#reproduction).
