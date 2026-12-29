# Conditional lobby choices for TEN on 98858

The [28,414-input checkpoint](CHECKPOINT_28414_98858.md) supplies 441 of the 582 assignments. These stay byte-identical. An optional, separately marked policy adds the declared default to each of 140 positions for which the source has **no definition**. The resulting 581-record stream is a sparse alternative. It must stay separate from the authoritative choices and from the server lobby.

| IDs | Meaning | Slots | First declared word |
| --- | --- | ---: | --- |
| 4036–4042 | Readiness for seven queue types | 70 | `met` |
| 4047–4052 | Fill permission for six roles | 60 | `yes` |
| 4053 | Expanded hero role | 10 | Empty |

[Attribute labels](https://github.com/HeroesToolChest/Heroes.StormReplayParser/blob/5b83c49e43010ffec9e3bac8f055335567015e92/Heroes.StormReplayParser/ReplayAttributeEventType.cs) supply terminology only. The table order, allowed words, default, scope, selected indices and physical assignments come from the recordings. The producer checks all 11,620 positions in 83 distinct build-98858 private games and all 420 positions in three earlier Quick Matches on 75589, 95301 and 98285. Each position matches index zero and the declared default. The current cohort lacks a 98858 Quick Match. No historical player action or server entitlement can be inferred from unanimity. The producer does not copy an individual player's settings.

Ten current games have a nonidentity mapping from attribute scope to server slot. Use that mapping for the server selections. For the setup slot use the one-based attribute scope directly. This checks all 27 Brightwing appearances against their hero in the setup. All 830 current slots name a skin. None witnesses the [random Brightwing skin](BRIGHTWING_SOURCE_SKIN.md) in TEN. Attribute 4034 of scope 1 remains absent in the sparse alternative. The fixed-size 7,575-byte layout keeps the original voice mask and values. The conditional mask marks 60,573 of 60,600 bits, up from 59,303. All 27 remaining bits belong to that single voice word.

[Producer](../observations/conditional-lobby-98858.json) · [Independent byte audit](../observations/audit-conditional-lobby-98858.json)

## Reproduction

Use private JSON dictionaries mapping whole-recording SHA-256 to local paths. CURRENT_INDEX uses the [83 recording profile](../observations/reference-cohort-98858.json). QUICK_INDEX uses the three keys in `conditional_lobby_98858.QUICK`. Keep all recording paths and binary outputs local. Use a fresh destination.

```text
python conditional_lobby_98858.py TEN CHECKPOINT_28414 CURRENT_INDEX QUICK_INDEX observations FRESH
python audit_conditional_lobby_98858.py CHECKPOINT_28414 CURRENT_INDEX QUICK_INDEX observations FRESH
python -m unittest test_conditional_lobby_98858
```

Two runs using separate reference indexes produced identical files. The audit reads the raw words directly, checks the complete ordering against the controls, reconstructs the alternative independently and detects nine changes including an invented voice word. Neither the server lobby nor playback is verified.
