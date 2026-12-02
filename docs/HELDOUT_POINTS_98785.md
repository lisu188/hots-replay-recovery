# Held-out tests for TEN's point updates

The 98785 reconstruction adds 47 recorded point updates, bringing the game stream to 20,683 of 104,257 input records. Each addition keeps its original ordinal, loop, player and coordinates and supplies the sequence from an earlier explicit command already admitted for that player. The ordered map's bounds and synchronous heightmap match the historical-layout reference. [Result](../observations/heldout-points-98785.json)

The two predicates were fixed after studying eight 98785 controls. Both require two consecutive issues from the same player, only point updates between them apart from an optional final state-zero close, and at most one update per game loop. The first update must occur in the issuing loop and change the point. The first rule predicts that update, and the second predicts later-loop updates in the same interval. [Original predicate definitions](../point_sessions_98785.py)

| Physical recordings | First changed point | Later points in the interval |
|---|---:|---:|
| Eight original 98785 controls, used to formulate the predicates | 3,701 / 3,701 | 2,826 / 2,826 |
| Additional 98785 control, Garden of Terror | 495 / 495 | 444 / 444 |
| Additional 98785 control, Battlefield of Eternity | 760 / 760 | 675 / 675 |
| Twenty-four numeric 98348 controls | 12,041 / 12,041 | 10,479 / 10,479 |
| Five 41810 recordings | 134 omitted fields | 341 omitted fields |

The two additional matches were scored without changing the predicates. They have no overlapping player accounts. The Garden of Terror players also appeared in the original sample. The Battlefield of Eternity fixture was selected before its game events were inspected. Both the schema encoder and native-layout encoder reproduced the enclosing frames in each numeric control. [Garden of Terror match](https://heroeslounge.gg/match/view/27786) and [Battlefield of Eternity match](https://heroeslounge.gg/match/view/27805)

TEN contributes 22 first updates and 25 later updates. Their source fields are absent. All 47 inferred values also agree with the previously constructed 98285 intermediate. Removing the 47 additions and recalculating frame deltas reproduces every byte of the 20,636-row parent. The continuous opening still ends at loop 65, with 33 records. The projection leaves 83,574 source inputs and 308 synchronization checks unresolved.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Combined game stream | 179,323 | `6f5b62235f807178db75e8335f720226563c3c6ecc6ace9625ab65656d524dab` |
| Original-ordinal ledger | 340,050 | `d7293917044a0dfa6629e2b87f20b729bc951c515fb45586a4858bb753935f56` |

## Reproduce

Supply the 29-fixture manifest, the original point-session receipt, the two additional replays, the original TEN recording and historical-layout GateOrder map, the ordered target map, the protected earlier intermediate, the 20,636-row parent directory and a fresh destination. The ninth replay is `b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18` (1,191,738 bytes), and the tenth is `23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb` (1,574,655 bytes). [Ninth replay](https://heroeslounge.gg/storage/app/uploads/public/6b0/896/3dc/6b08963dc5a67296566533.stormreplay) and [tenth replay](https://heroeslounge.gg/storage/app/uploads/public/6b0/f31/ebe/6b0f31ebee687395681579.stormreplay)

```text
python heldout_points_98785.py MANIFEST POINT-SESSION-RECEIPT NINTH TENTH SOURCE GATE ORDERED PRIOR-R8 PARENT OUTPUT --jobs 4
```
