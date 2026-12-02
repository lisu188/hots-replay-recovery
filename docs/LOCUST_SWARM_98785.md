# Anub'arak's Locust Swarm on the historical-layout 98785 map

TEN player 2 bought the level-ten heroic `AnubarakHeroicAbilityCarrionSwarm` at loop 7,052 using selector 12. The next-loop named award is recorded at tracker ordinal 2,359. The 41810 hero catalog names both the talent and ability **Locust Swarm**, with the same Locust Swarm icon basename used by the build-98785 button. The current first heroic choice, flat index 9, resolves `AnubarakLocustSwarm` to that button and ability, unlocks it with `Ultimate1Unlocked` and has a 100-second cooldown. The native Anub'arak in the local 98785 controls chose the adjacent Cocoon at index 10. The projected Swarm purchase is supported by the catalog identity; a native 98785 Swarm selection remains unobserved in these controls. [Purchase frames](../observations/locust-swarm-purchases-98785.json)

| Released reader field | Sonya parent | Swarm candidate |
|---|---:|---:|
| Damage to an impacted target | 68 | 66 |
| Healing returned to the caster for an impact | 24 | 18 |
| Energy per cast | 75 | 100 |
| Cooldown in seconds | 100 | 100 |
| Per-level coefficient for each damage and healing field | 0.04 | 0.04 |

The 41810 catalog specifies damage per second and healing per enemy damaged. The 98785 ability starts a persistent area search around its caster at one-second intervals. The search dispatches a missile for each eligible target. Its impact set checks that the target is alive, then addresses the heal to the caster and damage to the target. The patch changes only these two base effect quantities and the energy cost. Target filtering, mitigation, arrival time and final damage rounding still follow the target implementation. [Independent reader](../observations/locust-swarm-reader-98785.json)

Two builds produced identical 2,219,548-byte files, SHA-256 `023f1d4e5eb7c9809a374a50b12469aff006e968b6db660d51adad02b0b618fd`, from the Sonya parent `1bf4d31a2e5994817c87ef15411cf40415673fa2dc4d66424bdf91b84d8f6af1`. Only `AbilData.xml` and `EffectData.xml` changed. The other 71 content members are byte-identical. [Map build](../observations/locust-swarm-map-98785.json)

**Duration is still a known mismatch.** The 41810 description specifies eight seconds. Blizzard later documented a change from eight to six. Build 98785 has a six-second active behavior, an immediate search and six scheduled repeat searches with a one-second interval. The historical data available here do not specify the first/last tick boundary of the original cast. The map retains that current schedule. Actual TEN targets, healing, Hive Master and synchronization remain open. [Blizzard's July 11, 2017 change](https://news.blizzard.com/en-us/article/20888403/heroes-of-the-storm-patch-notes-july-11-2017)

## Reproduce

```text
python build_locust_swarm_98785.py SONYA.s2ma HEROES-41810.json ANUBARAK-98785.xml NEW.s2ma --stormlib STORMLIB
python test_locust_swarm_98785.py -v
python verify_swarm_source_98785.py TEN-41810.StormReplay ANUBARAK-CONTROL-98785.StormReplay
pwsh -File read_locust_swarm_98785.ps1 -ParentMap SONYA.s2ma -CandidateMap NEW.s2ma -AnubarakCatalog ANUBARAK-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
