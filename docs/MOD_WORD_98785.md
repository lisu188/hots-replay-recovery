# The recorded mod checksum on build 98785

Four stock Dragon Shire recordings share the same six full EU handles, map checksum `0x34d3c979` and mod checksum `0x83799cee`. They have four distinct lobby seeds and four different hero rosters. The Blast map has five handles, directly depends on HeroesData and declares map checksum `0x2d44411f`. All 14 current recordings include at least one additional module before the map. The target mod word for Blast remains open. [Control measurements](../observations/mod-word-98785.json)

The verifier checks the full build tuple and content root, compares the handles in initData, details and the battlelobby prefix in their recorded order, and reproduces the setup bytes with both serializers. It looks up each of six further recordings in a table built from the original eight, keyed by build, root, ordered full handles and map checksum. Four had a previously seen resource stack, and all four predictions matched. The remaining two introduced new stacks.

| Stock map | Current recordings | Recorded mod checksum |
|---|---:|---|
| Battlefield of Eternity | 1 | `0x4a1624b9` |
| Dragon Shire | 4 | `0x83799cee` |
| Garden of Terror | 4 | `0xe22fa1ff` |
| Infernal Shrines | 2 | `0xcae350ce` |
| Sky Temple | 1 | `0xc51708d6` |
| Tomb of the Spider Queen | 1 | `0x299d6e63` |
| Volskaya Foundry | 1 | `0x8405e5b0` |

## What distinguishes an older Dragon Shire recording

A genuine EU Dragon Shire recording from build 98285 has exactly the same six 40-byte handles in the same order and the same map checksum as the four build-98785 controls. Its recorded mod word is `0x87acfb98`. This directly excludes a build-independent calculation that takes only those handles and map checksum as inputs.

Six maps in the build-98348 US cohort have the same ordered resource content digests and map checksums as their build-98785 EU counterparts. For these six maps, the six old-to-new XOR differences in the mod word are all different. A single XOR correction fitted to any one map predicts zero of the other five. Under the build-98348 checksum of a fixed-length word array, identical bitwise changes to that array would give identical output XORs. The region tags differ in these six comparisons. The full-handle EU comparison above holds the region fixed.

## Checking for a stored pregame history entry

The recovered build-98348 routine hashes an entry selected during pregame setup. A type-815 entry with 72 words contributes the count byte `48` hex, 288 bytes of big-endian words, and four trailing zero bytes for the CRC calculation. The checker inspected all 12 listed payloads in each current replay. Across 42,924,538 bytes it found 74,783 byte-aligned count-and-words candidates. Zero reproduced their recording’s mod word. A synthetic positive control reproduced the native-derived algorithm. All 14 `replay.sync.history` members were present and empty. The raw four-byte big-endian mod word occurs in initData in every recording and in zero of the other members. This test covers a contiguous, byte-aligned 72-word representation. Other lengths, encodings and in-memory records are outside its scope. [Prior native history evidence](SYNC_HISTORY_CADENCE.md)

The outstanding inputs are the selected pregame record for this build and custom dependency stack, or an independently validated producer of its counted words. The four stock Dragon recordings provide a control for such a producer.

```text
python mod_word_98785.py MANIFEST_24_98348 FIRST_SYNC_GAME_JSON GENUINE_98285_EU_DRAGON BLAST_MAP PROJECTED_BLAST_DETAILS 14_CURRENT_REPLAY_PATHS
```
