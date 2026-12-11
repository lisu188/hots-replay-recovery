"""Test first-announcement handle constraints with genuine 98858 rounds and a reconstructed allocator."""
import argparse
from collections import defaultdict
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path

from dragon_announcer_default_map import DEFAULT, init_lines, script
from first_sync_dispatch_98785 import participants
from first_sync_state_98858 import NEW_INDEX
from lift_protocol_98785 import pinned
from mod_word_98858 import NEW, ROOTS, require
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from opening_sound_98858 import role_values
from opening_sound_roles import role_order
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from sound_object_registry import ObjectRegistry
from verify_announcer_allocation import verify as prior_allocation
from well_resources_98785 import WELLS


MASK = 0xffffffff
TRAIN = "07c513092d9aa28c7660bc2a4f253beb006dd2e264ce4c11891bc0152b49d35f"
PREFIX = (701,"bbbaffff41fcf56963aaa5751db3ce2ded7487495d65eaf12b672b06c5484ca5")
SOUNDLIB = "mods/heroesdata.stormmod/base.stormdata/triggerlibs/soundlib.galaxy"


def agreement(words):
    fixed = MASK
    for word in words[1:]:
        fixed &= ~(words[0]^word)
    return fixed,words[0]&fixed


def round_words(path, key):
    p = target_protocol()
    pinned(path,(NEW[key], key))
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        ver = head["m_version"]
        require((ver["m_build"],ver["m_baseBuild"],head["m_dataBuildNum"]) == (98858,)*3 and
                head["m_ngdpRootKey"]["m_data"].hex() == ROOTS[98858], "Wrong root or build")
        _,users,_ = participants(arc,p)
        game = read_member(arc,"replay.game.events")
    groups = defaultdict(list)
    first = None
    for row in p.decode_replay_game_events(game):
        if first is not None and row["_gameloop"] > first+100:
            break
        if row["_eventid"] == 46:
            if first is None:
                first = row["_gameloop"]
            groups[users[row["_userid"]["m_userId"]]].append(row["m_sound"])
    roles,strict,_,extended = role_values(groups,98858)
    require(roles and max(strict,extended) == 10,"No uniquely reconstructed batch")
    return [roles[r] for r in role_order(98858)]


def simulate(words, spare_cycles):
    """Construct an ordinary registry prehistory supporting a measured role vector under explicit assumptions."""
    split = next(i for i,w in enumerate(words) if w >> 16 == 1)
    reused = words[:split]
    virgin = [w&65535 for w in words[split:]]
    require(all(w>>16 > 1 and 3 < (w&65535) < virgin[0] for w in reused)
            and all(w>>16 == 1 for w in words[split:]) and
            virgin == list(range(virgin[0],virgin[0]+len(virgin))) and
            len({w&65535 for w in words}) == 11,"Not the observed generation-one suffix")
    reg = ObjectRegistry()
    allocations = retirements = 0
    def allocate(kind):
        nonlocal allocations
        allocations += 1
        return reg.allocate(kind)
    def retire(slot):
        nonlocal retirements
        retirements += 1
        reg.retire_slot(slot)
    def recycle(slot, count):
        for _ in range(count):
            retire(slot)
            require(allocate(11)&65535 == slot,"Scratch allocation differs")
    for slot in range(2,virgin[0]):
        require(allocate(11) == 65536+slot,"Unexpected prior registry")
    for w in reused:
        recycle(w&65535, (w>>16)-2)
    recycle(3,spare_cycles)
    for w in reversed(reused):
        retire(w&65535)
    # A previous sound retains another reference while the temporary link at slot 2 can be released.
    actual = []
    for _ in words:
        retire(2)
        require(allocate(16)&65535 == 2,"Link did not reuse scratch slot")
        actual.append(allocate(15))
    require(actual == words and all(reg.live[w&65535] == 15 for w in actual), "Model failed to reproduce batch")
    return allocations, retirements, len(reg.generations)-1


def verify(old_pe, static_text, signed, wells, soundlib, catalog, trained, source, opening, controls):
    native = prior_allocation(old_pe,static_text,soundlib,signed)
    require(sha256(wells.read_bytes()).hexdigest() == WELLS and init_lines(script(wells)).count(DEFAULT) == 1,
            "Custom map's default announcer differs")
    idx = catalog.read_bytes()
    require(sha256(idx).hexdigest() == NEW_INDEX,"Wrong current catalog inventory")
    ent, = [line.split("\t") for line in idx.decode("utf-8-sig").splitlines() if line.startswith(SOUNDLIB+"\t")]
    current_lib = soundlib.read_bytes()
    require(md5(current_lib).hexdigest() == ent[1] and len(current_lib) == int(ent[2]), "Current SoundLib differs")
    baseline = trained.read_bytes().replace(b"\r\n",b"\n")
    require(sha256(baseline).hexdigest() == TRAIN,"Wrong independent training cohort")
    history = [c["common_word"] for c in json.loads(baseline)["cases"] if c["build"] == 98348 and c["closed_ten_user_round"]]
    require(len(history)==19,"Wrong number of historical closed rounds")
    fixed,value = agreement(history)
    projected = list(target_protocol().decode_replay_game_events(pinned(opening,PREFIX)))
    require(len(projected) == 33 and projected[-1]["_gameloop"] == 65 and
            all(e["_eventid"] != 46 for e in projected), "Unexpected projected prefix")
    pinned(source,(635140,SOURCE))
    with closing(MPQArchive(source)) as arc:
        source_game = read_member(arc,"replay.game.events")
    src_ord,src_event = next((i,e) for i,e in enumerate(load_protocol(41810).decode_replay_game_events(source_game))
                             if e["_eventid"] == 46)
    require((src_ord,src_event["_gameloop"]) == (33,68),"Unexpected source sound")
    paths = {sha256(p.read_bytes()).hexdigest():p for p in controls}
    require(paths.keys() == NEW.keys(), "Wrong current holdout cohort")
    results = []
    for key,path in sorted(paths.items()):
        words = round_words(path,key)
        common = words[0]
        boundary = next(w&65535 for w in words if w>>16 == 1)
        expected = simulate(words,1)
        different_generation = [common+65536,*words[1:]]
        alternative = next(s for s in range((common&65535)-1,3,-1) if s not in {w&65535 for w in words})
        different_slot = [(common&0xffff0000) | alternative,*words[1:]]
        require(simulate(different_generation,0) == expected == simulate(different_slot,1),"Construction costs differ")
        # With the measured virgin suffix fixed, test which training-mask bits its earlier common could change.
        # Set the eight high generation bits and choose a still-available earlier slot with bit 13 set.
        wider_slot = next(s for s in range(0x2000,boundary) if s not in {w&65535 for w in words})
        wider_gen = (common>>16) | 0xff00
        broader = [wider_gen<<16 | wider_slot,*words[1:]]
        balanced = simulate(words,wider_gen-(common>>16))
        require(simulate(broader,0) == balanced,"Wider generation or slot model has unequal costs")
        varying = (common^broader[0])&fixed
        require(varying == 0xff002000,"Test did not vary all nine unbounded measured bits")
        # No absolute role suffix has been observed for TEN. Translate every ordinary slot together while
        # preserving all eleven generations, relative slots and the measured virgin-suffix structure.
        translated = [(w&0xffff0000) | ((w&65535)+0x4000) for w in words]
        simulate(translated,1)
        require((translated[0]^common)&0x8000,"High slot bit unchanged")
        results.append(dict(sha256=key,physical_role_words=words, common_generation=common>>16,
                            common_slot=common&65535, first_generation_one_slot=boundary,
                            agrees_with_98348_mask=common&fixed == value, modeled_alternative_first_words=[
                                different_generation[0],different_slot[0]],common_model_totals=dict(
                                allocations=expected[0],retirements=expected[1],highest_acquired_slot=expected[2]),
                            nine_mask_bits_counterexample=dict(first_word=broader[0],varied_mask=hex(varying),
                                balanced_allocations=balanced[0], balanced_retirements=balanced[1]),
                            translated_all_roles_first_word=translated[0]))
    return dict(training_build=98348, closed_training_rounds=len(history),training_fixed_mask=hex(fixed),
                training_fixed_value=hex(value),training_consensus_bits=fixed.bit_count(),
                model_sound_class=native["sound_class"],model_soundlink_class=native["soundlink_class"],
                tested_current_rounds=results, agreeing_current_count=sum(r["agrees_with_98348_mask"] for r in results),
                first_unresolved_source_ordinal=src_ord,first_unresolved_source_loop=src_event["_gameloop"],
                confirmed_ten_inputs_before_report=len(projected),allocator_mandated_training_mask_for_ten="0x0",
                first_ten_target_handle=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("old_pe","static_text","signed","wells","soundlib","catalog","trained","source","opening"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",nargs=6,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
