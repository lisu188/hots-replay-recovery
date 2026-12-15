"""Rebuild recorded implicit hero orders from source frames, independently of the projector."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from struct import unpack_from
import json

from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from hero_camera_lifetimes import independent_histories, lobby_predictions
from hero_revive_wire import source_curve
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from target_clicks_98858 import CONTROL_RECEIPT
from well_resources_98785 import WELLS

BASE = (265238, "a4f5c210cad4527f6f0a4271bb30f8bd55705b2644ac5cd43c68a2536e72d385")
INDEX = (428757, "d9e58a104e31d9af21c167b03597fee2990f729495a5742bc998fe1b8232eaab")
INTERVALS = "2e1c71cdce32133d20f7cb754ef7dfdd5ab977acb5d535fc127883560c20ed73"
ISSUES = "171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54"
EXTRA = "3ec592fb06025806317569f85a95c968d3ef5dd93c544746a667c1477e2e8227"
TARGETS = ("HeroAnubarak", "HeroBarbarian", "HeroGreymane", "HeroKaelthas", "HeroTyrande")


def links(directory):
    def receipt(name, hash_value):
        raw = (directory / (name+"-98858.json")).read_bytes().replace(b"\r\n", b"\n")
        check(hash_value in (digest(raw), digest(raw.replace(b"\n", b"\r\n"))), "Witness digest")
        data = json.loads(raw)
        check((data["build"], data["root"]) == (98858, ROOT), "Control build")
        return data

    issues = receipt("unit-issues", ISSUES)
    extra = receipt("extra-target-clicks", EXTRA)
    check(issues["map"]["map_sha256"] == extra["map"]["map_sha256"] == WELLS, "Map")
    control = receipt("click-controls", CONTROL_RECEIPT)["controls"] + [extra["control"]]
    evidence = issues["confirmed_source_snapshot_types"]
    out = {}
    for name in TARGETS:
        ref = evidence[name]["native_link_reference"]
        link = evidence[name]["type_link"]
        check(ref["link"] == link and not ref["observed_aliases"] and ref["selection_recordings"]
              and ref["update_recordings"] and evidence[name]["matched_implicit_issues"]
              and evidence[name]["distinct_issue_replays"], "Unconfirmed current link")
        check([n for n, witness in evidence.items() if witness["type_link"] == link] == [name],
              "Ambiguous current link")
        check(any(c["exact_ordinary_lives"].get(name) for c in control)
              and not any(c["different_ordinary_lives"].get(name) for c in control), "Click controls")
        out[name] = link
    return out


def height(grid, x, y):
    w, h = unpack_from("<II", grid, 8)
    u, a = divmod(x, 4096)
    v, b = divmod(y, 4096)
    if not (0 <= u < w-1 and 0 <= v < h-1):
        return None

    def line(y0):
        left, right = unpack_from("<H2xH", grid, 64 + 4*(y0*w+u))
        return (left*(4096-a) + right*a) // 256

    return (line(v)*(4096-b) + line(v+1)*b) // 4096


def life_test(path, predicted, states, owners):
    raw = path.read_bytes()
    check(digest(raw) == INTERVALS, "Revive evidence")
    info = json.loads(raw)
    horizon = info["source_core_death_loop"]
    check(info["source_sha256"] == SOURCE and horizon == 19521, "Life horizon")
    blocked = defaultdict(list)
    for item in info["intervals"]:
        tag = item["tag_index"], item["tag_recycle"]
        death = item["death_loop"]
        first = death + 16 * item["timer_seconds_98858"]
        revive = item["recorded_revive_loop"]
        history = states[tag]
        check(at(history, death) == (death, "Hero"+item["hero"], item["player_id"], False)
              and next((t for t, _, _, alive in history if t > death and alive), None) == revive,
              "Tracker interval")
        check(first + 1 == item["empirical_latest_normal_revive_loop"], "Timer spread")
        observed = horizon if revive is None else revive
        if observed < first or observed > first + 1:
            blocked[tag].append((min(observed, first+1), min(horizon, max(observed, first))))

    def living(word, t, owner):
        tag = divmod(word, 1 << 18)
        if tag not in predicted or not 0 < t < horizon or any(a <= t <= b for a,b in blocked[tag]):
            return None
        player, raw_name, dates = predicted[tag]
        name = raw_name.decode("ascii")
        state = at(states[tag], t)
        pair, status = owners.lookup(word, t, 18)
        if (state and state[0] < t and state[1:] == (name, player, True)
                and player == owner and at(dates, t) == (state[0], True)
                and pair and pair[0] == player and status in ("alive", "revived")):
            return name, pair
        return None

    return living


def selection(items, delta):
    mask = delta["m_removeMask"]
    if mask == {"ZeroIndices": []}:
        items = ()
    elif items is None:
        return None
    elif mask != {"None": None}:
        width, bits = mask["Mask"]
        check(1 <= width <= 3 and 0 <= bits < 1 << width, "Selection mask")
        items = [tag for i,tag in enumerate(items) if not (bits >> i & 1)]
    return sorted(set(items).union(delta["m_addUnitTags"]))


def expanded(word):
    index, recycle = divmod(word, 1 << 18)
    return index << 22 | recycle


def height_agrees(grid, xyz, name, elevation, offsets=None):
    if elevation != (4096 if name == "HeroFaerieDragon" else 0):
        return False
    ground = height(grid, *xyz[:2])
    if offsets is not None:
        offsets[None if ground is None else xyz[2] - ground] += 1
    return ground is not None and xyz[2] == ground + elevation


def ordinary_unit_issue(r):
    return (r["_eventid"] == 27 and r["m_cmdFlags"] == 0x100108 and r["m_abil"] is None
            and r["m_unitGroup"] is None and r["m_otherUnit"] is None
            and set(r["m_data"]) == {"TargetUnit"})


def snapshot_agrees(src, pair):
    return (pair == (src["m_snapshotControlPlayerId"], src["m_snapshotUpkeepPlayerId"])
            and src["m_targetUnitFlags"] == 111 and src["m_timer"] == 0)


MOVING_BASE = (281290,"ef0909b0a582993af7298c82d591f2ea4f1f8c395c0322fa64e99159e5dcd975")
MOVING_INDEX = (443224,"ec2360b37211aa1d0776d19fc3fd513be6fdc0620bb37daad5a484fb795fae80")


def recover(old, game, states, users, parent, live, current, grid, *, elevation=0, peers=None, offsets=None,
            moving=False):
    banks, anchors, uses = defaultdict(tuple), {}, Counter()
    names, labels, selected = defaultdict(set), defaultdict(set), defaultdict(set)
    positions = defaultdict(set)
    frames = defaultdict(list)
    candidates = []
    start = previous = 0
    for i, r in enumerate(old.decode_replay_game_events(game)):
        size, remainder = divmod(r.pop("_bits"), 8)
        check(not remainder, "Alignment")
        t, k, u = r["_gameloop"], r["_eventid"], r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u] = None
        elif k == 28:
            d = r["m_delta"]
            if r["m_controlGroupId"] == 10:
                banks[u], anchors[u] = selection(banks[u], d), i
            groups = (g["m_unitLink"] for g in d["m_addSubgroups"] for _ in range(g["m_count"]))
            for word, link in zip(d["m_addUnitTags"], groups, strict=True):
                row = at(states.get(divmod(word, 1 << 18), ()), t)
                if row and row[3] and row[0] < t:
                    selected[row[1]].add(link)
        elif k in (27,105):
            if k == 27:
                uses[u, r["m_sequence"]] += 1
            snap = r["m_target"] if k == 105 else r["m_data"].get("TargetUnit")
            if snap:
                word = snap["m_tag"]
                positions[word, t].add((u, tuple(snap["m_snapshotPoint"][c] for c in "xyz")))
                if moving:
                    frames[word, t].append((i,r,game[start:start+size]))
                row = at(states.get(divmod(word, 1 << 18), ()), t)
                if row and row[3] and row[0] < t:
                    link = snap["m_snapshotUnitLink"]
                    names[link].add(row[1])
                    labels[row[1]].add(link)
                if ordinary_unit_issue(r) and i not in parent and banks[u] and len(banks[u]) == 1:
                    candidates.append((i,r,previous,game[start:start+size],banks[u][0],anchors[u]))
        previous, start = t, start + size
    check(start == len(game) and i+1 == 104257, "Source coverage")

    targets, actors, orders, ledger = Counter(), Counter(), [], []
    for i,r,before,frame,actor,anchor in candidates:
        t, u, key = r["_gameloop"], r["_userid"]["m_userId"], r["m_sequence"]
        if type(key) is not int or key <= 0 or uses[u,key] != 1 or anchor not in parent:
            continue
        bank = parent[anchor]
        if (bank["_eventid"] != 28 or bank["_userid"] != r["_userid"] or bank["m_controlGroupId"] != 10
                or bank["m_delta"]["m_addUnitTags"] != [expanded(actor)]):
            continue
        src = r["m_data"]["TargetUnit"]
        word = src["m_tag"]
        issuer = live(actor, t, users[u])
        target = live(word, t, src["m_snapshotControlPlayerId"])
        if not issuer or not target or target[0] not in current:
            continue
        name, pair = target
        link = src["m_snapshotUnitLink"]
        if (not snapshot_agrees(src, pair)
                or names[link] != {name} or labels[name] != selected[name] or selected[name] != {link}):
            continue
        xyz = tuple(src["m_snapshotPoint"][c] for c in "xyz")
        if moving:
            pair_rows = frames[word,t]
            if len(pair_rows)!=2 or pair_rows[0][0]!=i or i+1 in parent:
                continue
            j,other,raw = pair_rows[1]
            if (j!=i+1 or other["_eventid"]!=105 or other["_userid"]!=r["_userid"]
                    or other["m_sequence"] is not None):
                continue
            snapshot = other["m_target"]
            later = tuple(snapshot["m_snapshotPoint"][c] for c in "xyz")
            if (later[:2]==xyz[:2] or dict(snapshot,m_snapshotPoint=src["m_snapshotPoint"])!=src
                    or not height_agrees(grid,later,name,elevation)):
                continue
            check(encode_game_events([dict(other,_gameloop=0)],old)==raw,"Following 105 frame")
        elif {point for _,point in positions[word,t]} != {xyz}:
            continue
        if not height_agrees(grid, xyz, name, elevation, offsets):
            continue
        if any(other != u for other,_ in positions[word,t]):
            check(peers is not None, "Unexpected peer corroboration")
            peers.add(i)
        check(encode_game_events([dict(r, _gameloop=t-before)], old) == frame, "Physical 41810 frame")
        translated = dict(src, m_tag=expanded(word), m_snapshotUnitLink=current[name])
        orders.append(dict(r, m_cmdFlags=0x80108, m_vector=None, m_data={"TargetUnit":translated}))
        ledger.append([i,t,27])
        targets[name] += 1
        actors[issuer[0]] += 1
    return orders, ledger, targets, actors


def verify(expected, wire, index):
    check(wire == expected[0], "Changed order stream")
    check(index == expected[1], "Changed ordinal ledger")


def corruptions(expected, orders, ledger, protocol):
    wire, index = expected
    valid = orders[-1]
    target = ("m_data", "TargetUnit")
    paths = [("_gameloop",), ("_userid", "m_userId"), ("m_sequence",), ("m_cmdFlags",)]
    paths += [target + (key,) for key in ("m_tag", "m_snapshotUnitLink", "m_targetUnitFlags",
              "m_timer", "m_snapshotControlPlayerId", "m_snapshotUpkeepPlayerId")]
    paths += [target + ("m_snapshotPoint", c) for c in "xyz"]
    mutations = [(wire[:-1],index), (wire+b"\0",index), (wire,index[:-1]), (wire,index+b" ")]
    for path in paths:
        mutant = deepcopy(valid)
        node = mutant
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] += 1
        mutations.append((encode_game_events(orders[:-1]+[mutant], protocol), index))
    for i in range(3):
        mutated = deepcopy(ledger)
        mutated[0][i] += 1
        mutations.append((wire, json.dumps(mutated, separators=(",",":")).encode()))
    for payload in mutations:
        try:
            verify(expected, *payload)
        except ValueError:
            continue
        raise ValueError("Accepted corrupted order or index")
    return len(mutations)


def audit(source, wells, curve, intervals, observations, parent, branch, *, moving=False):
    pinned(source, 635140, SOURCE)
    pinned(wells, 2240899, WELLS)
    old, new = load_protocol(41810), target_protocol()
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc, "replay.game.events")
        tracker = list(old.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
    check(digest(game) == SOURCE_GAME_SHA256, "Game digest")
    with closing(MPQArchive(wells)) as arc:
        grid = read_member(arc, "t3SyncHeightMap")
    users = {r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"] == 9}
    states = timeline(tracker)
    predicted = independent_histories(lobby_predictions(source,41810), tracker, source_curve(curve), 19521)
    live = life_test(intervals, predicted, states, OwnerHistory(tracker))
    baseline = {}
    base,index_pin = (MOVING_BASE,MOVING_INDEX) if moving else (BASE,INDEX)
    rows = new.decode_replay_game_events(pinned(parent/"game-inputs.private.bin", *base))
    for (i,t,k),r in zip(json.loads(pinned(parent/"ordinals.private.json", *index_pin)), rows, strict=True):
        check(i not in baseline and (t,k) == (r["_gameloop"],r["_eventid"]), "Baseline ledger")
        baseline[i] = r
    check(len(baseline) == (26763 if moving else 25906), "Baseline count")
    orders, ledger, targets, actors = recover(old,game,states,users,baseline,live,links(observations),grid,moving=moving)
    check(len(orders) == (21 if moving else 151), "Coverage")
    native = [native_row(r, orders[j-1]["_gameloop"] if j else 0, new) for j,r in enumerate(orders)]
    wire = native_encode(native)
    check(encode_game_events(orders,new) == wire, "Independent encoding")
    check([f.event for f in iter_game_events(wire)] == native, "Native fields")
    index = json.dumps(ledger,separators=(",",":")).encode()
    expected = wire, index
    verify(expected, (branch/"game-inputs.private.bin").read_bytes(),
           (branch/"ordinals.private.json").read_bytes())
    return dict(orders=len(orders), actors=actors, targets=targets, baseline=len(baseline),
                corruptions_rejected=corruptions(expected, orders, ledger, new),
                wire_sha256=digest(wire), index_sha256=digest(index), wire_bytes=len(wire),
                index_bytes=len(index), source=SOURCE, map_sha256=WELLS,
                execution_verified=False, synchronization_verified=False,
                world_positions_recomputed=False, same_tick_peer_confirmations=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source","wells","curve","intervals","observations","parent","branch"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--moving",action="store_true",help="Rebuild the order/update pairs in the 26,763 parent")
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
