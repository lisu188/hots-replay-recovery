# Live Galaxy objects before TEN's first sound

The ordinary initialization path of the candidate map stores **1,818 distinct, simultaneously live objects** in script globals before the first sound. This gives a numerical constraint on the as-yet unobserved TEN handle. On the recovered ordinary allocator, a first sound with generation one and a slot from **2 through 1,819** requires a full generation wrap. With fresh initialization, no restore and no wrap, the lowest virgin slot compatible with this bound is **1,820**. Earlier release of any of the 1,818 objects cannot undo a slot's first issuance.

| Class held by a global | Distinct cells at the end of variable initialization |
|---|---:|
| Player group, class 11 | 358 |
| Unit group, class 22 | 747 |
| Timer, class 19 | 713 |
| **Total for ordinary successful constructors** | **1,818** |
| Additional soundlinks, class 16, if their named descriptor resolves | 288 |

The 98858 Galaxy documentation explicitly includes all four types in the group that the language retains while a script reference exists. Each constructor above allocates a separate slot in the pinned 98348 native implementation. The 98858 scripts, declarations and catalog are verified directly. Inferring the 98858 native slot transitions from 98348 remains an assumption. [Prior native and current script bindings](SOUND_STARTUP_98858.md)

## What stays live

The checker follows the candidate's actual include graph and startup order. The built-in library initializes 87 of the unconditional cells. Its four intervening trigger registrations do not touch these globals. HeroesLib then invokes the other variable initializers. For each selected assignment, the checker resolves its declared type, rank, constant dimensions, nested loop indices and member type. It rejects duplicate destinations, overlapping ancestor writes and unanalyzed branches. The 22 included files and the map are pinned. The receipt contains independent digests of the sorted destination names and the statements in expanded execution order.

The death-stinger queue adds a separate conditional bound. It has 16 player indices, three queue indices and six positions, giving 288 distinct `EditorDefaultSound` soundlink cells. The catalog contains the entry, whose XML row declares no audio asset. A successful native resolver in each call raises the simultaneous count to 2,106. The 1,818 bound requires only the group and timer constructors.

Sixteen later assignments replace the global empty player groups with singleton groups in the same cells. Adding both sets to the live count would overcount those destinations. To measure persistence through sound creation, a second pass starts with 61 direct timer-global families. It accepts a scalar or indexed cell only when every later textual use across the include graph and map is a direct argument to an allowed timer operation. Unexpected uses, whole-array references, writes and indirect calls disqualify the family. Across the retained families this proves **109 distinct timers** remain referenced during ordinary play. A successful nested first play adds a live class-16 soundlink and a separate class-15 sound, giving a conservative simultaneous lower bound of **111 at the moment of first sound creation**.

## Effect on the loop-68 word

The allocator starts with slot 2 and prefers its free list to issuing a virgin slot. The 1,818 live cells therefore imply that slots 2 through 1,819 have all been issued by the measured initialization point. Under ordinary reuse, a subsequent generation-one word in this interval requires at least 65,537 allocations of that particular slot, plus at least one of each of the other 1,817 slots. That is at least **67,354 total successful allocations** through the sound. An explicit restore uses different rules.

The verifier then replays all 2,106 selected named assignments in source loop order, including their 16 later replacements, using class identities recovered from the original PE. Two permitted synthetic prehistories yield sound words `0x00020002` and `0xfffdfffd`, with no generation wrap. The high-slot example deliberately requires an unobserved large earlier registry occupancy and many reuses. The 32 bits of these two words differ in every position. The measured assignments and lifetime constraints alone therefore specify no individual wire bit. Neither example is an observed TEN trajectory. No loop-68 frame was emitted.

Run the checker with the recovery repository and the previous sound-startup checker on the Python path. Supply the authenticated Galaxy extraction's `members.private` root and the same scoped catalog index, original PE, static reference and wells map used by that earlier check. [Verifier](../sound_live_globals_98858.py) [Measurements](../observations/sound-live-globals-98858.json)

```text
python sound_live_globals_98858.py PE_98348 VERIFIED_TEXT_98348 EXTRACTED_GALAXY_ROOT CURRENT_CATALOG_TSV WELLS_MAP CURRENT_GAME_XML_ZIP
```
