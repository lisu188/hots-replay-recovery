# Tyrande's ordinary point orders

A second 98858 Tyrande recording, SHA-256 `9d03b55bd84716edaf1238230fa9fc55c09ab22ae25e3dc31c3901d1ff35d754`, fills the ordinary-mode gap identified in [the earlier study](TYRANDE_POINT_MODES.md). Its 69 physical W and E commands have flags 256 and a selected, living Tyrande. The first current reference uses a different mode.

| Ability | 41810 link | 98858 link | TEN orders admitted | Current ordinary-mode examples |
| --- | ---: | ---: | ---: | ---: |
| Sentinel W | 242 | 672 | 39 | 23 |
| Lunar Flare E | 352 | 675 | 41 | 46 |

The historical card describes the W owl traversing the battleground and the E stun at a target area. The current XML places Sentinel on Ability2, range 500 with minimap targeting enabled. Lunar Flare is Ability3 with base range 10.5. The three-entry spacing in the current ability declarations agrees with the observed link spacing. Among these two abilities, only W has minimap examples in TEN and the previous 98858 control. The cold audit checks a corroborating observation through loop 2000. Each recording has four point orders from each of its two caster-specific links, after excluding links shared with other users. This early count is a cross-check, not an assignment rule.

The source player, issue loop, XYZ, sequence and command flags survive unchanged. Only the ability link changes and the newer vector field is absent. Three historical W attempts with flags 65792 would require flags 33024. The ten modern minimap examples instead use 1081600. These three source ordinals remain withheld.

Run the generator with the original match, earlier Volskaya control, new control, historical catalog, current catalog directory, original-layout gate and wells packages and the 23,790-input parent.

```text
python tyrande_orders_98858.py TEN VOLSKAYA CURRENT HISTORY CATALOGS GATE WELLS INPUTS23790 FRESH
python audit_tyrande_orders_98858.py TEN CURRENT INPUTS23790 FRESH --report AUDIT
```

Two runs produced the same 1,904-byte stream and 1,308-byte ordinal ledger. The independent audit constructs the anonymous native payloads from source frames, checks current physical examples, and rejects mutations to ability, flags, sequence, all three coordinates, issuer, loop and ordinal. Neither cast outcomes nor synchronization or native playback are verified.
