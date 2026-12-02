"""Rebuild TEN's complete message.events member and verify it against physical 98785 controls."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from encoders import encode_message_events
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from portable_sync_98348 import _Writer
from predict_camp_captures import MAP, SOURCE
from project_custom_details_98785 import PROFILES, R8, cache_file, check, protocol
from project_resource_setup_98785 import CONTROLS, DETAILS


COCKTAIL = "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2"
MEMBER = "39cf78b40e26cdbdfa593e47f2030c150b825299df6da07edb1829dc0a68d627"
STOCK_DRAGON = "f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"
SLOT_FIELDS = ("m_userId", "m_teamId", "m_control", "m_observe", "m_workingSetSlotId")
GEOMETRY = {
    "MapInfo": "ce391782dbafe292da064b6c33963f43e99d479551d14a67bf1a4ade12953d1b",
    "t3SyncHeightMap": "1e40648f6489f131dfac23717ae530fa32ca6858975e401c9f480df28b166c5f",
    "t3Terrain.xml": "eb0fb8d43763d0bf04688f036d746c4130046e2aa77172ef6f770f141f9f263a",
}


def direct_frame(row, delta):
    """Encode the three TEN event layouts using only a bit writer; no schema dispatch."""
    w = _Writer()
    widths = (6, 14, 22, 32)
    variant = next(i for i, width in enumerate(widths) if 0 <= delta < (1 << width))
    w.bits(variant, 2)
    w.bits(delta, widths[variant])
    w.bits(row["_userid"]["m_userId"], 5)
    kind = row["_eventid"]
    w.bits(kind, 4)
    if kind in (0, 1):
        w.bits(row["m_recipient"], 3)
    if kind == 0:
        message = row["m_string"]
        w.bits(len(message), 11)
        w.bits(0, -w.position % 8)
        for value in message:
            w.bits(value, 8)
    elif kind == 1:
        for axis in ("x", "y"):
            w.bits(row["m_point"][axis] + 2**31, 32)
    elif kind == 2:
        w.bits(row["m_progress"] + 2**31, 32)
    else:
        raise ValueError("Unsupported direct message family")
    w.bits(0, -w.position % 8)
    return bytes(w.raw)


def read_case(path, fingerprint, size, build):
    check(path.stat().st_size == size and sha256(path.read_bytes()).hexdigest() == fingerprint, "Unexpected replay")
    p = protocol(build)
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (build,)*3
              and header["m_ngdpRootKey"]["m_data"].hex() == PROFILES[build][3], "Wrong build or data root")
        raw = read_member(arc, "replay.message.events")
        details = p.decode_replay_details(read_member(arc, "replay.details"))
        lobby = p.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]
    check(details["m_cacheHandles"] == lobby["m_gameDescription"]["m_cacheHandles"], "Map lists disagree")
    rows = list(p.decode_replay_message_events(raw))
    check(encode_message_events(rows, p) == raw, "Complete message encoding differs")
    offset = previous = 0
    counts = Counter()
    for row in rows:
        length, remainder = divmod(row["_bits"], 8)
        tick = row["_gameloop"]
        check(length and not remainder and tick >= previous and offset+length <= len(raw), "Invalid message frame")
        kind = row["_eventid"]
        if kind in (0, 1, 2):
            check(direct_frame(row, tick-previous) == raw[offset:offset+length], "Direct encoding differs")
        counts[kind] += 1
        offset += length
        previous = tick
    check(offset == len(raw), "Unconsumed message data")
    slots = [tuple(s[k] for k in SLOT_FIELDS) for s in lobby["m_lobbyState"]["m_slots"]]
    return raw, rows, counts, details, slots


def validate_pings(rows, width, height):
    points = [r["m_point"] for r in rows if r["_eventid"] == 1]
    check(all(set(pt) == {"x", "y"} and 0 <= pt["x"] <= width*4096 and 0 <= pt["y"] <= height*4096
              for pt in points), "Ping lies outside the map's XY bounds")
    return len(points)


def generate(source, r8, projected_details, candidate, cache, replays, output=None):
    a = read_case(source, SOURCE, PROFILES[41810][2], 41810)
    b = read_case(r8, R8, PROFILES[98285][2], 98285)
    target = protocol(98785)
    raw, rows, counts, old_details, slots = a
    check((len(raw), sha256(raw).hexdigest()) == (1485, MEMBER) and counts == {0:15, 1:49, 2:91}
          and (raw, rows) == b[:2], "Original and R8 message members differ")
    wire = encode_message_events(rows, target)
    check(wire == raw and list(target.decode_replay_message_events(wire)) == rows, "Target fields or frames differ")
    details_raw = projected_details.read_bytes()
    check(len(details_raw)==1165 and sha256(details_raw).hexdigest()==DETAILS[COCKTAIL], "Wrong projected details")
    custom_details = target.decode_replay_details(details_raw)
    players = old_details["m_playerList"]
    check(players == b[3]["m_playerList"] == custom_details["m_playerList"] and slots == b[4] and
          len(slots) == 16 and len(players) == 10, "TEN roster or lobby slot alignment differs")
    humans = {uid:(team,control,observe,working) for uid,team,control,observe,working in slots if uid is not None}
    check(len(humans) == 10 and all(s[1:3]==(2,0) for s in humans.values()) and set(humans.values()) == {
        tuple(r[k] for k in SLOT_FIELDS[1:]) for r in players} and
          all(r["_userid"]["m_userId"] in humans for r in rows), "Unbound message sender or roster slot")
    old_handle = old_details["m_cacheHandles"][-1]
    check(old_handle == b"s2ma\0\0EU"+bytes.fromhex(MAP) and
          custom_details["m_cacheHandles"][-1] == old_handle[:8]+bytes.fromhex(COCKTAIL) and
          candidate.stat().st_size == 2208125 and sha256(candidate.read_bytes()).hexdigest()==COCKTAIL, "Wrong map")
    original = cache_file(cache, old_handle)
    with closing(MPQArchive(original)) as aa, closing(MPQArchive(candidate)) as bb:
        for key, expected in GEOMETRY.items():
            member = read_member(aa, key)
            check(sha256(member).hexdigest()==expected and member==read_member(bb,key), "Map geometry changed")
            if key=="MapInfo":
                width, height = unpack_from("<II", member, 16)
    check((width,height)==(248,208) and validate_pings(rows,width,height)==49, "TEN ping geometry differs")
    identities = set()
    totals = Counter()
    native_bytes = dragon_pings = 0
    for path in replays:
        h = sha256(path.read_bytes()).hexdigest()
        check(h in CONTROLS and h not in identities, "Unexpected or repeated control")
        identities.add(h)
        control, events, by_type, details, _ = read_case(path,h,CONTROLS[h],98785)
        totals.update(by_type)
        native_bytes += len(control)
        if details["m_cacheHandles"][-1][8:].hex() == STOCK_DRAGON:
            dragon_pings += validate_pings(events,width,height)
    check(identities==set(CONTROLS) and all(totals[i]>0 for i in counts) and dragon_pings==132,
          "Incomplete 98785 reference cohort")
    if output is not None:
        with output.open("xb") as file:
            file.write(wire)
    return dict(member="replay.message.events", source=SOURCE, source_build=41810, r8=R8, r8_build=98285,
                target_build=98785, target_root=PROFILES[98785][3], source_schema_sha256=PROFILES[41810][1],
                target_schema_sha256=PROFILES[98785][1], map_sha256=COCKTAIL, projected_details_sha256=DETAILS[COCKTAIL],
                messages=len(rows), bytes=len(wire), sha256=MEMBER, loading=counts[2], map_pings=counts[1], chat=counts[0],
                player_announcement_frames=counts[5], matched_detail_players=len(players), matched_setup_slots=len(slots),
                bound_message_senders=len({r["_userid"]["m_userId"] for r in rows}), map_geometry_sha256=GEOMETRY,
                width=width,height=height, controls=sorted(identities), control_bytes=native_bytes,
                control_messages=sum(totals.values()), control_counts=dict(sorted(totals.items())),
                independent_control_frames=sum(totals[i] for i in (0,1,2)), stock_dragon_pings_in_bounds=dragon_pings,
                target_member_byte_equal_source=True, complete_message_member=True, game_playback_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","r8","projected_details","candidate","cache"):
        cli.add_argument(name,type=Path)
    cli.add_argument("replays",nargs=8,type=Path)
    cli.add_argument("--output",type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
