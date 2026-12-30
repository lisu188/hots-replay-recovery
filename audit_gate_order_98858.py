"""Audit one retained unseen target and the recorder's separately derived release."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from audit_recorder_form_98858 import audit as check_recorder
from audit_sparse_extension_98858 import read_checked
from encoders import encode_game_events
from gate_order_inputs_98858 import BRANCH, CONTROLS
from literal_inputs_98785 import check, pinned
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from recorder_form_98858 import DERIVED, PROJECTIONS, RULES, STATUS, STREAM, TRACE
from sparse_extension_98858 import baseline

PREVIOUS = (15508552, "992906a4f388523746f4f68d24b966280dbb021f6a9344f4f3e33974696a2c97")


def validate(source, new, mapping):
    """Walk back from the press, independent of stored_targets and commands."""
    event = source[3653]
    who = event["_userid"]
    response = [i for i in range(3653) if source[i]["_userid"] == who and
                source[i]["_eventid"] in (25, 27, 28, 29, 101, 102, 103, 104, 105)]
    check(response[-3:] == [3634, 3635, 3649] and
          (event["_gameloop"], event["m_state"], event["m_sequence"]) == (798, 2, 28), "Wrong press")
    previous, first, close = [source[i] for i in response[-3:]]
    check((previous["_eventid"], previous["m_sequence"], first["m_state"], first["m_sequence"],
           close["m_state"], close["m_sequence"]) == (105, 27, 2, 27, 0, None), "Not a repeat")
    original = previous["m_target"]
    check((original["m_targetUnitFlags"], original["m_tag"], original["m_snapshotUnitLink"]) == (175, 0, 499),
          "Not the unseen object")
    template = source[next(i for i in reversed(response) if source[i]["_eventid"] == 27)]
    check(template["m_cmdFlags"] == 0x100108 and template["m_abil"] is None, "Not an ordinary order")
    operand = dict(original, m_snapshotUnitLink=264)
    issue = dict(template, _gameloop=798, m_cmdFlags=0x80108, m_data=dict(TargetUnit=operand),
                 m_sequence=28, m_vector=None)
    check(mapping[3634] == mapping[3635] and new[mapping[3634]] == dict(issue, _gameloop=795, m_sequence=27)
          and new[mapping[3653]] == issue, "Altered hidden target")
    return issue


def recorder_image(data):
    with ZipFile(BytesIO(data)) as z:
        wire, mapping = z.read(STREAM), json.loads(z.read(TRACE))
        ledger = json.loads(z.read(DERIVED))["rows"]
        status = json.loads(z.read(STATUS))
        labels = [status["names"][n] for n in status["rows"]]
    return wire, list(target_protocol().decode_replay_game_events(wire)), mapping, labels, ledger


def inverse(previous, current, expected):
    before, _, was, labels, derivations = recorder_image(previous)
    wire, rows, mapping, now, added = recorder_image(current)
    a, b = mapping[3653], mapping[3658]+1
    check(a < b and was[3653] is None and labels[3653] == "target_omitted" and now[3653] == "order",
          "Different ordinal")
    order, stop = [{k: v for k, v in rows[i].items() if k != "_bits"} for i in (a, b)]
    check(order == expected and stop == dict(_event="NNet.Game.SCommandManagerStateEvent", _eventid=103,
          _gameloop=799, _userid=expected["_userid"], m_sequence=28, m_state=0), "Unexpected release")
    check([b, 3653, 3658, "displaced_command"] in added and len(added) == len(derivations)+1, "Release origin")
    def undo(i):
        if i is None:
            return None
        check(i not in (a, b), "Shared new destination")
        return i-(i > a)-(i > b)
    check([[undo(j), *origin] for j, *origin in added if j != b] == derivations, "Moved another release")
    check(all((now[i], undo(dest)) == (labels[i], was[i]) for i, dest in enumerate(mapping) if i != 3653),
          "Other mapping changed")
    old_rows = [e for j, e in enumerate(rows) if j not in (a, b)]
    check(encode_game_events(old_rows, target_protocol()) == before, "Other physical changes")
    return dict(order_loop=798, release_loop=799, source_ordinal=3653, displacement_ordinal=3658,
                input_rows_restored=len(old_rows), recorder_bytes_restored=len(before), new_recorder_bytes=len(wire))


def audit(source, old_projection, new_projection, old_recorder, new_recorder, observations):
    prior = baseline(source, old_projection, PROJECTIONS[101922])
    data = pinned(new_projection, *PROJECTIONS[101923])
    delta = read_checked(data, prior, BRANCH)
    check(delta["changes"] == [[3653, "target_omitted", "order"]] and set(delta["extra"]) == {3653} and
          not delta["pairs"] and delta["report"]["evidence"]["controls"] == CONTROLS[1], "Different changes")
    expected = validate(prior["source"], delta["rows"], delta["mapping"])
    result = check_recorder(source, new_projection, new_recorder, observations/RULES)
    undo = inverse(pinned(old_recorder, *PREVIOUS), new_recorder.read_bytes(), expected)
    return dict(archive=record(data), compared_sparse=delta["native_frames"], restored_bytes=delta["restored_bytes"],
                recorder=result, inverse=undo, hidden_tag_preserved=True, observed_gate_hit=False,
                retained_original_sync=308, target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "old_projection", "new_projection", "old_recorder", "new_recorder", "observations"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
