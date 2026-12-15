# Can a repeated unit target reach dispatch?

Yes, conditionally, in the static 98348 replay receiver. Assignment and dispatch have separate gates. This rules out using target equality alone to justify discarding a repeated frame. See the [machine-readable checks](../observations/ordinary-target-delivery-98858.json) and [listener slots](REPLAY_COMMAND_MANAGER_98858.md).

## Assumptions

An existing replay command was found for this user and sequence. Its ordinary descriptor has flags 0x80108, a null ability and an assigned unit target. Both targets have mask 0x60 under 0x70 and equal valid tags. Calls return normally, lists terminate and no callback replaces the descriptor, active state or dispatch ID while the path is being analyzed. No selection, object existence, action success or simulation state is assumed for TEN.

## Receiver

All addresses here are 98348 RVAs. At BF5EAE, 20320C0 compares the target against command +18. Its call at 20320E8 to 63DC60 recognizes the [same valid tag](../unit_target_equality_98858.py). Equality returns false for changed at 203213F without writing the new XYZ. BF5EB3 tests incoming target +20 under 0x30. BF5EBE jumps to BF5EDE on this test before the check of AL. The virtual call at BF5EFD returns a byte used later as a guard.

For these flags, 202AF70 accepts the descriptor. In 2031C50 bit 18 is clear, the ability is null and bit 3 selects form 3. The stored target passes the mask at 2031D72. Active +58 and bit 19 satisfy the post-dispatch predicate 2031DD0 under the stability assumption.

| Command +58 | Command +68 | Lookup byte | Result |
| --- | --- | --- | --- |
| Zero | Any | Any | No dispatch, though selection processing can run |
| Nonzero | Zero | Any | BF5F28 calls BF5BD0, which reads selection and enters BF5A30 |
| Nonzero | Nonzero | 16 | BF5F36 skips dispatch |
| Nonzero | Nonzero | Other | BF61D1 calls BF5A30 after selection processing |

The +20 virtual slot BF64B0 returns a count capped at 32 in the relevant paths. Zero goes directly to BF61B2. Positive counts traverse the BF5FC1 loop. The out-of-line block at BF61F1 can call ADD740, clears the current slot at BF6206 and rejoins BF6154. Other paths can clear slots too. The latch at BF6192 counts down. After the loop the saved original count is restored, even if some slots are empty.

## First and subsequent dispatch

BF5A30 with +68 zero calls 97A720 and stores its result in +68. The descriptor copy at 97A7B9 calls 202AC50. A nonzero field +4C is retained. A zero field calls 97AAE0, which increments a dword at context +60, increments again on wrap to zero and writes the result. The return from 97A720 can still be zero. No equivalence to the replay sequence is established by this separate counter.

On a subsequent dispatch BF5B01 copies +68 to the temporary descriptor's +4C. Both paths use A92D20, which selects A931C0 by the 0x58 mask. The indirect calls are 97A7DF and BF5B1C. A931C0 tests the count at A93315 after preliminary work. Count zero bypasses its per-object loop. A positive count alone does not establish a call to A54910 or a successful action.

## Checks and boundaries

The static verifier pins all three images and the separate text, checks 21 IDA regions, 72 relative targets and 24 operations. The 17 site correspondences use unwind data directly and via 98785. The receiver slot maps to BF3E90 in 98858. Later instruction behavior and the 41810 listener remain unverified.

Four hypothetical states per observation exercise 128 original targets from the [unit close branch](UNIT_CLOSURES_98858.md). The probe applies source positions to each admitted order's projected target. 87 positions match the issuer and 41 differ. The resulting 512 cases illustrate conditional reachability. No actual callback count or control selection was recovered. Of the 128 observations, 11 already had projected frames and 117 remain unresolved. No key is inferred by this check and the [separate overlay](UNIT_OVERLAY_98858.md) remains conditional.

```text
python ordinary_target_delivery_98858.py PE98348 PE98785 PE98858 TEXT98348 TEN INPUTS26784 UNIT_ENDS
python -m unittest test_ordinary_target_delivery_98858 test_replay_command_manager_98858 test_legacy_unit_history_98858 test_order_exposure_98858 test_paired_unit_starts_98858
```
