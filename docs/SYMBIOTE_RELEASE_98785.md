# Abathur's 49 Cancel Symbiote commands

The private build-98785 projection contains 49 original TEN command events and occupies 735 bytes, SHA-256 `2054b8072969a2e5634ffc80a3866e8c509abc8c63b85a4ab54c116b3abb4d36`. The 796-byte ledger preserves the original game-event ordinal, loop and event ID, SHA-256 `092ac958b1a6e89adbd21001e09610b1ec74ad7f3568ee69e51a770c08963b4a`. A separate verifier applied the recorded unit-state timeline to every source issue and reproduced the complete target bytes. [Producer evidence](../observations/symbiote-release-98785.json) [Independent check](../observations/symbiote-release-independent-98785.json)

| Replay | Link and flags | Commands with a live owned Symbiote ending one loop later | All owned Symbiote lifetimes |
|---|---|---:|---:|
| TEN, 41810 | 165 / 1048832 | 49 of 49 | 69 |
| Infernal Shrines, 98785 | 188 / 34078976 | 61 of 63 | 71 |
| Sky Temple, 98785 | 188 / 34078976 | 54 of 55 | 67 |

Each match uses the player's physical lobby and tracker setup plus the unit's full index and generation. At the issue loop exactly one `AbathurSymbiote` of that owner was alive. Its death frame followed at the next loop without a reported killer. Source and target witness frames reproduce at their recorded byte offsets. The projected issues retain the original caster, sequence, loop and absent target. The two target encoders and independent target field comparison agree on all 49 rows.

Of the 49 historical command loops, 48 contained no other explicit command or target update from that user. The remaining loop contained an earlier, separately recorded point command. All 115 contemporary direct witnesses had just the one command from that user. An unrelated instant link (201) coincided with one such termination in 82 uses on Sky Temple. Twenty TEN Symbiote lifetimes ended without a matching cancel. Other players also issued commands during 45 of TEN's 49 matched loops. The evidence supports translation of recorded input; death timing by itself cannot establish what caused a particular termination.

The historical hero catalog names `AbathurAssumingDirectControlCancel` as Cancel Symbiote on the Symbiote's R key. The 98785 controlled unit's command card executes that same instant ability. Its effect set searches for a host and removes the Symbiote host behavior. It also contains actions for other direct-control states. A separate finalization effect can remove the same behavior. The Concentrated Blast map's packaged game-data XML has no direct override of the examined records. The actual numerical ability assignment and outcome during custom-map playback remain unverified. [Catalog and current controls](../observations/symbiote-release-98785.json)

```text
python symbiote_release_98785.py TEN HISTORICAL_CATALOG ABATHUR_XML BLAST_MAP NEW_OUTPUT --replays INFERNAL_CONTROL SKY_CONTROL
python verify_symbiote_release_98785.py TEN NEW_OUTPUT
python -m unittest test_symbiote_release_98785
```
