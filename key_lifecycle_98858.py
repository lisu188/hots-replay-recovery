"""Audit (wire user, sequence) histories without merging repeated physical orders."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from command_descriptor_history_98858 import descriptor
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol

BASE = (3847122, "acb36ebe04231e5c16f0bb1918f7c67c072bbc0150848259e5f57d7cae67aa7d")
OVERLAY = (4424536, "e879e5daf05111021c665d388a490f01ff5db63252be7520f312d2026224904e")
FAMILY = {27, 103, 104, 105}
FAULTS = ("missing_key", "orphan_close", "orphan_update", "duplicate_close",
          "update_after_close", "multiple_prior_issuers", "nonzero_manager",
          "different_latest_source_issuer", "conditional_order_reuses_source_key")


@dataclass(frozen=True)
class Event:
    ordinal: int
    tick: int
    user: int
    kind: int
    key: int | None
    state: int | None = None

    @property
    def track(self):
        return self.user, self.key


def read(i, row):
    return Event(i, row["_gameloop"], row["_userid"]["m_userId"], row["_eventid"],
                 row["m_sequence"], row.get("m_state"))


def audit(source, projection):
    """Treat each new 27 as a new physical segment. A close never carries into the next one."""
    originals = defaultdict(list)
    by_user = defaultdict(list)
    for r in source:
        if r.kind == 27:
            originals[r.track].append(r.ordinal)
            by_user[r.user].append(r.ordinal)
    previous = {}
    orders = defaultdict(list)
    closed = set()
    counts = Counter({k: 0 for k in FAULTS})
    counts.update({"rows_" + str(k): 0 for k in FAMILY})
    last = -1
    tick = 0
    for r in projection:
        check(r.ordinal > last and r.tick >= tick, "Physical order changed")
        last, tick = r.ordinal, r.tick
        counts["rows_" + str(r.kind)] += 1
        if r.key is None:
            counts["missing_key"] += 1
            continue
        track = r.track
        src = originals.get(track, ())
        issued = orders[track]
        if r.kind == 27:
            if r.ordinal not in src:
                counts["conditional_orders"] += 1
                if src:
                    counts["conditional_order_reuses_source_key"] += 1
            if issued:
                counts["return_windows"] += 1
                counts["after_close" if issued[-1] in closed else "without_projected_close"] += 1
                if previous[r.user] == issued[-1]:
                    counts["no_interposed_order"] += 1
                    history = by_user[r.user]
                    pos = bisect_right(history, issued[-1])
                    while pos < len(history) and history[pos] < r.ordinal:
                        if history[pos] not in src:
                            counts["missing_other_key_orders_in_return_windows"] += 1
                        pos += 1
                else:
                    counts["interposed_order"] += 1
            issued.append(r.ordinal)
            previous[r.user] = r.ordinal
            continue
        if r.kind == 103 and r.state != 0:
            counts["nonzero_manager"] += 1
            continue
        if not issued:
            counts["orphan_close" if r.kind == 103 else "orphan_update"] += 1
            continue
        if len(issued) > 1:
            counts["multiple_prior_issuers"] += 1
        else:
            counts["one_prior_issuer"] += 1
        if len(src) > 1:
            counts["references_on_repeated_source_key"] += 1
            counts["repeated_key_references_" + str(r.kind)] += 1
        issuer = issued[-1]
        if src and max((i for i in src if i < r.ordinal), default=None) != issuer:
            counts["different_latest_source_issuer"] += 1
        if r.kind == 103:
            if issuer in closed:
                counts["duplicate_close"] += 1
            closed.add(issuer)
        elif issuer in closed:
            counts["update_after_close"] += 1
    counts["distinct_order_keys"] = sum(bool(v) for v in orders.values())
    counts["conditional_orders"] += 0
    counts["repeated_order_keys"] = sum(len(v) > 1 for v in orders.values())
    counts["closed_order_segments"] = len(closed)
    counts["segments_without_close"] = sum(len(v) for v in orders.values()) - len(closed)
    counts["last_segments_without_close"] = sum(bool(v) and v[-1] not in closed for v in orders.values())
    return dict(sorted(counts.items()))


def starts(mapping, count):
    """Use only the first source ordinal for many-to-one orders and their contracted snapshots."""
    result = []
    for i, index in enumerate(mapping):
        if index is None:
            continue
        check(type(index) is int and 0 <= index <= len(result), "Invalid output index")
        if index == len(result):
            result.append(i)
    check(len(result) == count, "Missing wire row")
    return result


def decode(raw, source, ordinals):
    protocol = target_protocol()
    tick = 0
    history = []
    previous_order = {}
    descriptors = {}
    statuses = Counter()
    for i, row, physical in zip(ordinals, protocol.decode_replay_game_events(raw),
                                iter_game_events(raw), strict=True):
        check(native_row(row, tick, protocol) == physical.event, "Wire decoders disagree")
        tick = row["_gameloop"]
        if row["_eventid"] not in FAMILY:
            continue
        r = read(i, row)
        old = source[i]
        check((r.user, r.tick) == (old.user, old.tick), "Wrong physical binding")
        if r.kind != old.kind:
            check(r.kind == 27 and old.kind in (104,105), "Unexpected kind transition")
        if old.key is not None:
            check(r.key == old.key, "Changed explicit key")
        if r.kind == 27:
            desc = descriptor(row)
            if r.track in descriptors:
                statuses["same" if descriptors[r.track] == desc else "different"] += 1
                if previous_order[r.user] == desc:
                    statuses["same_as_preceding_descriptor"] += 1
            previous_order[r.user] = descriptors[r.track] = desc
        history.append(r)
    return dict(audit(source.values(), history), return_descriptors=dict(statuses))


def verify(original, base, candidate):
    old, raw = game(original, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Different TEN game data")
    source = {i:read(i,row) for i,row in enumerate(old.decode_replay_game_events(raw))
              if row["_eventid"] in FAMILY}
    result = {}
    with ZipFile(BytesIO(pinned(base, *BASE))) as z:
        ids = [r[0] for r in json.loads(z.read("game/source-ordinals.json"))]
        check(len(ids) == 25105 and ids == sorted(set(ids)), "Different base coverage")
        result["base_25105"] = decode(z.read("game/sparse-game-inputs.bin"), source, ids)
    with ZipFile(BytesIO(pinned(candidate, *OVERLAY))) as z:
        mapping = json.loads(z.read("source-to-output.json"))
        check(len(mapping) == 104257, "Different mapping length")
        result["conditional_41732"] = decode(z.read("conditional-game-inputs.bin"), source, starts(mapping,41732))
    return dict(projections=result, source_sha256=SOURCE, source_order_rows=sum(r.kind == 27 for r in source.values()),
                complete_simulation=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "base", "candidate"):
        cli.add_argument(name, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2, sort_keys=True))
