# Reuse of implicit commands in the 98348 producer

For two stable ordinary descriptors, the [single-pass analysis](IMPLICIT_COMMAND_PATH_98858.md) needs wrapper bit 2 set and bit 0 clear for an update followed by state two. **None of the direct writes modeled here can set bit 2 from an ordinary start.** This is a restriction on one producer path. The historical producer, other writers, reentrant callbacks and changing descriptor classes remain open.

[Offline verifier](../implicit_wrapper_lifecycle_98858.py) · [Receipt](../observations/implicit-wrapper-lifecycle-98858.json) · [Historical targets](ACTIVATION_COMPARISON_98858.md)

## Two different comparisons

All addresses and offsets below are hexadecimal. In the 98348 IDA disassembly, 6D4BCA through 6D4BDD require both a nonzero byte at input +D4 and target bits at +30 before 6D4C1C calls 6D5620. After the 6D57B0 guard, the input +50 handle resolved by A35360 must match the primary's +10 slot result. At 6D56A0 the RIP-relative DWORD at 2F36D2C is loaded and ANDed with FFFFFF17. Its **file** value E9 gives selector 1 if unchanged at runtime. The verifier checks the load displacement, operand, and file data. The later images also contain E9 at the corresponding location. Their surrounding data need not be identical.

* The comparison at 202B590 requires matching ability indices (FFFF for null), +08 command bytes and bits covered by 15C29FD. Those fixed bits include both 3 and 19 independently of the selector. With selector 1 it also compares byte +09 and field +44. The +48 sequence check requires selector bit 4. The target comparison requires selector bit 1. Both are off here. Descriptor installation uses the separate DB selector.
* If reuse succeeds, 6D56D8 calls 6D48B0. This can copy a new point or unit target **without needing equal targets or equal sequences at that comparison**. Other gates can still reject the incoming command. Reuse transfers flag bit 1 and vector bit 23. With a target it transfers bit 15, clears 600, and latches wrapper bit 3 on a point. The unit path leaves a previously latched bit 3 intact. No observed transfer changes primary bits 3 or 19.

## Direct writes to wrapper +28

6D3D82 initializes the byte to zero. 6D3DC4 installs on the primary. 6D1927 sets bit 4 on the accepted shape path, 6D407F clears bit 4, and 6D4123 sets bit 0 for cleanup. At 6D5736 and 6D573D, the return-2 reuse branch clears bit 1 and sets bit 4.

6D1D4E skips 6D5520 when bit 0 is set. Otherwise, after the guard this routine sets bit 1. For the ordinary implicit flags 80108 the predicate at 2031DD0 reduces to a nonzero primary +58. Bit 3 satisfies 202AF70 and rejects an inactive primary, then bit 19 accepts the active case. Failure clears primary activity and calls 6D4C60 on both objects. Both failure exits skip 6D55CA. On success 6D55CA through 6D55F3 can add bit 2 only if primary flags have **neither** bit 3 **nor** bit 19.

The verifier permits the direct writes in arbitrary order, including both predicate outcomes. Its 16 possible bytes overapproximate the described transitions. None has bit 2. Passing them to the ordinary model gives no event, 27, 104 or 105. Seeding bit 2 externally gives the paired events in the positive controls. No assumption is made that every state can occur during playback.

Only the 98348 instruction bytes were checked. The verifier pins all executable files and the static text before interpretation. Seven-entry unwind mappings directly and through 98785 agree across ten sites. Neither the mappings nor the 33-recording comparison prove that a historical paired start is equivalent to a full 98858 order. The conditional stream remains separate.

```text
python implicit_wrapper_lifecycle_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT_JSON
python -m unittest test_implicit_wrapper_lifecycle_98858
```
