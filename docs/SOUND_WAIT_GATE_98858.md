# When an active sound can produce event 46

The [ordinary announcement](DRAGON_OPENING_ANNOUNCER.md) calls `SoundWait(lv_sound, 0.0, c_soundOffsetEnd)`. In the **98348** native reference, a report for this call can occur without waiting for any measured duration. This helps explain why subtracting an audio duration from the [first observed reports](SOUND_STARTUP_98858.md) cannot identify the creation time. The replay still needs the correct 32-bit class-15 object handle.

## Native path in 98348

All addresses and field offsets below are hexadecimal. The [verifier](../sound_wait_gate_98858.py) checks whole input sizes and SHA-256 values before inspecting addresses.

* The references at AF0B58 and AF0B6D register `c_soundOffsetStart` with 0 and `c_soundOffsetEnd` with 1. The helper AEEA40 forwards the value to the +28 writer in 200F380. VM ordinal 1250 enters 20D5480, resolves a class-15 object using the low 16 bits and accepts modes 0 and 1 on this path. Routine 989D00 converts the fixed-point offset to milliseconds as `((raw * 1000) & 0xffffffff) >> 12`. The wait descriptor uses kind 3 and the full supplied handle.
* AC64B0 stores the threshold in +CC and mode in +C8, clears the received-user mask at +D0 and calls 6899E0 immediately with all bits enabled if +C0 is nonzero. The playback path at AC6750 and periodic pass at AC6080 instead pass the complement of +D0. The periodic pass therefore does not filter directly on the recipient group at +A0.
* At 6899E0 the disabled mode (all ones), a nonzero result from 2694D0 or a missing local user bit prevents dispatch. The code queries a backing pointer at object +50, calls 13E2590 if present and requires zero at object +64. It then reads the pointer again. With no backing pointer it goes directly to the [event constructor](SOUND_OFFSET.md). Otherwise backing status +2A8 equal to 0 suppresses dispatch and status 3 goes directly to the constructor.
* In the remaining states let A and B be the DWORD results from 13E0BC0 and 13E09F0 respectively with the second argument zero. Mode 0 requires unsigned A at least the threshold. Mode 1 requires unsigned `(B-A) & 0xffffffff` at most the threshold. At zero offset the latter requires **exact equality**, so even A one unit above B fails. Without the nested +2B0 pointer both getters return zero. Otherwise A uses the backing value at +224 divided by the nested float +88 and scaled by 1000, and B reads nested +94. No duration conversion is needed in the absent backing or status-3 cases.
* The listener invokes AC61B0 to set a bit in +D0. It scans indices 0 through 15, using the entry flag at +0 bit 0, byte +1D equal to 1, and membership in the object's +A0 mask. A missing required acknowledgement retains the wait. Once that test passes, after the optional +C4-controlled call, it sets +C8 to all ones and clears +CC and +D0 together. The periodic test alone thus permits repeat eligibility before receipt. Other queueing and transport behavior may still affect the actual count.

## Limits and checks

The [receipt](../observations/sound-wait-gate-98858.json) maps 13 code sites directly to 98858 and independently through 98785 using the same unwind and gap comparisons as [command creation](COMMAND_CREATOR_98858.md). The constant name pair also survives in both later images. The instructions are verified only in 98348. The post-query states, the recipient and eligibility masks, event ordering, the original 41810 gate and the current registry at the time of the TEN announcement remain unresolved. No handle or synchronization value is inferred.

The offline model exercises five conversions, sixteen dispatch conditions and three receipt transitions. Reproduce with the pinned executable images and the verified 98348 static text.

```text
python sound_wait_gate_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT_JSON
```
