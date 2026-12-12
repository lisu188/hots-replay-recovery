# A common ordering constraint on gate-blocker reuse

The two opening blocker types share one change of direction across the entire stream of visible generation-two births. This held in 56 of 56 modern recordings and zero of four historical recordings. All 27 current recordings passed, including 433 uses beyond the first regular soldier wave. The earlier test considered the two types separately and stopped after that wave. [Per-recording results](../observations/blocker-reuse-turn-98858.json) · [Earlier wave measurements](WAVE_READY_98858.md)

Track each generation-one blocker from its initial birth to its removal at loop 610. Assign its slot the zero-based rank of the removal. Read all subsequent tracker births and initializations in physical order, keeping the first generation-two entry for each such slot. Look for a single point where the sequence can be split. Before the split, each type separately has strictly decreasing removal ranks. After the split, each has strictly increasing ranks. A pair straddling the split can go either way. One verifier computes bounds from consecutive pairs, and the other tries each split. The verifier checks the original bytes at every retained birth, initialization and removal. Later generations carry no evidence of when generation two first became available.

| Build | Matches | Common split | Generation-two uses | Outside the first soldier wave |
|---|---:|---:|---:|---:|
| 41810 | 4 | 0 | 184 | 17 |
| 98348 | 15 | 15 | 643 | 103 |
| 98785 | 14 | 14 | 581 | 132 |
| 98858 | 27 | 27 | 1,321 | 433 |

## Consequences for the original match

TEN has 48 visible generation-two occupants of blocker slots. They include the 42 regular soldiers, the Abathur locust at loop 698, three nests, a Symbiote and a beetle. Exactly 230 explicit input fields point to those 48 generations. These comprise 185 unit updates, 34 clicks, ten order targets and one selection. The first soldier accounts for ten updates.

Assume that the common split transfers to the historical-layout map with its custom removal order, that corresponding births retain their relative order, and that each recorded reference still targets the corresponding instance. Any subset that keeps its old slot and generation must itself satisfy the split rule, even if other births intervene. We maximize the retained count once with one unit of weight per identity and separately with one per explicit reference. Changes count reassignment of the underlying slot and generation, excluding the format's required tag repacking. The minima need not occur in the same assignment.

| Source set | Minimum identity changes | Minimum reference changes | Minimum identity changes with arbitrary order within a loop | Minimum reference changes with arbitrary order within a loop |
|---|---:|---:|---:|---:|
| 42 soldiers | 22 | 53 of 228 | 19 | 40 of 228 |
| All 48 occupants | 28 | 55 of 230 | 25 | 42 of 230 |

The first solver enumerates split loops and computes weighted monotone subsequences on either side. An independent solver reconstructs the removal ranks from the conditional 349-record prefix, walks both families with one direction state and enumerates possible within-loop orders by visited subsets. Both agree on all eight minima. [Independent audit](../observations/blocker-reuse-turn-audit-98858.json)

## Four conditional first-reuse cases

All 26 modern stock Dragon Shire recordings show the first visible generation-two blocker reuse at loop 613. In 19 the slot belonged to the last removal of its type and in seven to the penultimate removal. On 98858 the first soldier appears at 612 in all seven stock recordings, before that first reuse. The two additional Dragon recordings beginning with hashes `24227a65` and `e4ea3861` both yield (180,1) from a previous visible maximum of 179. Other 98858 maps give counterexamples to a universal last-two rule. Recordings `23094c5a` and `98186e9a` have two later removals of the same type, and `dab7290d` has three.

If the delayed soldier at 691 receives the first visible generation-two blocker reuse and the stock last-two pattern transfers, removal ranks 28, 29, 52 and 53 give (121,2), (122,2), (133,2) and (134,2). Each yields a distinct frame and a possible ordinary-pool history. The original (102,2) came from rank 9. The 79-loop delay, earlier hidden allocations, actual list mutations and map-specific order leave the first target tag unresolved. The four test cases contribute no complete tracker record to the delivered projection.

```text
python blocker_reuse_turn_98858.py PRIVATE_REPLAY_PATHS NEW_RECEIPT
python audit_blocker_reuse_turn_98858.py TEN_ORIGINAL TRACKER_THROUGH_690 NEW_RECEIPT NEW_AUDIT
```

The private paths file maps each of the 60 recording digests in the receipt to its local path. Both output paths must be fresh.
