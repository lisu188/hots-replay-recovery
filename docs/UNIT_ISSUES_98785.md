# TEN unit-target commands on build 98785

The ordered-roster projection adds **76** original unit-target commands at their original ordinals, loops and numeric sequences. The parent contains 20,636 game events. The resulting stream contains 20,712 of 104,257 source game events (19.87%). The continuous game prefix still ends at loop 65, and 0 of 308 target sync records have been reconstructed.

| Commands | Fixed map objects | Primary heroes | Total |
|---|---:|---:|---:|
| Implicit unit target | 58 | 10 | 68 |
| Abathur casts Symbiote | 5 | 3 | 8 |

The source contains 740 implicit and 874 explicit unit-target commands. The receipt partitions all 1,614. Frequent reasons for withholding a command include a target outside the predicted lives, a missing second observer of the hero's exact position, and an unidentified ability or effect. Each withheld command has one recorded reason, the first check it failed.

### Object identity and position

The projection uses the historical placement order or modeled primary-hero birth, slot and generation. It encodes the identified instance in the target tag layout. Each historical control/upkeep pair must match the reconstructed owner history. Fixed structures require a live placement, its authored XY and terrain Z, and a matching full source snapshot. The model excludes the death or type-change boundary. L2 and L3 cannon links can also appear on the dead tower type, so the identified tower must still have its original live type.

For moving heroes, a second user must independently report the same instance and the same three fixed-point coordinates at the same loop. Exact terrain interpolation must agree with the reported Z. The assumed matching position and lifetime on the converted simulation remain conditional. Objects, MapInfo, Regions, elevation, UnitData and the modeled startup routines were compared between the historical layout and the final ordered-roster package.

Nine physical 98785 replays supply current command encodings and type links. Type links come from target updates and matching implicit unit commands against identified live units. The receipt gives separate counts for unit updates, selections, exact stock Dragon Shire structure positions and the ninth control. For gate types observed in only one update recording, physical same-map commands establish their placement and exact XYZ. Source and current numerical links are established separately.

### Explicit ability

A matched Symbiote requires one command from Abathur in that loop and one Symbiote birth for that player on the next loop. The birth must identify the same control and upkeep player and match the target's floor XY cell. There are 54 such historical commands and 55 genuine current examples in one Abathur recording. All matched historical commands use ability 166 and flags `0x100`. The current examples use ability 199 and flags `0x2100100`. The 55 current examples include 19 primary-hero targets and one structure target. The remaining 35 hit other unit types. These are counts of matched successes.

The pinned current Abathur catalog links the targeted ability to its initial delay and target-unit persistent effect. The custom package preserves that route. Eight historical casts also satisfy the exact target tests, five against structures, one against Greymane and two against Kael'thas. The structure evidence establishes the target role across builds, with one observed current spell cast on a structure. Compatibility for each historical structure instance also depends on the independent placement and link checks.

### Reproduction

Run `unit_issues_98785.py --help` for the argument order. Supply the immutable original, historical layout, ordered-roster package, stock current Dragon Shire package, current map mechanics, historical respawn curve, current Abathur catalog, ordered-roster talent-input parent directory and pinned controls. Use the private parent whose game stream has SHA-256 `ce43e67536d87c50e6d57834ad414288cc8706b2acbb7d49970bdb766f34a678`. Run with a fresh output directory and redirect stdout to the receipt. Each addition records its source ordinal, exact original frame fingerprint and candidate event for deterministic merging.

Run `verify_unit_issues_98785.py SOURCE PARENT OUTPUT RECEIPT` for a separate, read-only check. It decodes the original, compares both target frame readers, re-encodes all added physical frames, recovers the complete parent byte for byte and checks every changed and preserved field. The sparse stream is 180,875 bytes, SHA-256 `33d1a3083cfb92db3458b8a3c8cbe4b6a57302c92e2d4d0986dc67064020cf33`. The private source-ordinal ledger is 340,508 bytes, SHA-256 `034f086a4351420b94783d2c95b55ea5235f8d455fd66b25a4945e608d158d52`. The private additions are 44,057 bytes, SHA-256 `8db6d0903cb4f757796a678aa97f8ad4ce1fc812c59028ddb425dfa368d0fdf7`.
