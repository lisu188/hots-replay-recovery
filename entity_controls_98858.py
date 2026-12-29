"""Find physical operands for summons, Nova and late pings in the pinned recording cohort."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from click_lifetimes_98858 import births, next_generation
from command_snapshot_owners import OwnerHistory
from encoders import encode_tracker_events
from fire_records_98858 import shape
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, timeline
from merc_laner_births_98858 import STOCK
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from ping_cue_controls_98785 import shape as ping_form
from point_sessions_98785 import strip
from reference_cohort_98858 import PINS, recordings
from repair_r8_command_sequences import encode_physical
from role_controls_98858 import unit

NOVA = "HeroNova"
BEETLE = "AnubarakBeetleSpitBeetle"
CLONE = "NovaHoloClone"
GLOBE = "RegenGlobe"
MISSING = {"AbathurEvolvedMonstrosity", "AbathurLocustBombardStrain", "AbathurLocustNest",
           "NovaHoloCloneCloaked", "TownCannonTowerL2Standalone"}
LINKS = {NOVA, BEETLE, CLONE} | MISSING
LANE = {"RangedMinion", "FootmanMinion", "WizardMinion", "MercLanerMeleeKnight", "VehicleDragon"}
CLICK = LINKS | LANE | {GLOBE}


def phase(view, word, loop, bits):
    key = divmod(word, 1 << bits)
    state = at(view["states"].get(key, ()), loop)
    if not state or (state[0] >= loop and state[3]) or next_generation(view["gen"], key, loop) != "current":
        return None
    h = view["owners"]
    slot, gen = key
    pos = bisect_right(h.times[slot], loop)-1
    if pos < 0:
        return None
    current = h.states[slot][pos]
    if current.recycle != gen or current.pair[0] != state[2] or current.alive != state[3]:
        return None
    status = "live" if state[3] else f"death+{loop-state[0]}"
    return state[1], current.pair, status


def owner_form(owners, players):
    a, b = owners
    if a == b and a in players and 1 <= a <= 10:
        return "hero"
    if a in players and 1 <= a <= 10 and b in (11, 12):
        return "pilot"
    return f"{a}.{b}"


def scan(job):
    key, path, length = job
    pinned(path, length, key)
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]) == (98858,)*3 and
              head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong control")
        dragon = p.decode_replay_details(read_member(arc, "replay.details"))["m_cacheHandles"][-1][8:].hex() == STOCK
        tracker = read_member(arc, "replay.tracker.events")
        possible = sorted(n for n in LINKS if n.encode("ascii") in tracker)
        result = dict(sha256=key, tracker=digest(tracker), stock_dragon=dragon, tracker_strings=possible)
        if not possible and not dragon:
            return result
        raw = read_member(arc, "replay.game.events")
    events = list(p.decode_replay_tracker_events(tracker))
    states = timeline(events)
    roles = {tag for tag, seq in states.items() if any(s[1] in LINKS for s in seq)}
    view = dict(states=states, gen=births(events), owners=OwnerHistory(events))
    players = {r["m_playerId"] for r in events if r["_eventid"] == 9 and r["m_userId"] is not None}
    counts = Counter(seq[0][1] for seq in states.values() if seq[0][1] in LINKS)
    prior = pos = verified = 0
    for row in events:
        n, rem = divmod(row["_bits"], 8)
        check(n and not rem, "Tracker size")
        if (row.get("m_unitTagIndex"), row.get("m_unitTagRecycle")) in roles and row["_eventid"] in (1, 2, 3, 4, 6, 12):
            check(encode_tracker_events([dict(row, _gameloop=row["_gameloop"]-prior)], p) == tracker[pos:pos+n],
                  "Tracker bytes")
            verified += 1
        prior, pos = row["_gameloop"], pos+n
    check(pos == len(tracker), "Tracker length")
    refs, kinds, events_seen = Counter(), Counter(), Counter()
    prior = pos = checked = 0
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        t, k = row["_gameloop"], row["_eventid"]
        n, rem = divmod(row["_bits"], 8)
        check(n and not rem and prior <= t, "Physical framing")
        if k in (47, 48, 98, 110):
            events_seen[str(k)] += 1
        target = unit(row)
        word = row["m_unitTag"] if k == 39 else row["m_unit"] if k == 36 else target["m_tag"] if target else 0
        if word and (k in (36, 39) or divmod(word, 1 << 22) in roles):
            item = phase(view, word, t, 22)
            if item and item[0] in (CLICK if k in (36, 39) else LINKS):
                name, owners, state = item
                form = owner_form(owners, players)
                frame = raw[pos:pos+n]
                check(encode_physical(p, row, prior) == frame == native_encode([native_row(strip(row), prior, p)]),
                      "Native control frame")
                checked += 1
                if k in (36, 39):
                    refs[f"{name}/{form}/{state}/{k}"] += 1
                    if k == 36:
                        kinds[f"{name}/{form}/{ping_form(row)}"] += 1
                elif state == "live" and (target["m_targetUnitFlags"], target["m_timer"]) == (111, 0) and \
                        owners == (target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]):
                    link = target["m_snapshotUnitLink"]
                    refs[f"{name}/{form}/live/{k}/{link}"] += 1
                    if k == 27:
                        kinds[f"{name}/{form}/{shape(row)}"] += 1
        prior, pos = t, pos+n
    check(pos == len(raw), "Wrong game size")
    return dict(result, game=digest(raw), game_rows=i+1, births=counts, verified_tracker=verified,
                verified_game=checked, roles=refs, forms=kinds, other_events=events_seen)


def combine(cases):
    active = [r for r in cases if "game" in r]
    check(len(cases) == len({r["sha256"] for r in cases}) == 83 and
          len({r["game"] for r in active}) == len(active) and sum(r["stock_dragon"] for r in active) == 12,
          "Cohort mismatch")
    def joined(field):
        items = Counter()
        for row in active:
            items.update(row[field])
        return {k: [items[k], sum(k in r[field] for r in active)] for k in sorted(items)}
    return dict(build=98858, root=ROOT, reference=PINS[1], scanned=len(cases), analyzed=len(active),
                triggers=sorted(LINKS), selection="stock_dragon_or_tracker_string",
                games_read=sum(r["game_rows"] for r in active), cases=cases, columns=["occurrences", "recordings"],
                verified_tracker=sum(r["verified_tracker"] for r in active),
                verified_game=sum(r["verified_game"] for r in active), births=joined("births"),
                roles=joined("roles"), forms=joined("forms"), verified_target_allocation=False)


def measure(index, observations, workers):
    jobs = [(key, path, path.stat().st_size) for _, key, path in recordings(index, observations)]
    check(1 <= workers <= 3, "Worker count")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return combine(list(pool.map(scan, jobs)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("index", type=Path)
    cli.add_argument("observations", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--workers", type=int, default=2)
    a = cli.parse_args()
    check(not a.destination.exists(), "Use a fresh destination")
    report = measure(a.index, a.observations, a.workers)
    with a.destination.open("xb") as f:
        f.write((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print(report["analyzed"], report["games_read"], report["verified_tracker"], report["verified_game"])
