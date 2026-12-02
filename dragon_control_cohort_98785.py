"""Compare the first wave and first sound across four independently recorded current Dragon Shire matches."""
import argparse
from contextlib import closing
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from blast_wave_98785 import minimum_batches, replay_plan
from first_wave_98785 import analyze_recording
from literal_inputs_98785 import DRAGON, DRAGON_PACKAGE, ROOT_KEY, check
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE


CASES = {
    DRAGON: (1454835, 27750),
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093": (1235078, 27769),
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734": (1081143, 27799),
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa": (1351155, 27808),
}


def compare(source, files):
    observed = {}
    inspect = import_module("research.sound-round-98785.sound_round_98785").inspect
    _, ten_sounds, _ = inspect(source, SOURCE, None, True)
    ten_wave, _, _, _ = analyze_recording(source, SOURCE, 41810)
    for path in files:
        identity = sha256(path.read_bytes()).hexdigest()
        check(identity in CASES and identity not in observed, "Unexpected or duplicate replay")
        length, match = CASES[identity]
        check(path.stat().st_size == length, "Different physical replay length")
        sound, descriptors, _ = inspect(path, identity, length)
        wave, deaths, before, info = analyze_recording(path, identity, 98785)
        with closing(MPQArchive(path)) as arc:
            p = target_protocol()
            handles = p.decode_replay_details(arc.read_file("replay.details"))["m_cacheHandles"]
            state = p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]
            desc = state["m_gameDescription"]
        check(handles[-1][8:].hex() == DRAGON_PACKAGE and desc["m_cacheHandles"] == handles,
              "Unexpected map or setup dependency order")
        slots = {s for s,g in deaths}
        check(len(slots) == 54 and [s for s,g in before if s in slots] == sorted(slots),
              "Opening gate blocker slots differ")
        reuse = [s for _,delay,sig,(s,g) in wave if s in slots and g == 2]
        batches = minimum_batches(reuse)
        replay_plan(reuse,batches)
        row = dict(bytes=length, match="https://heroeslounge.gg/match/view/"+str(match),
                   dependency_bytes_sha256=sha256(b"".join(handles)).hexdigest(), dependency_count=len(handles),
                   map_word=desc["m_mapFileSyncChecksum"], mod_word=desc["m_modFileSyncChecksum"],
                   first_sound=sound["first"]["word"], first_sound_loop=sound["first"]["loop"],
                   all_ten_report_common_first_sound=sound["first_word_agrees_for_ten_players"],
                   physical_sound_reports=sound["sound_events_through_1024"],
                   opening_sound_descriptors_equal_ten=descriptors == ten_sounds,
                   wave_loop=info["wave_start"], first_six=info["first_six_tags"],
                   visible_high_water=info["previous_visible_high_water"],
                   first_six_are_next_clean=info["first_six_next_clean_tags"],
                   wave_records=len(wave), generation_two_blocker_reuses=len(reuse),
                   minimum_interleaved_descending_batches=len(batches))
        observed[identity] = (row,wave)
    check(set(observed) == set(CASES), "Need all four controls")
    waves = [data for _,data in observed.values()]
    def counts(project):
        return [len({project(row) for row in group}) for group in zip(*waves,strict=True)]
    shapes = counts(lambda r: (r[1], r[2]))
    tags = counts(lambda r: r[3])
    return dict(build=98785, root=ROOT_KEY, stock_map=DRAGON_PACKAGE,
                controls={k:r for k,(r,_) in sorted(observed.items())},
                fixed_stock_shape_positions=shapes.count(1), fixed_stock_tag_positions=tags.count(1),
                distinct_tags_by_wave_position=tags,
                stock_shape_positions_equal_ten=sum(all((w[i][1],w[i][2]) == (old[1],old[2]) for w in waves)
                                                   for i,old in enumerate(ten_wave)),
                verified_target_first_footman=None, verified_target_sound=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("controls",nargs=4,type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.source,args.controls),indent=2))
