# Brightwing target link and height

[Verifier](../brightwing_altitude_98858.py) · [Measurements](../observations/brightwing-altitude-98858.json)

Two original 41810 recordings select and target `HeroFaerieDragon` as unit link **64**. Both 98858 Dragon Shire recordings use **470**. The verifier binds the lobby hero to the tracker owner and checks the live unit generation, owner pair, selection subgroup and physical snapshot. No other identified live type shares either link in its recording. The matching frames re-encode exactly.

| Recording | Link | Selection additions | Ordinary issues | Explicit issues | Updates |
|---|---:|---:|---:|---:|---:|
| TEN 41810 | 64 | 2 | 32/33 | 35/37 | 419/429 |
| 98858 `4dc5914f` | 470 | 1 | 64/84 | 33/33 | 3/3 |
| 98858 `a5a1ea96` | 470 | 1 | 23/27 | 13/13 | 2/2 |

Each fraction counts target snapshots exactly 4,096 units above the X-first, two-stage interpolated ground height on the recording's own map. All shown snapshots have target flags 111 and timer zero. Ordinary commands have no ability or optional fields and use flags 0x100108 or 0x80108 for their respective builds. The separate 41810 reference `036e05a1` supplies one selection, 11 ordinary issues, 21 explicit issues and 269 updates for link 64. Its different map was unavailable for height checks.

The original 41810 Dragon Shire height grid matches the revised well map byte for byte. The current XML member matches its pinned 98858 catalog entry by content key and size. Its `HeroFaerieDragon` unit declares Height 1, consistent with one 4,096-unit coordinate step. A separate `FaerieDragonFlight` missile mover uses the Flying path mode. The unit has no direct mover assignment in that XML. The historical roster confirms the hero's identity and Phase Shift ability. Historical unit XML height and the cause of the higher snapshots remain unverified.

One original ordinary snapshot is 4,114 above ground and 24 current ones also exceed 4,096. A rule requiring exact equality at 4,096 can support a subset of recorded targets. It cannot infer missing coordinates, predict movement or establish playback.

```text
python brightwing_altitude_98858.py TEN OLD_036E05A1 ORIGINAL_MAP WELLS STOCK_MAP HISTORICAL_ROSTER MANIFEST98858 BRIGHTWING_XML OUTPUT CURRENT_4DC5914F CURRENT_A5A1EA96
```
