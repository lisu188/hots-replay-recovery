# Startup order of retained Galaxy objects

Grouping all global constructors before all trigger callbacks changes **350 class bytes**
in the conditional 5,416-object trace. Four callback arguments intervene between the
first 87 constructors and the other 1,731 ordinary constructors. The same comparison
changes 444 bytes when all 288 sound links resolve. This affects the input to a
registry checksum even when the class totals agree. No TEN checksum or handle
has been calculated.

## What the sources establish

[The harness](../galaxy_interleaving_98858.py) reads the adapted map and its 22
pinned Galaxy dependencies. It expands the ten library entry points, their calls
to variable initializers and their direct trigger registrations. Assuming the
completion guards start clear and there is no intervening script reentry, 81
variable calls perform ten initializations and skip 71 already initialized
bodies. The AI custom script is empty.

1. NativeLib constructs 53 player groups and 34 unit groups. Its four trigger
   registrations each use one nonempty callback name.
2. Core's dependency calls initialize Game, MapM, AIAI, UIUI, StEx, Sond, GDHL
   and Sprt before Core's own variables. These nine initializers account for the
   remaining 1,731 ordinary objects and all 288 conditional links.
3. The other 1,198 callback registrations follow in library and map order.

The merged source trace reproduces the pinned [constructor order](LIVE_GLOBALS_98858.md)
and [trigger literal order](GALAXY_LITERAL_CACHE_98858.md) independently.
Variable initialization contains 75 literal occurrences. Of these, 36 are empty
and 39 nonempty. The latter have 33 distinct values, three shared with trigger
arguments. Repeated loop iterations visit the same source site. In particular,
the 288 link initializations contain one such site. A second possible contribution
comes from 175 calls to 55 straight-line script wrappers, each of which calls
`TriggerAddEventGeneric` with its own named string constant. The 55 constant
values are distinct and disjoint from the other modeled script values. The code
does not establish the compiler's representation of these named constants.

## Conditional live counts

All cases assume the same 2,396 retained native constant boxes, 1,818 successful
ordinary constructors, a fresh ordinary registry, no release or restore, and a
retained class 17 box on each assumed cache miss. The simulation includes only
these contributors. It excludes other allocations, implicit temporaries, native
side effects and unrelated compiler data. The two endpoints omit all sound links
or retain all 288 respectively. Each row makes a separate cache assumption.

| Literal policy | No links | All links | Ranks with invariant class |
|---|---:|---:|---:|
| Callback names only | 5,416 | 5,704 | 3,601 |
| All direct trigger sites | 6,143 | 6,431 | 4,328 |
| Direct trigger and variable initializer sites | 6,182 | 6,470 | 4,336 |
| Previous row plus one first use per wrapper constant | 6,237 | 6,525 | 4,391 |
| All three sources shared by distinct nonempty value | 6,105 | 6,393 | 4,264 |

In the third row 41 script literal boxes precede the final constructor and two
more initializer literals follow it. Grouping globals first changes 659 class
positions with no links and 755 with all links. Class order treats argument
evaluation within a single call as source order. The model omits literal contents
from its class comparison and uses synthetic cache addresses.

The [aggregate receipt](../observations/galaxy-interleaving-98858.json) numbers
ranks from zero within this isolated trace. A rank is distinct from a native
slot. For each rank, bit K of its little-endian 32-bit mask permits class K.
Bit zero permits no object at that rank. For a required event at full rank i
with k earlier optional links, the earliest possible rank is i minus k and the
latest is i. Apply the same range to each optional event when present. This
envelope permits arbitrary subsets as a conservative test of uncertainty. It
does not establish that links to a shared descriptor resolve independently.
No particular live interval or native startup trace was observed.

Run with the same member tree, catalog and adapted map as the earlier analyses.

```text
python galaxy_interleaving_98858.py MEMBERS CATALOG ADAPTED_MAP observations
python -m unittest test_galaxy_interleaving_98858
```
