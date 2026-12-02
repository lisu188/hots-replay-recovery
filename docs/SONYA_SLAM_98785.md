# Four Sonya Seismic Slam orders

TEN records 182 unit-target commands with link 261 from Sonya. Four have target instances, positions, types and owners that the build-98785 historical-layout model can reproduce. Two target a level-two town hall and two target Anub'arak. The four ordinals are absent from the 21,295-event Ancient Spear parent.

The authentic 98785 Sonya recording also has 182 typed unit-target issues, all with link 261. No other player uses the link in either match or in the three additional 98785 controls. The 41810 hero card identifies W as Seismic Slam, describes damage to the targeted enemy and lists 25 Fury and a one-second cooldown. The native 98785 catalog gives the same cost and cooldown, range 2.25 and a primary damage effect at the target unit. The other targeted abilities on Sonya's native card, Ancient Spear and Leap, have point-based routes. The observed word changes from `0x200100` to `0x100100`, as independently predicted by the historical command flag width change. The target flags and timer stay at 111 and zero.

Both positive replays place a living Sonya in the issuer's selection. In the 98785 control, ten orders target level-two town halls. Another 48 target primary heroes. Seven original and four current orders target the exact generation that Sonya subsequently kills within 16 loops, without any intervening order, selection or target update from that issuer. These observations identify the order family. A recorded attempt can precede a kill or another attempt during cooldown.

The four additions retain the original loops, users, coordinates, target owners, command indices, data and sequences. Fixed targets match authored placements, lifetimes and terrain. Anub'arak's independently predicted life matches his tracker history, and a different user supplies his exact three coordinates at the same loop. Independent target updates establish both builds' type links. The candidate encodes the same target generation in the current tag layout. Successful casts, fury spent, damage amounts and matching simulation state remain unverified.

| First failed target check | Source issues |
|---|---:|
| Current owner or exact live target generation unavailable in the original history | 18 |
| No modeled target placement or primary hero lifetime | 101 |
| No second user's same-loop coordinates | 53 |
| Terrain elevation disagreement | 3 |
| Permanently invulnerable 98785 healing fountain | 3 |
| Admitted | 4 |

The original records three attacks with Slam against `TownMoonwellL2`. Build 98785 gives that specific unit the Invulnerable flag and the StructureInvulnerability and PermaInvulnerable behaviors. Slam excludes invulnerable targets. The pinned Blast map has no catalog override for these definitions. Those three old orders expose a targetability difference on the converted map.

Run `sonya_slam_98785.py --help` for the pinned physical inputs. Put the Ancient Spear producer and the recovery repository modules on the Python path. The detached output is 135 game bytes and a 69-byte source ordinal ledger. Run `verify_sonya_slam_98785.py SOURCE SPEAR_PARENT SLAM_OUTPUT` to reproduce the original frames, compare every field and both current encoders, and check parent non-overlap.
