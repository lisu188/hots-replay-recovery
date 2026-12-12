# TEN opening sound roles and unresolved report handles

The [24,278-input projection](CHECKPOINT_24278_98858.md) still stops at the first event 46 in its contiguous prefix. The new private archive adds two entries for sound evidence, leaving all 50 previous non-manifest members byte-identical. No additional event 46 is in the sparse game stream. Both private packing runs reproduce the same 53 members.

## What other reporters establish

The [comparison](../observations/opening-report-cycles-98858.json) checks 57 current and 14 earlier target recordings through loop 320. Each trial withholds a reporting participant. From the others it fits the order of ten player objects, allowing an optional shared object first and an optional omission of the reporter's own role. The first repeated word marks the boundary of the training participant's initial cycle. A fit must be unique and bijective and all trials in the match must agree. Two templates are tested on the withheld reporter. These tests select whether the reporter included their own object. They do not predict inclusion, timing, interleaving or the numerical handles of another match.

| Cohort | Games | Reporting participants | Exact physical frames across the first two cycles | Reporters including own sound |
| --- | ---: | ---: | ---: | ---: |
| 98858 | 57 | 569 | 11,370 | 25 |
| Dragon Shire subset | 9 | 90 | 1,808 | 4 |
| 98785 | 14 | 140 | 2,816 | 8 |

In the current cohort, 54 recordings have a shared object. All 539 reporting participants in these matches report it exactly twice through loop 320. Three Alterac Pass recordings have no shared object in this fitted opening. In 36 of the 569 current histories another event interrupts the two cycles even though all reports in those cycles share one loop. One recording has only nine reporters in this window. All slots are linked independently through the initial tracker setup. The prior [strict first-ten test](OPENING_SOUND_98858.md) fails when some participants also report their own role.

For Dragon Shire all 21 observed reporters with the default or Lady of Thorns pack omit their own role in both cycles. TEN's [target selection](SOUND_STARTUP_98858.md) contains ten default packs. The omission is a map-specific hypothesis. Across all current maps 10 of 173 default or Lady of Thorns cases include the own role. There is no global omission rule.

## Full source accounting

[The converter](../sound_bindings_98858.py) retains all 998 sound reports on their original ordinals. The [independent audit](../observations/audit-sound-bindings-98858.json) identifies the roles from the set of reporters missing each word, re-encodes all original sound frames, and rejects 13 modified ledgers. The private ledger has one compact JSON array per report in this order.

```text
[ordinal, loop, user, player, previous_global_loop, byte_offset, frame_bytes, source_word, source_role, candidate_source_ordinal]
```

Role zero denotes the shared object. Roles 1 through 10 denote the omitted player. A null role means there is no opening-object association. A null final field leaves the report outside the ordering candidate. Source words are historical handles only.

* The first 200 reports in the ten individual histories form two complete cycles per person. Within each set of ten consecutive same-player, same-loop reports the current candidate places the shared word first. For example, position 33 references the role of source ordinal 42, then 34 references 33. This reorders references only.
* A further 169 reports reuse an opening word. There are ten additional shared reports, 135 reports of another player and 24 reports of the reporter's own object. All are preserved. In TEN every reporter has three shared acknowledgements. Applying only the two-cycle permutation leaves an unresolved count difference.
* The remaining 629 reports have no opening role. The [binding receipt](../observations/sound-bindings-98858.json) records zero target handle values.

[Per-object traces](../observations/sound-role-effects-98858.json) preserve every ordered pair of tick and reporter across the 369 associated reports. The independent set-based model agrees with the [98348 listener writes](SOUND_WAIT_GATE_98858.md) over 1,024 possible participant subsets per role and 377,856 transitions. In 11,243 of 11,264 trials a later receipt can set received bits even after the mode has been disabled. A completed wait clears the mask. A later receipt can accumulate bits again on the same live object. This calculation assumes independent objects, no callbacks affecting other objects, no retirement and no rearming. It tests a conditional ordering only. Neither those lifetimes nor the 98858 instruction bodies have been established. Registry state and the actual timing of reports are still needed.

## Reproduction

Use the 76-path private manifest of the [command study](SINGLE_PREFIX_98858.md), its aggregate controls JSON, and the projected loadout choices. Add `--sound-bindings BINDINGS` to the previous packaging command. The packer rebuilds the ledger directly from the source and rejects any substitution for a completed input.

```text
python opening_report_cycles_98858.py ALL76 observations/single-prefix-controls-98858.json CYCLES
python sound_bindings_98858.py TEN CHOICES CYCLES BINDINGS
python audit_sound_bindings_98858.py TEN BINDINGS
python sound_role_effects_98858.py BINDINGS EFFECTS
python replay_accounting_98858.py TEN PRIVATE_ZIP
```
