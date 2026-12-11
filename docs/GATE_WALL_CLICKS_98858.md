# Dragon Shire gate and wall click attempts

Native 98858 recordings supply unit-click evidence for four additional structure variants. Two control files are sufficient to reproduce the extension. All ten qualifying control frames in those two files encode the sole field of event 39, a mandatory unsigned 32-bit unit tag. Each click resolves to a living instance of that particular structure before its next lifetime transition.

| Structure | Native clicks in the two files | Original TEN clicks recovered |
|---|---:|---:|
| TownGateL3VerticalRightVisionBlocked | 2 | 19 |
| TownGateL3BRULTRVisionBlocked | 4 | 8 |
| TownWallRadial4L2 | 2 | 11 |
| TownWallRadial18L3 | 2 | 1 |

The gate evidence comes from capture `2b50eb34`, the wall evidence from `dab7290d`. The TEN projection uses opening object ranks on the pinned well map and checks each original instance against its own tracker lifetime. It keeps the original player, loop and ordinal and converts the tag from an 18-bit to a 22-bit generation field. The independent audit recovers all 39 directly from authored map ranks, checks their enclosing original frame bytes and detects a changed generation. These additions bring the 1,702 historically modeled candidate clicks to 1,603 current-format inputs. The scan of 24 native captures found no qualifying click on HeroNova or TownCannonTowerL2Standalone, accounting for the remaining 50 and 49 in that candidate set. TEN contains 2,756 clicks overall. [Previous click projection](TYRANDE_CLICKS_98858.md) · [24-capture screen](../observations/greymane-click-cohort-98858.json)

The 278-byte payload has SHA-256 `e9a26f47c70b8532dbc919713eecba334b69ddc7e6f5f0b4f8db3af194af5950`. The 666-byte ledger has SHA-256 `00eb602211c8e6676caa0b874b7a88651315e24af22d022704317459791b683a`. Run `gate_wall_clicks_98858.py --help` and `audit_gate_wall_clicks_98858.py --help` for the fixture arguments. [Original and target evidence](../observations/gate-wall-clicks-98858.json) · [Independent map-rank audit](../observations/gate-wall-clicks-audit-98858.json)
