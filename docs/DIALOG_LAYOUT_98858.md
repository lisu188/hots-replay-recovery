# Death-timer portraits and party frames in build 98858

The 312 TEN mouse reports form 156 enter/exit pairs. Their historical purpose is consistent with the stacked death-timer portraits described by Blizzard in May 2014. That UI exposed a stack on mouseover. Blizzard introduced the persistent Party Frames panel on March 14, 2017, after build 41810. The new panel shows both teams’ portraits and respawn timers. The published Galaxy integer values for MouseEnter and MouseExit are 6 and 7. The 98858 NativeLib editor presets confirm the identifiers. The published numerical table comes from the StarCraft II Galaxy API. [Historical death timers](https://news.blizzard.com/en-us/article/14227686/heroes-technical-alpha-patch-notes-may-22-2014) · [Party Frames release notes](https://news.blizzard.com/en-us/article/20581822/heroes-of-the-storm-patch-notes-march-14-2017) · [Galaxy event types](https://mapster.talv.space/galaxy/reference/preset-control-event-type)

## What creates the current IDs

The 98858 Core GameUI instantiates the Party Frame overview. UILib’s party-frame initializer first hooks the panel, the game timer, the core health label and the XP hit-test button. Its next loop makes 14 hookups per team and 42 per hero across five heroes per team. The same parent and path for `HeroicTalentCooldownLabel` appear twice. With reuse of that path and successful first hookups for all other paths, the spacing is 41 between players and 219 between corresponding rows of opposite teams. The normal `PartyAlertButton` is the fifth hookup in a row. Its template accepts unit clicks, and Galaxy assigns the owner’s hero unit to the row for all players.

| First PartyFramePanel ID assumed | XP contribution button | Team 1 alert buttons | Team 2 alert buttons |
|---|---:|---|---|
| 553 | 556 | 575, 616, 657, 698, 739 | 794, 835, 876, 917, 958 |
| 563 | 566 | 585, 626, 667, 708, 749 | 804, 845, 886, 927, 968 |

The XP button independently has explicit enter/exit animations in the layout. The table gives conditional IDs. Establishing an adapted match’s starting ID requires its own allocation history. The Tab scoreboard hooks seven statistic labels per player. The targeting helper creates five shared target frames once and registers both mouse events for any player. Its target unit for a player can change with team, visibility, ability range and current health.

The 17 genuine 98858 recordings contain 66,474 type-6 and type-7 reports on the ten predicted row positions. Fourteen matches cover all ten positions and three cover nine. Each match also reports the separate XP button in its corresponding layout. Seven recordings fit the first row of the table and ten fit the second. All five stock Dragon Shire recordings fit the second row. The original TEN map uses a different dependency stack. [Physical control comparison](../observations/dialog-layout-anchors-98858.json)

## Restoring a historical panel

The Core descriptor index still includes `UI/Layout/UI/DeathTimer.StormLayout`. Its left and right team templates each expose ten hero frames. Each inherits a portrait image configured to receive mouse input. The templates contain slide-out and reverse-collapse animation pairs for layers 2 through 10. Standard UILib uses `DialogControlCreateInPanelFromTemplate` for named templates. These provide a statically identifiable way to request separate instances. The verified GameUI, TopBar and ConsolePanel layouts contain zero direct instances of the old templates, and none of the 215 inventoried Galaxy scripts refers to them by name.

The former timer initializer makes zero control hookups. Its enter and exit triggers initialize disabled and have no registered events or actions for expanding or collapsing the panel. Death registration, unregistration, timer-change handling and the per-player slide/collapse helpers have empty bodies. The old free-frame and group functions return zero. The surviving declarations refer to teams, frame availability, groups, remaining death time and time differences. They preserve no functioning rule for picking or recycling a slot.

A separate reconstruction would need the two panel instances under the correct parent, their creation order and IDs, death and respawn timer registration, assignment and reuse of team-local slots, the group/layer ordering and timing, player-local expand/collapse, and their synchronization effects. The exact build-41810 UILib has not been recovered here. The retained target template includes later assets such as Auriel’s resurrection progress bar. No original match input or sync word was emitted by this analysis.

The target header retains a team-local array of ten usable frame slots. Each frame carries the player, portrait, unit, unit name and death timer. Each group stores its frame list, frame count and a separate slide-out flag for each viewer. The normal and arena group time differences are 6.0 and 2.0, the near-respawn constant is 2.0, and the announcement transition-out duration is 0.625. These retained values do not supply a historical post-respawn hover duration. A complete 98858 MNDX filename inventory found the UILib Galaxy source and header, alongside HeroesData's library manifest. No HeroesData UILib editor-action source was identified within those named paths. Core's native editor presets are a separate resource.

On 2026-12-11, the public commit-history query for the default branch of HeroesOfTheStorm_Gamedata returned zero commits dated through March 13, 2017, the day before Party Frames launched. That source yielded no contemporaneous copy of the active historical timer handlers. [Public commit history through March 13](https://api.github.com/repos/jamiephan/HeroesOfTheStorm_Gamedata/commits?until=2017-03-13T23%3A59%3A59Z&per_page=1)

## Reproduce the static checks

Run `dialog_layout_98858.py GALAXY LAYOUTS TOPBAR DESCRIPTORS REPORT.json` with the extracted 98858 manifest directories. The offline CASC reader takes paths from `observations/dialog-layout-members-98858.json`, `observations/dialog-topbar-members-98858.json` and `observations/dialog-descriptor-members-98858.json`. GALAXY is the 215-member selection previously extracted for the hero spatial flags check. The verifier checks the current content root, member length, content MD5 and SHA-256, named and repeated control paths, layout inheritance, binds, trigger registrations, dormant functions and template discovery.

From the observations directory, pass `dialog-layout-98858.json`, `dialog-fields-98858.json`, `soundtrack-inputs-98858.json` and a fresh output filename to `dialog_layout_anchors_98858.py` to repeat the independent map and control comparison.
