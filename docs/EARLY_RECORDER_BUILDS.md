# Early HotS recorder metadata

On 2026-12-12 all six rows in each of four archived [versions files](https://github.com/mdX7/ngdp_data/tree/d8bcfafa67e7408c95d33caa3733729aff17c6fe/US/hero) agreed on the following values. The third-party copies were read at a pinned commit. [versions.json](../observations/early-recorder-versions.json) records exact URL, body length, SHA-256 and matching rows. The last three builds coincide with the command recording comparisons in [the older recordings](PUBLIC_COMMAND_TRANSITION.md).

| Version | BuildConfig | CDNConfig |
|---|---|---|
| 2.27.3.57062 | e6f660c6db45e0d245a9547658e17dfa | 265e797e7dcde04a27a0d860c087de66 |
| 2.32.3.65006 | bd9d9a6e65c06e91b2566b4a6661e1a4 | df16ee3884e467aa75f7ee29dec5b1e8 |
| 2.35.0.66488 | 9e9501ce50e148e8626d68af65d78de2 | 10ac99db3c78bdfa2363267ec740f758 |
| 2.37.1.68509 | e7ac2030a8fa1a1211c643c2abac1c98 | 2e1ea0b0bb4a5311e6dae815da37f94a |

Only the 57062 BuildConfig occurs among these eight filenames in the cached [Hero-Live-a tree](https://github.com/mdX7/tact_configs/tree/d26016aa08631903d1dd3bc22483a338767cd5d0/tpr/Hero-Live-a). Its 692-byte body has the expected MD5 and SHA-256 `de6b7af90e5c35de386096b38a27c6c5931ff5a2a7c5c3d696a38d6d2749a17e`. Its install manifest should occupy 37,134 encoded bytes with EKey `2ea50ec791d4fc1a811af46a513979d7` and 38,364 decoded bytes with CKey `4d0dd4dc1a05ce299639a0069697c8af`. The two independent listings agree on the key, though they have the same archivist.

The [install requests](../observations/early-install-57062.json) returned HTTP 404 on EU and US and 403 on level3. The three later BuildConfig requests, two early encoding probes and one 77981 install probe returned 404 on EU. The [local index scan](../observations/early-recorder-indices.json) had no full EKey matches in 195 .index files and no 9-byte prefix matches in 16 .idx files for the seven available encoding, install or download EKeys. These results cover the named URLs, immutable tree and current local indices only. Other caches and older CDN archives may differ.

A preserved 57062 install manifest or matching archive indices would allow a follow-up to identify executable content keys. These probes did not recover an executable. The recorder in 57062 could also differ from 41810. [The later native descriptor model](IMPLICIT_COMMAND_PATH_98858.md) leaves that dependency open.
