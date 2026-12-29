# TEN's Abathur selection returns on 98858

The [earlier 93,393-input projection](ROLE_INPUTS_98858.md) stopped extending Abathur's selection after the first mixed Monstrosity and Symbiote addition. Five such episodes occur. Each starts with only Abathur selected and ends with a mask that returns to the same primary, on the same bank, at subgroup zero. There is no intervening manager reset, hotkey, leave or join for this user. The complete comparison includes all 141 selections by the user.

The converter replays the ascending stored tag list twice. The source walk includes the mixed cases. The projection omits their twelve deltas. At each return the translated source list and retained projected list both equal the one original Abathur tag, widened from 18 to 22 generation bits. They also agree at each of the 64 plain additions and 64 plain removals. Each pure pair has a separate tracker lifetime, an owner, a birth one or two ticks before its selection and a death one or two ticks before its removal.

| Source selection ordinals, inclusive | Deltas withheld |
| --- | ---: |
| 41394–41478 | 3 |
| 50550–53890 | 2 |
| 72290–73139 | 2 |
| 84187–84578 | 3 |
| 94864–96329 | 2 |

No input inside any of these intervals is **newly** mapped. Older physical rows there remain in the parent and carry the same limitations. A return proves only agreement of the indexed selection list under the historical tag model. No Monstrosity link, allocation, target simulation state or success of the intervening actions is inferred.

## What changes

* 34 more two-delta Symbiote pairs. The pre-Hivemind control contains 75 closed pairs. The removal at 66361 indexes the stored tag for slot 183, generation 109, after slot reuse. The current reference independently covers removal at index one with delay two and reuse with delay two at index zero. Their combination here is conditional. The saved tag array determines the index. The replacement unit does not take part.
* 288 repeated issues with an explicit target directly before the issue. The records share user, loop and sequence. Current full-order forms and a prior order by this user determine command fields. These include 209 ordinary held orders, 41 Toxic Nests, 37 Stabs and one more attachment attempt. The held orders have 229 point updates and 209 releases. All 438 carry their own issuing sequence.
* Four original full attachment orders at 8912, 40457, 77522 and 78043. Each target has a living allied identity at issue time, stays on the terrain surface with the historical [per-corner lower bound](TERRAIN_FLOOR_98858.md), and has an observed offset from the Symbiote birth one tick later. The target at 77536 and its issue at 77537 preserve the new recorded point on the same Tyrande. The second attempt receives no second birth.
* 49 targetless issues and one unresolved unit operand with its issue are reclassified after their actor is identified. These 51 source records still have no destination.

The Stab issued at 81395 is on the Symbiote's death tick 14835. In the 98858 Alterac control, the active Symbiote is selected at 32144 and dies at loop 3550. The order at 32482 on that loop is a full link-202 point order, verified by two physical encoders. Removal follows at 32503. This justifies retaining the recorded attempt. Damage and other simulation effects remain unverified.

## Scope of the archive

The [projection](../observations/symbiote-bank-98858.json) maps **94,479 of 104,257** original inputs into 80,034 physical frames. This is 90.62% by input, or 88.72% excluding cameras. The result contains 18,583 of 20,993 command issues. A total of 9,520 source records remain unresolved, plus 258 releases without a target command object. The first gap is still source ordinal 33, loop 68, event 46. Source rollback, all 308 historical synchronization values and all earlier private evidence remain nested. Zero target synchronization values have been established. Target tag allocation and native playback are unverified.

Two independent builds produced exactly 7,989,018 bytes with SHA-256 `d53e1d033821cd507ecc581c6fbe310f880e32098709269c0129cf54495f6209`. The [inverse audit](../observations/audit-symbiote-bank-98858.json) independently walks the masks and reconstructs the new order fields. It compares all decoded frames with an independent codec. Removing 798 inserted frames and restoring loop deltas reproduces all 79,236 earlier frames and their 1,141,985 bytes exactly. The audit rejects 13 deliberately changed fields. The ZIP includes the complete mapping, the positions of all retained frames, each changed fate, all pairing assignments and a command ledger. The original and reference recordings stay private.

## Reproduce

Use the original 41810 TEN file, the previous 93,393-input ZIP, the adapted attackable-wells map, and the 1,319,576-byte 98858 control identified by SHA-256 `ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868`. Use the protocol sources and Python dependencies of the previous checkpoint and a fresh destination.

```text
python symbiote_bank_98858.py TEN PREVIOUS WELLS CONTROL observations PRIVATE_ZIP
python audit_symbiote_bank_98858.py TEN PREVIOUS WELLS CONTROL observations PRIVATE_ZIP
python -m unittest test_symbiote_bank_98858 test_role_inputs_98858 test_fire_records_98858 test_offline_checkpoint_98858
```
