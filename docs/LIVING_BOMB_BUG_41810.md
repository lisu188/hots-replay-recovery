# Endless Living Bombs in the original match

[Measurement](../observations/living-bomb-bug-41810.json)

Both Kael'thas players of TEN used a bug of build 41810. The trait Verdant Spheres makes the next Living Bomb free of mana and cooldown. In that build, a player who died while the trait was active kept the effect and could cast Living Bomb without limit ([report of 11 April 2016](https://www.tentonhammer.com/news/heroes-of-the-storm-kael-thas-disabled-in-hero-league)). Blizzard took the hero out of ranked games until a patch fixed the bug in the same month ([report of 13 April 2016](https://mein-mmo.de/en/hots-kaelthas-gebannt-balancing,74001/)).

The recordings show it. Ticks are sixteenths of a second, and ten seconds is the cooldown of Living Bomb:

| Recording | Trait orders | Trait first used at tick | Next death at tick | Living Bomb orders | Most units aimed at within ten seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| TEN, player 4 | 1 | 799 | 852 | 461 | 13 |
| TEN, player 7 | 1 | 846 | 865 | 436 | 8 |
| Another match on 41810 | 1 | 1,306 | 1,351 | 452 | 13 |
| Three matches on the next build, 42178 | 35, 45 and 61 | | | 39, 82 and 99 | 1, 2 and 3 |

These are all Kael'thas players in our 24 recordings of build 41810 and 6 of build 42178. In TEN, most units that they aimed at died within five seconds: 141 of 203 and 124 of 138.

## What this means for the conversion

* The single trait order of each player is what started the bug. It has to stay, and it confirms that the old number 577 is Verdant Spheres.
* TEN has 897 Living Bomb attempts. The [101,866-input projection in recorder form](TEN_BOMB_MAP_98858.md) contains 885 of them. The 12 outstanding orders refer to first-wave soldiers and cloaked decoys. A model with only the stock ten-second cooldown, starting ready and succeeding at the earliest opportunity, allows 103 starts. The actual damage, victims and times of death depend on the simulation.
* Stock costs cannot explain the historical pattern. The [separate TEN map variant](TEN_BOMB_MAP_98858.md) models the two cost fields conditionally.

## What the map would have to change

In the catalogs of build 98858 the trait sets the mana cost of Living Bomb to 0 for its player. A cast while the trait is active also sets the cooldown to 0. When the trait ends, `KaelthasVerdantSpheresDeactivateLivingBombModifyPlayer` sets both back to 50 mana and ten seconds. For players 4 and 7 both values would have to stay at 0 from their first death on, at ticks 852 and 865. Neither of them cast Living Bomb before that.

The map variant changes these two indexed values in the existing end effect. It remains unknown whether the client takes that path on both deaths and whether the historical behavior also affected Flamestrike or Gravity Lapse.

## Reproduction

```text
python living_bomb_bug_41810.py TEN CONTROLS PUBLIC
python -m unittest test_living_bomb_bug_41810
```

CONTROLS and PUBLIC are the same private recordings as for the [command history](COMMAND_DESCRIPTOR_HISTORY_98858.md).
