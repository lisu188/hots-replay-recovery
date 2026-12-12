# Event 27 lifetimes in two sparse TEN projections

[Audit](../key_lifecycle_98858.py) · [Aggregate results](../observations/key-lifecycle-98858.json) · [Historical evidence](RETURNING_ORDERS_98858.md)

The [25,105-input baseline](CHECKPOINT_25105_98858.md) and the older conditional 41,732-input experiment were checked separately. The experiment contains a 25,044-input baseline. It does not contain the later 43 ability orders or the 18 rechecked closes. Each archive is pinned by length and SHA-256. Two decoders agree on the physical events. For many-to-one bindings the first source ordinal identifies the output record.

| Observation | 25,105 baseline | 41,732 conditional |
| --- | ---: | ---: |
| Event 27 orders | 2,946 | 11,703 |
| Distinct user and sequence pairs on orders | 2,932 | 11,689 |
| State-zero 103 closes | 531 | 3,456 |
| 104 point updates | 2,219 | 7,164 |
| 105 unit updates | 27 | 27 |
| References with exactly one earlier issuer | 2,777 | 10,647 |
| Order segments with no represented close | 2,415 | 8,247 |
| Last segments on each key with no represented close | 2,401 | 8,233 |

For each wire user and sequence, a new event 27 starts a new physical segment even when it restores a prior descriptor. Input order resolves events on the same loop. Every represented reference has exactly one earlier issuer in its own stream. Wherever the source contains an explicit order on the same key, the issuer agrees with the most recent prior source order. No segment contains duplicate closes or updates after a close. None of the 8,800 synthetic orders reuses a key from a physical 41810 event 27. The audit cannot prove the correct historical assignment of a keyless input.

Both projections contain 14 repeated user and sequence pairs. Every returning order restores the earlier projected descriptor. Three point and two unit updates use these keys. All five occur before the return, with exactly one earlier issuer. A uniqueness test over the entire match would incorrectly reject them.

In nine windows at least one other order from the same user separates the two issuances in the projection. In the other five windows, the sparse stream omits the single different-key order that separated the two original orders. This makes the repeated descriptors consecutive among that user's projected orders. This gap affects command history even though all represented references have unique earlier issuers. Keep the two physical orders distinct.

A missing projected close does not establish an active runtime order. The audit does not establish simulation equivalence, synchronization or native playback.

```text
python key_lifecycle_98858.py TEN BASE_25105_ZIP CONDITIONAL_41732_ZIP
python -m unittest test_key_lifecycle_98858
```
