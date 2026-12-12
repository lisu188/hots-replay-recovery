# Symbolic timer registrations in the adapted map

The [source check](../timer_registration_98858.py) binds 301 direct
`TriggerAddEventTimer` calls on 65 of the 1,202 trigger destinations to 287
of the 713 named timer constructors. Every call uses its own newly created
trigger. Registrations span trigger ordinals 37 through 1180. The gates timer
accounts for 15 associations. Each of the other 286 cells occurs once.
The [aggregate receipt](../observations/timer-registration-98858.json) hashes
the full ordered mapping.

Five declared integer constants resolve 27 indexed references, including
parenthesized enum constants. The resolver checks each subscript against the
declared dimensions and requires a timer at the selected leaf. Each constructor
must precede its callback in the [startup trace](GALAXY_INTERLEAVING_98858.md).
The source checks exclude overlapping initializer writes to a selected cell or
ancestor, a second direct assignment in any trigger creation function, and
unexpected library wrapper implementations. This ordering assumes successful
ordinary initialization without reentry or unobserved native mutation.

The [conservative timer use check](LIVE_GLOBALS_98858.md) recognizes **21**
registrations on 21 distinct stable cells. Of the remainder, six UI kill-log
cells belong to a family with two explicit assignments outside initialization.
The helper `libUIUI_gf_KillLogHideItem` shifts timer references and stores a
temporary timer in the last element. The source does not establish that the
helper ran. The other 274 registrations have no detected direct rebinding but
lack the conservative stability proof. The write scan checks explicit
assignments to a named family or ancestor, leaving indirect writes unresolved.

In 22 of the 65 trigger initializers, an explicit `TriggerEnable(..., false)`
precedes 61 of the 301 timer associations. That call addresses the trigger.
The timer listener's native enabled word remains unknown.

## Reproduction

Run `python timer_registration_98858.py MEMBERS CATALOG ADAPTED_MAP observations`
and `python -m unittest test_timer_registration_98858`. The inputs are the
same pinned files as in the startup trace.

```python
from galaxy_interleaving_98858 import evidence, trace
from sound_live_globals_98858 import load_sources
from timer_registration_98858 import registrations

candidate, files = load_sources(root, index, wells)
events, _, _ = trace(candidate, files, evidence(observations))
rows = registrations(candidate, files, events)
```

All ordinals are zero based. Each row has the association ordinal
`registration`, direct trigger ordinal `trigger`, `destination`, `callback`,
normalized timer path `timer`, index `constructor` among all 2,106 named
constructors including conditional sound links, `timer_ordinal` among 713
timers and `source_event` within the interleaved source events. The flags
`stable` and `may_rebind` describe separate tests. `enable_before` records
the latest explicit enable call in the same initializer, if present. None of
the ordinals represents a runtime slot, generation, handle or checksum.
