# Eight Kael'thas Phoenix commands on build 98785

The detached stream adds eight event-27 point commands to the 21,052-row input projection, with zero overlapping source ordinals. The 192-byte stream has SHA-256 `e158d356c6d273d2bd47f3869c2ef2e4b16aad3588ab3b0777c7f5eb4add3f6a`. The 134-byte ordinal ledger has SHA-256 `fcd6737e172dc6375ddc0119a6a670efc003bcc58931f2391ff8b0658a39f549`. The independent verifier reproduced every byte and joined each original issue to a distinct Phoenix generation. [Producer evidence](../observations/phoenix-issues-98785.json) [Independent checks](../observations/phoenix-issues-independent-98785.json)

The 41810 catalog lists Phoenix as a targeted heroic with a seven-second attack duration. Build 98785 creates the Phoenix at the **caster's** position, launches it toward the target and gives it a seven-second timed life. Its separate retarget ability issues an order to an existing Phoenix. The current generator checks the initial creation path, the retarget path, the historical map dimensions and height grid, and the absence of direct map overrides of the examined catalog records.

| Witness | TEN 41810 | Tomb of the Spider Queen 98785 |
|---|---:|---:|
| Kael'thas received the named Phoenix heroic at loop | 6,529 | 6,727 |
| Point-issue link and flags | 573 / 2097408 | 388 / 1048832 |
| Tracked, owner-matched Phoenix lifetimes | 8 | 7 |
| Unique explicit issue at the terminal cell within eight loops before creation | 8 | 4 |

Every projected TEN issue comes from the awarded player. Each Phoenix was born in a different cell from its destination. On removal, its integer x/y position exactly equals the issue's fixed-point target rounded down to that cell. All eight births and deaths have the expected owner and generation. Seven births occurred three loops after the issue and one occurred seven loops later. One interval also contained an earlier point update. A ninth point issue at loop 19,517 has no matching Phoenix lifetime and stays outside the projection.

The same reference rule identified four unambiguous modern casts. For two additional birds more than one explicit request addressed the terminal cell. One of those intervals included a different ability link. The seventh bird ended one y cell away from its summon requests. Native target-issue frames and the tracker witnesses round-trip at their original offsets. The projected rows preserve user, loop, sequence and all three original point components. The numerical link and flags on the custom map are inferred from one genuine current match. Custom-map playback and cast outcomes remain unverified. [Physical reference replay](https://heroeslounge.gg/storage/app/uploads/public/6b0/8a4/11c/6b08a411cc6fe492708288.stormreplay)

## Greymane and Anub'arak

Both Greymane players in TEN kept the original hero unit type in the tracker. The same holds for all four players who chose Greymane in the fourteen native references. Historical no-target link 348 appears 58 times for Greymane and 109 times across Sonya, Tyrande, Kael'thas and Nova. It supplies no hero-specific evidence for a Worgen transformation. TEN recorded 60 Anub'arak Carrion Swarm bug births. Neither of the two modern Anub'arak players produced such a birth. These checks yield no additional transformation or swarm commands. [Fourteen-control inventory](../observations/phoenix-issues-independent-98785.json)

```text
python phoenix_issues_98785.py TEN KAEL_CONTROL HISTORICAL_CATALOG KAEL_XML CONCENTRATED_BLAST_MAP NEW_OUTPUT
python verify_phoenix_issues_98785.py TEN NEW_OUTPUT PARENT_21052 CONTROL_1 ... CONTROL_14
```
