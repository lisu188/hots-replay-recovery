# Dragon Shire's first minion wave on build 98785

The reconstructed historical-layout map schedules 42 regular minion births at loops 691–699. The projection lists each birth's source ordinal, loop, type, controlling player, upkeep player and integer coordinates. The two unit tag fields remain unresolved. TEN's ordinal 364, at loop 698, is a separate Abathur locust birth between regular minions. [Projected fields and recording checks](../observations/first-wave-98785.json)

The custom map contains the original 540,292-byte Objects member, SHA-256 `5b1f268a147bc854a1d0321826f9e055f45aa690cb970f0e703c5e8cf01476a9`. Its callback adds 79 loops to the stock timer, retains the 1.875 group spacing and waits one loop between groups. The existing lane model uses authored waypoints and a held-out per-build formation template. The complete historical template matches all 42 TEN first-wave birth positions and all 42 positions in each of the other three historical recordings, including the template recording. Across the 15 build-98348 recordings, 629 of 630 first-wave placements match the stock template. All 42 placements in the genuine 98785 Dragon Shire replay also match the stock template. Applying the historical coordinates to that stock 98785 replay yields 28 exact matches out of 42.

| Recording | First footman's slot and generation | First wave loop |
|---|---|---:|
| TEN, build 41810 | 102, 2 | 691 |
| Historical `7efa1c33` | 117, 3 | 691 |
| Historical `2fca3c78` | 98, 2 | 691 |
| Historical `8c4fb839` | 141, 2 | 691 |
| Stock 98785 `5cb12413` | 184, 1 | 612 |

All four old recordings have the same 54 ordered gate-blocker deaths. Every one of the 42 wave positions has at least two different tags across these recordings. In the 98785 recording the first six minions have generation-one tags 184–189. The highest slot visible in earlier tracker birth or initialization records is 183. The remaining 36 wave births reuse blocker indices at generation two. Among them, zero-based wave ordinals 9, 10 and 14 use blocker death ranks 28, 48 and 45. This ordering rules out taking recorded deaths as the retirement order, completing the drains before reuse, and allocating in birth order under the recovered 98348 pool model. [Pool ordering test](BLOCKER_DRAIN_ORDER.md)

The offline pool test fixes a reverse-index traversal and varies the unobserved eligibility of one blocker between two pre-wave drains. This generates 54 possible first reused tags, one per blocker, under the recovered build-98348 model. Choosing the actual tag requires the applicable 98785 allocation logic and TEN's per-unit eligibility, retirement and drain state. The first unfilled tracker record remains ordinal 328 at loop 691. The receipt keeps both tag fields out of the projected records.

Run `python first_wave_98785.py --help` for the six paths used to reproduce the receipt. The replay fixtures, map packages and original paths stay private. The old cohort receipt identifies the 19 existing reference cases.
