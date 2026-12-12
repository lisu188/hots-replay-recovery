# Isolated orders and corrected state-zero closes in 98858

The 23,790-input checkpoint is historical. Six additional physical recordings from Heroes Lounge series [27874](https://heroeslounge.gg/match/view/27874), [27848](https://heroeslounge.gg/match/view/27848) and [27858](https://heroeslounge.gg/match/view/27858) contradict a previous rule. In the 3685bce1 recording at ordinal 64,015, loop 7,768, both variants of `issuing_pair_single_close` for 0x80108 predict key 1654. The encoded key is 1653. This is one wrong event counted under two labels. The ten prior additional recordings had no such conflict. See the [earlier](../observations/fresh-manager-check-98858.json) and [new](../observations/six-manager-check-98858.json) measurements. They exercise 185 of the 226 existing closes in TEN. The other 41 involve Symbiote and receive no new support here.

## Replacement and additions

Discard the entire old 88-event branch. Require a unique per-user issue key on an implicit point order with the old 0x100108 or current 0x80108 flags. In the command history, require at least two loops of separation on either side of the run. Only point updates may occur before the first close, which must be in state zero. TEN must have no stored update or close key. The issue must already be represented in the protected 23,790-input parent.

* Point updates require strictly increasing update ticks or an immediately preceding order with the preceding key.
* A close following updates requires all those updates to be independently represented with the same key in the parent. The next order must carry the following key, or the first update must occur at issuance with both outside gaps at least three loops.
* A close without points needs the following order and consecutive key. Three loops of separation alone failed at ordinal 58,110 of a new control, predicting 528 for 526. Reject that alternative.

[Masked measurements](../observations/isolated-order-controls-98858.json) cover 45 other 98858 recordings, 14 of 98785 and four of 41810. The five retained predicates have no observed contradiction. The groups include development cases. The new six helped exclude two unsafe rules and cannot count as untouched validation. Old-format cases test absence of reference keys, not their current values. Counts for overlapping predicates must not be summed.

[Requalification](../observations/corrected-manager-closes-98858.json) retains 14 old closes via the same-tick update and two via the next order. The other 72 are unresolved. [New references](../observations/isolated-orders-98858.json) cover 214 updates and 79 closes. No close is supported by a newly projected point. The [independent reverse walk](../observations/audit-isolated-orders-98858.json) checks 1,274 original frames and rejects eight re-encoded mutations across the two event types. These are empirical predictions. No simulation or target sync is established.

## Offline reproduction

Use private JSON dictionaries from SHA-256 to local replay paths. ALL64 contains TEN with the 63 controls. TEN10 contains only the ten recordings of the earlier additional study. FRAMES and ADDITIONAL are the previous 48 and ten recording indices. Use an absent directory for FINAL6. SIX is [the six recording identities](../observations/new-manager-recordings-98858.json). For the historical manager tests use the 23,049 parent. For projection use 23,790, the former 88 branch, and the same two Dragon Shire archives as in the earlier point study.

```text
python fresh_manager_check_98858.py TEN10 TEN INPUTS23049 CHECK10
python fresh_manager_check_98858.py ALL64 TEN INPUTS23049 CHECK6 --final-six SIX
python isolated_order_controls_98858.py ALL64 FRAMES ADDITIONAL FINAL6 SIX REPORT
python isolated_orders_98858.py TEN INPUTS23790 FRAMES GATE WELLS REPORT ISOLATED
python audit_isolated_orders_98858.py TEN INPUTS23790 ISOLATED
python requalify_closes_98858.py TEN INPUTS23790 FORMER88 FRAMES REPORT CORRECTED
```
