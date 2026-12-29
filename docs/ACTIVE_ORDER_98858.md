# Active-list order and first-wave reuse

A conditional move to the front of the active list explains the [previously observed change in direction](BLOCKER_REUSE_TURN_98858.md) under a specific timing assumption. The list model passes all 112 distinct modern recordings, including 83 on 98858. It rejects all four 41810 recordings. TEN still has no qualified first-soldier tag at loop 691. The [94,890-input projection](ENTITY_INPUTS_98858.md), the 349 tracker records through loop 690 and all 308 original synchronization records are unchanged.

[Static checks](../observations/active-order-native-98858.json) · [Per-recording tests](../observations/active-reuse-98858.json) · [Forward model](../active_order_98348.py) · [Two order solvers](../active_interleavings_98858.py)

## What the binary actually does

All addresses here are hexadecimal 98348 RVAs. IDA decoded selected ranges of the previously verified 98348 instruction capture into an empty database. The verifier requires whole-file byte lengths and SHA-256 for both PEs and the separate text capture. It checks 47 windows and 46 direct calls, reruns the [unit pool](UNIT_SLOT_POOL.md), retirement, group import and setup branch checks and verifies the native dispatch entries for the two seed setters.

* The removal traversal reads the head at 9997D2, saves next at 999840 and can retire a unit at 999976. Later in the same routine 99A1E7 calls 99A2D0. Calls at 986E97 and 20E1D5B also reach that routine. The ordering operation at the end of one tick cannot explain an earlier retirement in that same tick.
* At 99A36C the routine reads the active head at 2F3D470. Each iteration saves the next slot from unit+14h at 99A3E3. At 99A445 it selects gameplay stream 12 via B623C0, advances it via 1F1CF00 and tests the low bit. On a set bit 99A473 unlinks the current node through 997B80 and 99A490 prepends it through 990A40. Both calls pass the same manager and head, and the same count at manager+0Ch. The alternate tag changes at 997B88 and 990AB9 are skipped. The helpers maintain next/previous at +14h/+16h with FFFF as the terminator. The count first decreases then increases. No new generation is assigned by these operations.
* The state filters starting at 99A495 follow that decision. At 99A6DC the saved successor becomes current, with a back edge at 99A6FE. Assuming the other work leaves the links intact, a single pass places every selected node in reverse visitation order ahead of the skipped nodes in their original order. This remains true on any subset of the list.
* An ordinary retirement batch is reused in retirement order after the drain. The combined hypothesis requires per-type death order to match the pre-pass visit order, one effective pass before retirement, one ordered retirement batch and visible generation-two arrivals in allocation order. None of those conditions follows solely from the reported death loop. Additional passes, callbacks, hidden units, multiple drains, reordering within a tick and TEN's explicit map sorting can break the inference.

The selector uses one of two banks of 15 eight-byte states. Each isolated draw moves four table indices back by 1, 3, 6 and 7 words in cycles of length 47, 53, 59 and 61. The initial indices are the initialization word modulo those lengths. Rotations of 1, 2, 3 and 0 bits precede XOR and a 32-bit accumulator addition. The verifier compares that implementation against literal byte offsets and multiply-high arithmetic over 16,512 forward draws. It checks the integer reciprocal error bound throughout the unsigned domain. Six other immediate stream-12 calls were identified, including one through an interval helper. Counting just the active-list visits cannot establish the state at a removal.

The 248-byte data anchor at 2994C60 is unique and identical at 2997C60 in 98858. Canonical draws use only its first 244 bytes. For example, the older routine at 99A2D0 has a unique five-entry unwind neighborhood at 9997E0 in 98858. The current addresses in the receipt are layout candidates. The current instruction bytes and game state have no such confirmation.

## Reconstructing the constraints

The scanner rechecks each selected birth, loop-610 removal and later generation-two birth or initialization against its own tracker bytes. The 60 earlier matches overlap the 83 current matches in exactly 27 files. Each digest is used once.

For each possible split in the observed second occupants, reverse the prefix to recover the visit order of the selected nodes. Keep the suffix in order. A valid input must jointly respect these two chains and the two removal chains, including every unobserved blocker. One solver produces a topological ordering. A separate solver counts all valid interleavings by consuming the two removal queues. Their feasibility results agree at every split. A forward linked-list pass and an ordinary clean pool then reproduce the observed second generations with hidden flags all clear and again with hidden flags all set. These are witnesses of possibility. Counts are decimal strings for each split. The same order may admit different flag choices.

| Build | Matches | Fit | Visible reuses | Beyond first wave | Must move | Must skip | Ambiguous |
|---|---:|---:|---:|---:|---:|---:|---:|
| 41810 | 4 | 0 | 184 | 17 | — | — | — |
| 98348 | 15 | 15 | 643 | 103 | 387 | 231 | 25 |
| 98785 | 14 | 14 | 581 | 132 | 375 | 185 | 21 |
| 98858 | 83 | 83 | 4,035 | 1,343 | 2,708 | 1,194 | 133 |

The final three columns are conditional on this model and refer only to visible slots. A forced move means taking the branch even if the node was already at the head. All 23,053 retained tracker frames re-encoded. No modern recording admits the unchanged order. Each admits two or three splits, 291 feasible splits in total. The joint test removed no previously possible split on these recordings. The synthetic crossing case in the tests demonstrates why the two tests are distinct.

The older 41810 records cannot supply a valid modern visit sequence by the same reasoning. None of the 230 references to affected second occupants gains a new tag here. No synchronization check was weakened, and no client was run.

## Reproduction

Use a private JSON object from the union of the two digest lists to file paths. Use the existing byte-exact protocol environment. Output paths must be fresh.

```text
python verify_active_order_98858.py PE98348 TEXT98348 PE98858 FRESH_NATIVE_JSON
python active_reuse_98858.py INDEX_116 observations FRESH_REUSE_JSON --jobs 3
python -m unittest test_active_order_98858 test_unit_slot_pool
```

The tests cover all 511 flag sequences through eight visits and all 326 partial permutations of five slots against a brute-force oracle. No PE, copied table, disassembly, private path or replay is needed by these unit tests.
