# Spike Burst and Carapace during Symbiote attachment

The detached projection supplies **95 Spike Burst attempts** (source link 171, current link 201) and **71 Carapace-family attempts** (170 to 200). Every admitted command was issued while Abathur had explicitly selected the living Symbiote generation. Both families use source flags `0x100100` and current flags `0x2080100`. One further historical issue fell on the Symbiote’s death loop, 1,207, and was withheld. Sky Temple has a comparable boundary issue. [Physical observations and output digests](../observations/symbiote-instant-98785.json)

## What identifies the damaging ability

In TEN at loop 9,945 a fresh Symbiote was born. Its only issued command through 9,954 was link 171 at 9,954. Two different opposing minions, a Footman and a Ranged Minion, died that loop. Both physical death records identify that exact Symbiote slot and generation as killer. No Monstrosity was alive. Two earlier generations each killed an enemy on the loop of their only input, again link 171.

On the current Sky Temple recording, a Symbiote was born at 3,695. Its only command through 3,705 was link 201 at 3,705. Two enemy ranged minions died at that loop with that generation recorded as killer. Four more fresh Sky Temple generations give single-victim witnesses. In the separate Infernal Shrines recording the generation born at 7,220 killed a ranged minion at its link-201 issue at 7,230. The only other input to consider since birth repeats the preceding allied attachment issue, with the same unit tag, snapshot and flags. None of the three Abathurs bought Hivemind. Both current Abathurs chose Ultimate Evolution and had zero Monstrosities.

Historical Spike Burst names nearby-enemy damage. The installed effect searches around the host and leads to a spell-damage record. Carapace searches friendly units and applies a shield behavior that credits healing. Both current abilities have a six-second cooldown. The distinguishing evidence is the enemy's death and credited unit identity in conjunction with the new generation's command history. The tests reject a witness with a competing same-loop or prior unclassified issue.

## What identifies the remaining instant

The ordinary Symbiote card has three dedicated instant abilities. The damage witnesses distinguish Spike Burst. The separate Cancel Symbiote study identifies Cancel from repeated next-loop deaths of the selected hat, reproduced here for all three recordings’ admitted cancel issues. This leaves Carapace as the remaining dedicated instant. Both numeric families appear in both current recordings, and neither current link occurs in the 80,022 typed issues from twelve controls without Abathur, including 14,739 targetless issues. The Carapace label depends on the ordinary card and this one-to-one pairing. There is no per-issue shield-application measurement in these results. Detached files are available for each family as well as their combination. [Cancel witnesses](SYMBIOTE_RELEASE_98785.md) · [Controls without Abathur](../observations/symbiote-instant-negative-98785.json)

| Recording | Spike Burst attempts | Carapace-family attempts |
|---|---:|---:|
| TEN, 41810 | 95 | 71 |
| Sky Temple, 98785 | 82 | 83 |
| Infernal Shrines, 98785 | 105 | 122 |

Two writers reproduce all 2,415 combined bytes. A separate physical readback confirms all fields at the 166 original ordinals and checks that the two family files partition them. The combined SHA-256 is `bbfdfed280db54dff707168a4bb04c0785f224925f684f4730d95374c58c504e`. The converted input preserves issuer, time, sequence and absent target. Successful execution of each attempt and synchronization on the custom map remain open.

```text
python symbiote_instant_98785.py TEN HISTORICAL_CATALOG STOCK_ABATHUR_XML STOCK_GAMEDATAHELPERLIB BLAST_MAP NEW_DIRECTORY --controls SKY_TEMPLE INFERNAL_SHRINES
python verify_symbiote_instant_98785.py --readback TEN NEW_DIRECTORY
python verify_symbiote_instant_98785.py --manifest SYMBIOTE_STAB_NEGATIVE_JSON --negative TWELVE_CURRENT_NON_ABATHUR_REPLAY_PATHS
```
