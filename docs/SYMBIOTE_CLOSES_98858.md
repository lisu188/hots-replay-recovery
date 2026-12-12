# Manager events after Cancel Symbiote

In TEN, 41 of the 49 projected Cancel Symbiote issues have a state-zero manager event as the next command-family event from that player in a later loop. The other eight cases have either a selection before that manager or a simultaneous event. Each qualifying issue is unique for its user and key, has a selected living Symbiote, and precedes that generation's death without a reported killer by one loop. No intervening order, manager, target update, group change, reset, join or departure by that user is permitted. The predicted key comes from that user's reconstructed issue.

| Control | Observed closures | Key matched the qualifying Cancel |
|---|---:|---:|
| 98858 Alterac Pass | 45 | 45 |
| 98785 Infernal Shrines | 34 | 34 |
| 98785 Sky Temple | 57 | 57 |

The source contains 28 one-loop and 13 two-loop delays. All three modern recordings contain both delays. The identified selected lifetime and next-loop death are required even if a second Symbiote is present. The generalization to any attached instant fails. Among comparable closures after Spike Burst or Carapace, the current replay contains 25 different keys. The Sky Temple control contains 74. [Physical-frame comparisons](../observations/symbiote-closes-98858.json)

The 328-byte stream changes just the omitted sequence in 41 source events. The independent audit reconstructs state and key tuples from the paired ordinals and compares both output files. Replacing each key with another valid Cancel key changes the native bytes in all 41 trials. Command-object lifetime during the target simulation is unresolved. [Independent verification](../observations/symbiote-closes-audit-98858.json)

```text
python symbiote_closes_98858.py TEN_ORIGINAL ALTERAC_REFERENCE PARENT_23006 NEW_DIR SKY_TEMPLE_98785 INFERNAL_SHRINES_98785
python audit_symbiote_closes_98858.py TEN_ORIGINAL PARENT_23006 NEW_DIR NEW_AUDIT_JSON
```
