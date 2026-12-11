"""Constrain the effect of inherited state at consecutive synchronization markers."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from struct import pack
from zlib import crc32

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST, OLD_PE
from encoders import BitPackedEncoder
from first_sync_dispatch_98785 import participants
from literal_inputs_98785 import SOURCE, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from native_resource_checksums import mod_checksum
from opening_birth_wire import target_protocol
from portable_sync_98348 import decode_sync, encode_sync
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from verify_script_sync_words import native as panel_reference
from verify_sync_history_cadence import native as history_reference


WINDOWS = (
    (0x132dcd4, 0x132ddb3, "8a131f3b0f460835d47a0b35"),  # mode-4 drain and publication
    (0x132e600, 0x132e69b, "7f1e4fd926cd09677e0aca24"),  # G+bfdd8 dispatcher
    (0x131ce10, 0x131cf7e, "bffabe46e557f24b4aafdf84"),  # prior, queue and suffix
    (0x135e9b0, 0x135eb4b, "59161a1b59d749a87eccb332"),  # count, nodes (4+1+1+4 each)
    (0x132f812, 0x132f875, "bc78f7240cbab103f342af89"),  # XOR vector digest, shift, fold
    (0xb170c0, 0xb170e3, "f46ce396ebce61b7a81191ce"),    # panel raw DWORD deserialization
    (0xb17100, 0xb17122, "a2eab8e347c8fd29ae35dc61"),    # panel DWORD serialization
)
TICKS = (64, 128, 192, 256, 320)


def shift(difference, count):
    """Linear part of processing count more equal bytes under reflected CRC-32."""
    data = bytes(count)
    return crc32(data, difference) ^ crc32(data)


def folded(value):
    return (value >> 16) ^ (value & 65535)


def columns(count, constant):
    # Start with an arbitrary difference at marker 64. Each interval can also
    # add the same 32-bit difference, independent of the inherited state.
    result = []
    for bit in range(64 if constant else 32):
        state = (1 << bit) if bit < 32 else 0
        bias = (1 << (bit-32)) if bit >= 32 else 0
        observed = 0
        for index in range(count):
            observed |= folded(state) << (16*index)
            state = shift(state, 64*60) ^ bias
        result.append(observed)
    return result


def reduce(value, basis):
    while value and value.bit_length() in basis:
        value ^= basis[value.bit_length()]
    return value


def basis(columns):
    rows = {}
    for value in columns:
        value = reduce(value, rows)
        if value:
            rows[value.bit_length()] = value
    return rows


def zero_crc_scalar():
    # Track each input bit while reducing the 32 columns of CRC32(LE32(x)).
    offset = crc32(bytes(4))
    pivots = {}
    for bit in range(32):
        x = 1 << bit
        crc = crc32(pack("<I",x)) ^ offset
        while crc and crc.bit_length() in pivots:
            dc, dx = pivots[crc.bit_length()]
            crc ^= dc
            x ^= dx
        check(crc != 0, "Single DWORD CRC map is not injective")
        pivots[crc.bit_length()] = crc, x
    crc, value = offset, 0
    while crc:
        dc, dx = pivots[crc.bit_length()]
        crc ^= dc
        value ^= dx
    check(crc32(pack("<I",value)) == 0, "Restored scalar inverse")
    return value


def verify_math():
    cases = 0
    for q in (0, 1, 2, 5, 13):
        suffix = pack("<I", q) + bytes((i*71+q) % 256 for i in range(10*q+48))
        for bit in range(32):
            previous = 0xba180730
            other = previous ^ (1 << bit)
            def sample(value):
                raw = crc32(pack("<I", value)+suffix, 0x461709be) ^ 0xffffffff
                return shift(raw ^ 0xf131619d, 4)
            check(sample(previous)^sample(other) == shift(1 << bit, 60+10*q), "Frame difference")
            cases += 1
    check(shift(shift(0xc17075, 70), 80) == shift(shift(0xc17075, 60), 90),
          "Equal total queue exposure")
    one = [len(basis(columns(n, False))) for n in range(1,6)]
    two = [len(basis(columns(n, True))) for n in range(1,6)]
    check(one[:3] == [16,30,32], "Inherited-state observation rank changed")
    panel = [crc32(pack("<I", i)) for i in range(256)]
    check(0 not in panel and len(set(panel)) == 256, "Zero panel CRC obtainable from a setter byte")
    # Canonical serialization is common to both consumers. Mod follows it with
    # four zero bytes, the frame performs a four-byte shift after the XOR.
    variants = [[], [0]*72, list(range(72)), [0xffffffff]*72]
    reference = variants[0]
    for words in variants:
        payload = bytes([len(words)])+b"".join(pack(">I", w) for w in words)
        check(shift(crc32(payload)^crc32(bytes([0])),4) ==
              mod_checksum(words)^mod_checksum(reference), "Selected-entry CRC difference")
    return dict(variable_queue_basis_checks=cases, inherited_only_ranks=one, with_constant_ranks=two,
                panel_crc_for_bool=[hex(x) for x in panel[:2]], zero_crc_setter_byte_matches=panel.count(0),
                only_raw_le32_with_zero_crc=hex(zero_crc_scalar()))


def markers(arc):
    raw = read_member(arc,"replay.sync.events")
    rows = decode_sync(raw)
    check(encode_sync(rows)==raw, "Sync member roundtrip")
    opening = rows[:len(TICKS)]
    check(tuple(r.gameloop for r in opening)==TICKS and
          all(r.event_id==2 and r.words is None for r in opening), "Marker cadence or shape")
    return [r.value_u16 for r in opening]


def recording(path):
    key = sha256(path.read_bytes()).hexdigest()
    check(EXPECTED.get(key)==path.stat().st_size, "Unknown stock control")
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = head["m_version"]
        check((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"])==(98858,)*3 and
              head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Control build")
        observed = markers(arc)
        _, lookup, observers = participants(arc,p)
        desc = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_gameDescription"]
        game = read_member(arc,"replay.game.events")
    resources = (tuple(desc["m_cacheHandles"]),desc["m_mapFileSyncChecksum"],desc["m_modFileSyncChecksum"])
    register = 0
    by_loop = {}
    kinds = Counter()
    for event, previous, frame in iter_frames(p,game):
        tick = event["_gameloop"]
        if tick > TICKS[-1]:
            break
        check(encode_physical(p,event,previous)==frame, "Physical game frame")
        kind = event["_eventid"]
        user = event["_userid"]["m_userId"]
        check(user in lookup or user in observers or user==16, "Startup user mapping incomplete")
        encoder = BitPackedEncoder(p.typeinfos)
        encoder.instance(p.game_event_types[kind][0],event)
        chunk = pack("<IBI",tick,lookup.get(user,16),crc32(encoder.getvalue()))
        register = crc32(chunk,register)
        by_loop[tick] = register ^ 0xffffffff
        kinds[kind] += 1
    # Only the varying dispatch contribution. In the native order it has
    # its own 4 bytes, followed by 4 prior-state bytes, 4 count, 48 tail and
    # 4 after the XOR with the vector. This gives a 64-byte shift at q=0.
    prior = 0
    dispatch = 0xffffffff
    residuals = []
    for tick in range(TICKS[-1]+1):
        dispatch = by_loop.get(tick,dispatch)
        prior = shift(prior,60) ^ shift(dispatch,64)
        if tick in TICKS:
            residuals.append(observed[len(residuals)] ^ folded(prior))
    return key, resources, residuals, dict(bytes=path.stat().st_size, physical_game_frames=sum(kinds.values()),
                                           event_classes=sorted(kinds), observer_count=len(observers),
                                           folded_markers=len(observed))


def main(pe, text, latest, ten, controls):
    static = history_reference(pe,text)
    panel_reference(pe,text)
    code = text.read_bytes()
    for start,end,pin in WINDOWS:
        check(sha256(code[start-0xba000:end-0xba000]).hexdigest().startswith(pin),"Instruction evidence")
    locate = fingerprints(pe,latest,OLD_PE,LATEST)
    sites = {hex(start): locate(start)[1] for start in (0x132dcd4,0x132e600,0x131ce10,0x135e9b0,0x132f812)}
    check(ten.stat().st_size==635140 and sha256(ten.read_bytes()).hexdigest()==SOURCE,"TEN source")
    with closing(MPQArchive(ten)) as arc:
        hdr = load_protocol(41810).decode_replay_header(arc.header["user_data_header"]["content"])
        check(hdr["m_version"]["m_baseBuild"] == 41810,"TEN build")
        markers(arc)
    rows = sorted(recording(p) for p in controls)
    check({key for key,*_ in rows}==set(EXPECTED) and len({r[1] for r in rows})==1,"Stock set or resources")
    # Unknown initial difference and an arbitrary constant per 64-frame interval.
    # The first four markers suffice to reach maximum rank, the fifth is held out.
    fits = {}
    for n in range(1,6):
        rows_basis = basis(columns(n,True))
        pairs = {}
        for (ka,_,a,_),(kb,_,b,_) in combinations(rows,2):
            delta = sum((x^y) << (16*i) for i,(x,y) in enumerate(zip(a[:n],b[:n])))
            pairs[ka[:12]+"_"+kb[:12]] = reduce(delta,rows_basis)==0
        fits[n] = dict(pairs=len(pairs), compatible=sum(pairs.values()), results=pairs)
    return dict(prior_pe=static["pe"], static_text=static["static_text"], current_pe=LATEST[1],
                structural_candidates=sites, marker_loops=TICKS, original_source_sha256=SOURCE,
                recovered_model=verify_math(), controls={r[0]:r[3] for r in rows}, pair_tests=fits,
                projected_ten_checksum=None)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("pe","text","latest","ten"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs=5,type=Path)
    print(json.dumps(main(**vars(cli.parse_args())),indent=2))
