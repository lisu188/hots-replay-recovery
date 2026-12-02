# Incendiary Elixir on the historical-layout 98785 map

Both Greymanes in TEN bought Incendiary Elixir at level seven. TEN player 6 chose index 9 at loop 4,275 and received the named award at 4,276. Player 3 chose index 9 at 4,561 and received it at 4,562. On native build 98785, a Greymane in the public control starting with SHA-256 `6d807d51` chose index 7 at 4,602 and received the same award at 4,603. Each of the six input and tracker frames reproduced the recorded bytes. The verification covered eight 98785 controls containing three Greymanes. [Purchase evidence](../observations/incendiary-purchases-98785.json)

The 41810 hero catalog specifies 200% bonus damage to the first enemy hit and an explosion on a miss. Direct and spread base damage are 59 and 177, both with 4% level scaling. Blizzard's April 19 redesign replaced the historical talent with a quest after TEN's April 12 match. [March 9 balance notes](https://news.blizzard.com/en-us/article/20058183/heroes-of-the-storm-balance-update-notes-march-9-2016) and [April 19 patch notes](https://news.blizzard.com/en-us/article/20099322/heroes-of-the-storm-patch-notes-april-19-2016)

The derived map attaches a conditional multiplier to the direct-hit damage effect. `GreymaneGilneanCocktailIncendiaryElixirHasTalent` is the stock caster-player ownership check. Greymane's Razor Swipe uses the same damage modifier and player-talent validator classes. Current Abathur locust damage also uses a caster-player talent multiplier alongside a separate target-type multiplier. The Cocktail search chooses one eligible enemy. Its primary damage route is shared by hero and ordinary enemy targets. The spread search separately excludes that first target and uses its own damage effect. Before the new talent, the unscaled direct declaration is 59. With the talent the nominal amount is 59 × 3 = 177 for either player's eligible primary target. The separate cone remains 177 before other modifiers.

The talent keeps its ID, purchase rank, tier 3 and column 2. The overlay clears its quest stack link and target count, removes the rank's token and removes the three stock purchase modifications. The quest increment defaults to zero chance. The ability keeps its eight-second base cooldown. The stock modifier definitions that would add spread damage or reduce the cooldown on quest completion become unreachable through this purchase.

Two builds produced identical 2,209,935-byte map files with SHA-256 `0c1f0de76f321c0b810531558c9b09bfe6d29f12b939e4e6bcb3254662f339ea`. The parent is `d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2`. Two content members changed, `EffectData.xml` and `TalentData.xml`. The other 71 matched exactly. Released Heroes.XmlData resolved the two physical maps over the stock Greymane catalog and verified the selector, caster validator, direct effect, spread, quest, cooldown and missile arrival declarations. [Map receipt](../observations/incendiary-map-98785.json) and [reader receipt](../observations/incendiary-reader-98785.json)

**The missed-projectile explosion remains open.** The current projectile arrival effect targets a point and ends the projectile. The hit-driven cone depends on a target unit, a marked search location, orientation and successive updates. The historical description establishes that an explosion occurred on a miss. Its endpoint effect, orientation, damage recipients and tick schedule are still unknown. The map retains current visuals and localized text, which can still describe the stock quest. Combat outcomes, effective damage rounding, team progression in TEN's target simulation and the sync checksums remain unverified. The two purchases also depend on restoration of both Greymanes' earlier level-four selections.

## Reproduce

Use the shared project helpers, the pinned archives and catalog XML, and the same StormLib as the parent map. The effects input is the build-98785 `mods/heroesdata.stormmod/base.stormdata/gamedata/effectdata.xml`.

```text
python build_incendiary_98785.py PARENT.s2ma HEROES-41810.json GENN-98785.xml EFFECTS-98785.xml NEW.s2ma --stormlib STORMLIB
python test_incendiary_98785.py -v
python verify_incendiary_purchases_98785.py TEN.StormReplay CONTROL1.StormReplay CONTROL2.StormReplay CONTROL3.StormReplay CONTROL4.StormReplay CONTROL5.StormReplay CONTROL6.StormReplay CONTROL7.StormReplay CONTROL8.StormReplay
pwsh -File read_incendiary_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -GreymaneCatalog GENN-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
