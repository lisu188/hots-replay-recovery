# TEN map for Sonya and Anub'arak at 98858

The [builder](../build_ten_hero_map_98858.py) starts from the [two-caster cost variant](TEN_BOMB_MAP_98858.md). It retains that variant's assumptions, including the uncertain end effect on death. It creates a separate map for this particular 41810 match. It has no new catalog identifiers, script edits or sync values. This is a private map experiment. Its resource data still lacks the 32-bit mod word and its availability through the service is unknown.

[Effect comparison](../observations/ten-hero-effects-98858.json) · [Archive](../observations/ten-hero-map-98858.json) · [Independent readback](../observations/audit-ten-hero-map-98858.json) · [Resource fields](../observations/ten-hero-resources-98858.json)

## Choosing the cells

The [41810 data](https://github.com/nydus/heroesjson/blob/bd1723601cc1a7c05e9417bf76b7fe10297e7ba8/heroes.json), recorded awards and 98858 text identify eight selections. Four identifiers have changed. The [comparison](../ten_hero_effects_98858.py) checks their displayed names against the earlier names and verifies the relevant catalog fields. Two talents still have definitions in the later general bucket and are absent from their respective trees. Both fit in the original tier and column by replacing an unselected cell. Earlier purchases, all other talent positions and existing prerequisites must stay identical.

| Hero | Index | Tier, column | Displaced | Restored |
| --- | ---: | --- | --- | --- |
| Sonya | 9 | 3, 3 | Battle Rage | Follow Through |
| Anub'arak | 11 | 5, 1 | Urticating Spines | Burning Rage |

The [parent](../observations/ten-sphere-reader-98858.json) and [child](../observations/ten-hero-reader-98858.json) trees each contain 177 positions across eight heroes. The Python overlay and Heroes.XmlData agree on every position. The [separate reader](../read_ten_fields_98858.ps1) also resolves 15 entries from the candidate and the pinned retail hero and talent files. The [audit](../audit_ten_hero_map_98858.py) checks the merged fields, including both values when Heroes.XmlData also returns a shortcut. It rejects 22 single-field mutations. Independent MPQ inspection confirms that 68 of 73 content members are identical.

## Effect changes and limitations

- **Follow Through** uses the existing carrier and the six-second 40% basic-attack buff. The ordinary ability-finish trigger excludes Ancient Spear. Its separate terminal link has a reference but no definition in 5,518 XML files. Replace only the second element in the terminal set with the existing effect that requires the carrier on Source and grants the buff to Caster. Keep the movement bonus. [Blizzard's 2015 fix](https://news.blizzard.com/en-us/article/19960704/heroes-of-the-storm-patch-notes-november-17-2015) supports the spear interaction. That source and caster identity, exact application time and stacking still need simulation evidence.
- **Mystical Spear** modifies the base 13-second cooldown by minus four. Neutralize the current five-second refund on a miss. See the [later change to a miss refund](https://news.blizzard.com/en-gb/article/21749146/heroes-of-the-storm-patch-notes-may-9-2018). Spear retains its 173 damage and 40 Fury fields. The intended nine seconds assumes the usual talent application and no other modifiers.
- **Nerves of Steel** restores 30% of maximum life for five seconds. **Ignore Pain** records 75 armor for four seconds. The [modern armor system](https://news.blizzard.com/en-us/article/20459872/explaining-the-new-armor-system) makes this last value conditional. Interactions with other modifiers remain open. **Wrath** retains the 15-second base duration and 40% basic and ability damage bonus. Silence and polymorph handling and the effect of spending Fury are unverified.
- **Burning Rage** retains the general periodic search, 23 damage per second and 4% level coefficient. The earlier radius remains unknown.
- **Burrow Charge** retains 65 energy. Restore 107 damage and 16 seconds and remove the [later slow](https://news.blizzard.com/en-us/article/20581822/heroes-of-the-storm-patch-notes-march-14-2017) by setting its application chance to zero. Underking keeps its four existing range and presentation fields and adds a two-second cooldown reduction. The original damage modifier slot now requires Epicenter and contributes 85% instead of doubling damage on Underking. Restore the 1.85 impact radius multiplier and matching cursor scale increase, with zero chance for the modern per-hero refund. See the [May 2016 changes](https://news.blizzard.com/en-gb/article/20120032/heroes-of-the-storm-patch-notes-may-17-2016). Historical motion, collision, stun and damage order remain unverified.
- **Hive Master** retains the three-second interval and 4% scaling, with damage 153 and healing 37. Target selection and effective healing depend on runtime state.

No text, icons or AI choices are rewritten. The effects apply to holders of these talents wherever the map and its overrides actually load. Numerical fields do not establish an equivalent match.

## Reproduction

Use the pinned historical roster, XML ZIP, English game strings, GameDataHelperLib, the two-caster map and the same retail 98858 extraction used for the earlier reader. The catalog manifest retains its 98785 filename because the selected files match by length and digest. Keep all input and output binaries, raw merged XML and private metadata locally. Use fresh destinations and UTF-8 output. The same pinned StormLib and dependencies as in the two-caster build are required for writing.

```text
python ten_hero_effects_98858.py ROSTER XML_ZIP STRINGS HELPER > EFFECTS
python3 build_ten_hero_map_98858.py PARENT ROSTER XML_ZIP STRINGS HELPER EFFECTS NEW_MAP STORMLIB > REPORT
pwsh -File read_talent_paths_98785.ps1 -Map PARENT -MapReceipt PARENT_REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC > BEFORE
pwsh -File read_talent_paths_98785.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC > AFTER
pwsh -File read_ten_fields_98858.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC -Request observations/ten-hero-fields-98858.json > PRIVATE_FIELDS
python audit_ten_hero_map_98858.py PARENT NEW_MAP REPORT MANIFEST SELECTED BEFORE AFTER PRIVATE_FIELDS
python ten_bomb_resources_98858.py WELLS NEW_MAP WELLS_RESOURCES NEW_RESOURCES --hero-map
python -m unittest test_ten_hero_map_98858 test_ten_bomb_map_98858 test_ten_bomb_resources_98858 test_living_bomb_bug_41810
```

MEMBERS denotes the members.private folder within SELECTED. The resource tool starts with the well variant's five handles, replaces only the last handle and checks both writers over 35 probes. It emits details and the two fragments around the missing mod word. No probe value is installed.
