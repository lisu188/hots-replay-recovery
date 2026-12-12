# Spike Burst on a Symbiote's final loop

TEN ordinal 6,148 occupies 13 bytes at offset 61,286 of the original game-event stream. User 8 issued Spike Burst with sequence 120 on loop 1,207. The tracker records the death of the selected Symbiote (index 96, generation 13) that same loop with no killer reported. The player still had the hero and that Symbiote selected when submitting the input. The next selection delta at loop 1,208 leaves only the hero.

The [ordinary ability analysis](ABATHUR_ORDERS_98858.md) identifies 95 historical attempts and 109 current attempts before Hivemind. The generator repeats that identification and checks all 109 current payload shapes. In the same Alterac Pass reference, ordinals 29,654 and 101,073 establish that the current client records untargeted Symbiote inputs on the selected generation's death loop with the same one-loop delay before removal. Both are Cancel Symbiote. They corroborate the timing and selection context only. No current Spike Burst on this exact boundary was observed.

The detached event translates link 171 to 201 and flags 1,048,832 to 524,544 and adds an absent vector. The audit checks all 96 attempted Spike Bursts against the original stream, combining the prior 95 in the 24,278-event parent with this single record. The original loop, sequence, player and empty target survive unchanged. The order of simulation processing relative to death, cast acceptance, effects, allocation, synchronization and playback remain unverified.

```text
python symbiote_boundary_98858.py TEN ALTERAC INPUTS24278 FRESH
python audit_symbiote_boundary_98858.py TEN INPUTS24278 FRESH
```

The Alterac Pass recording has SHA-256 `ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868`. The output wire has SHA-256 `863050981ababf416124f89e9097be2c77a64b0f48c4b3e1514d802649632b49`.
