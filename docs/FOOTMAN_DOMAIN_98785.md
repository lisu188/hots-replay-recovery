# First footman at loop 691: constraints on the two unknown integers

The target first-footman tag remains unresolved. The existing conditional tracker still ends after 19,229 bytes, immediately before its slot. The next byte has a known low bit of zero because the protocol encodes a nonnegative slot as a signed variable-length integer. Its other bits vary across admissible ordinary slots. The mask files record known bits separately from the value bytes.

The 21,052-event game stream contains 1,794 nonzero unit references at or after loop 691: 1,701 clicks, 76 commands, 16 pings and one target update. All 65 distinct slots have generation one and already belong to an opening unit. When those projected references are correct and generations advance monotonically without reset, each of these 65 slots is excluded from a new footman allocation. In the older ordinary pool model with 1,023 usable indices, this leaves a **superset of 958**. None of the later projected fields assigns a post-opening generation to the first footman.

| Additional assumption on the inherited prefix | Slot domain | Wire consequences |
|---|---|---|
| All other 128 modeled opening occupants retain their slots at loop 691. Hidden allocations and multiple blocker reuses are possible. | 54 old blocker slots plus slots 182–1,022, up to 895 indices; minimum 88. | The slot is two bytes. Values `80 00` and masks `81 F0` identify their fixed bits. The next field marker is exactly `02 09` at zero-based offsets 19,231–19,232. The generation's sign bit is clear at 19,233. The 30-byte suffix follows the variable-length generation. |
| The 182 modeled generation-one births are the only allocations before the footman, and only the 54 blockers can retire. | 54 possible blocker slots at generation two, or fresh slot 182 at generation one. Each of the 55 alternatives is reproduced with the ordinary pool. | Every frame is 45 bytes. The two slot masks are `81 FC`, and the one-byte generation mask is `F9`. Exactly **350 of 360** bits are fixed. |

These conditional domains use the build-98348 ordinary pool semantics. At broader scope, hidden allocations can push the high-water mark beyond 182 or reuse one released blocker more than once. The helper constructs counterexamples to a universal generation-two inference and to a universal fresh-slot inference. Its broad mask deliberately allows any ordinary generation width. Native game-loop timing and retirement eligibility for TEN on 98785 remain unresolved.

### What the physical recordings establish

| Build and Dragon Shire recordings | Physical first allocation |
|---|---|
| Four 98785 recordings | All four first footmen appeared at loop 612 in the next clean visible slot: 184, 180, 181 and 180, all generation one. The next visible birth in each same slot had generation 3, 18, 2 and 4 respectively. Three of the four have intervening generations absent from the tracker. |
| Fifteen 98348 recordings | Twelve used the next clean visible slot. The remaining three used slot 180 at generation two. Two had no earlier visible birth in that slot, and one reused a Chromie time trap. |
| Four 41810 recordings | All four first footmen appeared at loop 691 and reused four different gate-blocker slots. Their tags were (98,2), (117,3), (141,2) and TEN's (102,2). |

The observed first, previous and subsequent same-slot birth/death frames were re-encoded at their original physical deltas. The four stock recordings describe a spawn 79 loops earlier than the converted historical schedule. A later observed generation can bound hidden operations in its own recording. The target TEN simulation has supplied no corresponding later same-slot generation.

### Reproduction

Run `footman_domain_98785.py --help` for the private inputs. Supply the immutable original, conditional partial tracker, 21,052-event game stream, Concentrated Blast map, original 29-replay path manifest, first-wave summary, and the two directories containing the four genuine current Dragon recordings. Specify a fresh output directory. In each output pair, a one bit in the mask marks a fixed bit and a zero bit leaves the corresponding value unspecified. All mask-file lengths and SHA-256 digests are in the receipt. Run `test_footman_domain_98785.py` for the mask and alternative-history regression tests.
