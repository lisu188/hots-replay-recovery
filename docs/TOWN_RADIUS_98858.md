# Player credit for TEN’s six destroyed town halls

The adapted Dragon Shire map explicitly initializes `libGame_gt_TownStructureDies`. Its build-98858 GameLib handler registers for unit deaths, identifies a town hall and derives the enemy faction from its owner. It then visits players 1 through 10 in ascending order. The player’s main hero or active vehicle must exist and be within **20.0** world units of the dying building, inclusive. The credit condition contains no separate test that the hero is alive, dealt damage or landed the final hit. The adapted script contains one call to the initializer and no override of the radius or the stat event.

| TEN loop | Original credited players | Eligible Dragon Knight pilot among them | Distance to nearest tracker position event, in loops |
|---:|---:|---|---:|
| 6,397 | 2 | — | 83 |
| 7,555 | 2 | — | 115 |
| 11,539 | 2 | Yes | 19 |
| 12,074 | 4 | Yes | 74 |
| 13,050 | 0 | — | 90 |
| 17,547 | 4 | Yes | 27 |

All 14 historical credits belong to the opposing faction and occur in ascending player order without duplication. Five halls have a human final hitter. At loop 13,050 the computer player landed the final hit and the credit list is empty. The two genuine 98858 controls supply 13 town deaths and 32 ordered enemy-faction credits, with the current `GameTime` and `UnitType` fields. The comparison checks the original lobby teams, physical town initialization, corresponding hall unit death and owner. Vehicle pilot status is derived from the tracked live Dragon Knight’s controller.

None of the six source loops has a tracker position event or a primary hero birth, death or revival on that loop. Two source command-target snapshots supply positions at a town death. The Anub’arak snapshot at loop 12,074 is 47.83 units away, consistent with his omission from the four credited enemies. The Kael’thas snapshot at 13,050 is 81.07 units away and belongs to the town’s own faction. These player-recorded targets cannot reconstruct all ten original engine positions. The three observed pilot credits also cannot distinguish which of the hero and vehicle positions satisfied the condition.

The measured 41810 events establish the original credit lists. The GameLib and HeroesLib header establish the current rule. Its exact build-41810 implementation and the target match’s per-player positions at these instants remain open. No target player list has been reconstructed independently from the 20-unit rule. [Physical audit](../observations/town-radius-98858.json)

Run `town_radius_98858.py GAME_LIB_98858 HEROES_LIB_HEADER_98858 ADAPTED_MAP ORIGINAL_TEN REPORT DRAGON_CONTROL CURSED_CONTROL` using the controls from the Anub’arak study. The verifier pins all inputs, decodes all three replays and writes only the source evidence rows and aggregate target-control counts.
