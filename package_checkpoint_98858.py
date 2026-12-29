"""Package and re-read a private 98858 reconstruction together with the original 41810 match."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE

def digest(raw):
    return sha256(raw).hexdigest()


EXTENDED_TALENT_RECEIPT = "872fce299b3fe59298a7892b3e3ed2745575a31803ae6debab3e63b01468c159"
EXTENDED_TERMINAL = "ccb25583cc44cf1c2850bc0fc52d8c8338558f4b0703db2b925cbf4a4b51f1a9"
PRIOR_TERMINAL = "e11388be575a9588886366cd64dc216bdb8f311df7c66a65b8b662e4e8c8fa0f"


DEFENDER_FIELDS = "1a275d6f92b8a961f26c3bbfb38f89d4c8f1bf2c092f8cd9bd8c537fe73a9454"


LANE_FIELDS = "8f89580463f7dc779581d90f9e1b3ebeb2042caca585ada3094d459f6a9ac6b7"
FLOOR_FIELDS = "c283405b2daecf803ff4a0f7283711cd8a344d956fb21e6435e6bd63318b147e"
ORDER_STAGES = (
    ("defender_orders",201,DEFENDER_FIELDS),
    ("lane_orders",202,LANE_FIELDS),
    ("floor_orders",125,FLOOR_FIELDS),
    ("mobile_clicks",819,FLOOR_FIELDS),
)


STAGE_KINDS = {"mobile_clicks": 39}


def validate_defender_orders(receipt, data, ledger, accounting, fields_hash):
    """Match the camp and all subsequent target branches within the complete source ledger."""
    from compose_98858 import BRANCHES
    from encoders import encode_game_events
    from opening_birth_wire import target_protocol
    from point_sessions_98785 import strip

    stages = [step for step in ORDER_STAGES if step[0] in receipt["branches"]]
    if (not stages or stages != list(ORDER_STAGES[:len(stages)]) or
            not {"tyrande_heal","talent_extension"} <= receipt["branches"].keys()):
        raise ValueError("Missing or different defender parent")
    if fields_hash != stages[-1][2]:
        raise ValueError("Missing or different target fields")
    expected = {name:[list(pair) for pair in BRANCHES[name]] for name,_,_ in stages}
    if any(receipt["branches"][name] != pins for name,pins in expected.items()):
        raise ValueError("Different projected order branch")
    known = {name for name,_,_ in ORDER_STAGES}
    wanted = {}
    seen = 0
    for i,raw in enumerate(accounting.splitlines()):
        line = json.loads(raw)
        if len(line) < 5:
            raise ValueError("Truncated input accounting")
        names = line[4] or []
        if known.intersection(names):
            if (len(names) != 1 or names[0] not in expected or line[0] != i
                    or line[3] != STAGE_KINDS.get(names[0], 27) or len(line) != 6):
                raise ValueError("Conflicting unit order attribution")
            wanted[i] = names[0],line[:4]
        seen += 1
    if seen != 104257 or len(wanted) != sum(count for _,count,_ in stages):
        raise ValueError("Incomplete unit order ledger")
    p = target_protocol()
    orders = {name:[] for name in expected}
    rows = {name:[] for name in expected}
    for entry,r in zip(json.loads(ledger),p.decode_replay_game_events(data),strict=True):
        i,t,k = entry
        if i not in wanted:
            continue
        name,source = wanted.pop(i)
        if (source != [i,r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]] or
                (t,k) != (r["_gameloop"], STAGE_KINDS.get(name, 27))):
            raise ValueError("Changed unit order binding")
        orders[name].append(strip(r))
        rows[name].append(entry)
    if wanted:
        raise ValueError("Missing projected orders")
    for name,count,_ in stages:
        wire = encode_game_events(orders[name],p)
        index = json.dumps(rows[name],separators=(",",":")).encode()
        if len(rows[name]) != count or [[len(v),digest(v)] for v in (wire,index)] != expected[name]:
            raise ValueError(f"Reconstructed {name} differs")


def validate_talent_branch(receipt, evidence, data, ledger):
    """Check all 41 selectors and both disjoint branches against the sealed TEN stream."""
    from encoders import encode_game_events
    from opening_birth_wire import target_protocol
    from point_sessions_98785 import strip

    p = target_protocol()
    pairs = [(idx,strip(row)) for idx,row in zip(json.loads(ledger),p.decode_replay_game_events(data),strict=True)
             if row["_eventid"] == 110]
    extra = set(evidence["direct"] + evidence["dependent"])
    if (len(pairs) != 41 or len(extra) != 13 or
            len({idx[0] for idx,row in pairs}) != len(pairs) or
            any(idx[1:] != [r["_gameloop"],110] for idx,r in pairs)):
        raise ValueError("Inconsistent combined selectors")
    for key, group, pins in (
        ("talents", [(i,r) for i,r in pairs if i[0] not in extra], evidence["prior_files"]),
        ("talent_extension", [(i,r) for i,r in pairs if i[0] in extra], evidence["extension"]),
        (None,pairs,evidence["files"]),
    ):
        wire = encode_game_events([r for _,r in group],p)
        index = json.dumps([i for i,_ in group],separators=(",",":")).encode()
        measured = [[len(v),digest(v)] for v in (wire,index)]
        expected = [[pins[n]["bytes"],pins[n]["sha256"]] for n in ("game-inputs.private.bin","ordinals.private.json")]
        if measured != expected or (key is not None and receipt["branches"].get(key) != expected):
            raise ValueError("Inconsistent talent branch")


def write_verified(paths,archive):
    """Seal the same bytes to an unused path or an empty in-memory stream."""
    if isinstance(archive,BytesIO) and (archive.tell() or archive.getvalue()):
        raise ValueError("Expected an empty archive stream")
    with ZipFile(archive, "x") as z:
        for name, data in sorted(paths.items()):
            info = ZipInfo(name, (2026,12,11,0,0,0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data)
    with ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(paths) or z.testzip() is not None:
            raise ValueError("Backup ZIP membership or CRC mismatch")
        for name, data in paths.items():
            if z.read(name) != data:
                raise ValueError("Backup readback differs at "+name)
    if isinstance(archive,BytesIO):
        archive.seek(0)
        data = archive.getvalue()
    else:
        data = archive.read_bytes()
    return dict(entries=len(paths), bytes=len(data), sha256=digest(data))


def seal(projection, original, message_dir, message_receipt, tracker, tracker_receipt, wells,
         setup, opening, output, talent_awards=None, talent_receipt=None, lobby_projection=None,
         dialog_projection=None, loadout_projection=None, match_objectives=None, match_scores=None,
         match_end_score=None, terminal_players=None, input_life_windows=None, unit_target_fields=None,
         sound_bindings=None, constant_slots=None, literal_cache=None):
    memory = isinstance(output,BytesIO)
    if not memory and output.exists():
        raise ValueError("Choose a fresh backup name")
    paths = {}
    def add(name, path, expected=None, *, crlf=False):
        raw = path.read_bytes()
        if crlf:
            raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if expected and digest(raw) != expected:
            raise ValueError("Unexpected checksum for "+name)
        if name in paths:
            raise ValueError("Duplicate archive name")
        paths[name] = raw
        return raw
    receipt = json.loads(add("game/receipt.json", projection/"receipt.json"))
    extended_talents = "talent_extension" in receipt["branches"]
    if extended_talents and "talents" not in receipt["branches"]:
        raise ValueError("Missing original talent branch")
    if (original.stat().st_size != 635140 or receipt["source_sha256"] != SOURCE
            or receipt["build"] != 98858 or receipt["root"] != "38e51a5494abb1b49d61d36343cf9ec3"):
        raise ValueError("Unexpected projection build or root")
    add("original/41810.StormReplay", original, receipt["source_sha256"])
    with closing(MPQArchive(original)) as archive:
        original_sync = read_member(archive, "replay.sync.events")
        original_history = read_member(archive, "replay.sync.history")
    marks = decode_sync(original_sync)
    if (digest(original_sync) != "62a68b50c8cf0c94da98403dad8cda0f92e02580ec9590b2b32815ee32f8d8ae"
            or [m.gameloop for m in marks] != list(range(64,19713,64))
            or encode_sync(marks) != original_sync or original_history != b""):
        raise ValueError("Unexpected original synchronization stream")
    paths["original/replay.sync.events"] = original_sync
    paths["original/replay.sync.history"] = original_history
    add("game/sparse-game-inputs.bin", projection/"game-inputs.private.bin", receipt["wire_sha256"])
    add("game/source-ordinals.json", projection/"ordinals.private.json", receipt["ledger_sha256"])
    add("game/all-source-inputs.jsonl", projection/"source-accounting.private.jsonl", receipt["accounting_sha256"])
    messages = json.loads(add("messages/receipt.json", message_receipt))
    if not (messages["source_sha256"] == digest(paths["original/41810.StormReplay"])
            and messages["target_build"] == 98858 and messages["target_root"] == receipt["root"]
            and messages["custom_map_sha256"] == receipt["map_sha256"] and messages["messages"] == 155):
        raise ValueError("Message receipt belongs to a different match or target")
    add("messages/replay.message.events", message_dir/"replay.message.events", messages["sha256"])
    add("messages/offsets.json", message_dir/"message-offsets.private.json", messages["private_ledger_sha256"])
    add("tracker/through-loop690.bin", tracker,
        "5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6")
    track = json.loads(add("tracker/receipt.json", tracker_receipt))
    if (any(track[k] != receipt[k] for k in ("build","root","source_sha256","map_sha256"))
            or track["conditional_records"] != 349 or track["last_loop"] != 690
            or track["conditional_sha256"] != digest(paths["tracker/through-loop690.bin"])):
        raise ValueError("Inconsistent tracker receipt")
    add("map/DragonShire-AttackableWells.s2ma", wells, receipt["map_sha256"])
    add("setup/details.bin", setup/"details.private.bin", messages["projected_details_sha256"])
    add("setup/setup-parts.json", setup/"setup-parts.private.json", messages["setup_fragments_sha256"])
    if lobby_projection is not None:
        evidence = json.loads(add("lobby/receipt.json", lobby_projection/"receipt.json"))
        if (evidence["build"] != receipt["build"] or evidence["root"] != receipt["root"] or
                evidence["original"]["sha256"] != SOURCE or evidence["map_sha256"] != receipt["map_sha256"] or
                (evidence["retained"],evidence["qualified"],evidence["layout_records"]) != (388,402,582) or
                evidence["target_complete"] is not False):
            raise ValueError("Lobby projection belongs to a different match or target")
        known_lobby = {
            "retained-attributes": ("retained-attributes.private.bin", "sparse_wire_sha256",
                                    "3612e7669ae1ce35c4c6ca5ed2853a11003342fd929481438f98b435918c99f8"),
            "qualified-attributes": ("qualified-attributes.private.bin", "qualified_sha256",
                                     "85b44c196603415e3243ad9bdb9355eb2ec9762de82e1300080564ae88be260c"),
            "layout-mask": ("layout-mask.private.bin", "known_mask_sha256",
                            "525a0dcc1ba13974bafb21a718a4c9e0cac1a4cad82b06c173189fd1493e1514"),
            "layout-values": ("layout-values.private.bin", "known_value_sha256",
                              "732270af0d1da28f5277ab5ef586358e8d0fa6b6eda8c6a179972db0068b6ada"),
        }
        for name,(filename,field,expected) in known_lobby.items():
            if evidence[field] != expected:
                raise ValueError("Lobby projection receipt changed at "+field)
            add("lobby/"+name+".bin", lobby_projection/filename, expected)
        add("lobby/source-indices.json", lobby_projection/"source-rows-and-current-indices.private.json",
            "083ce1aab1fc4ba16ebc43338ef250f5839ce93a7bbfb2c8945170b0ce2f6425")
    if dialog_projection is not None:
        dialog = json.loads(add("dialog/receipt.json", dialog_projection/"receipt.json",
                                "e65101f7f582fbe84c1c7691af15d913e43c4dba5193dfc88aa4488e51a9e070", crlf=True))
        if (dialog["source"] != SOURCE or dialog["root"] != receipt["root"] or dialog["build"] != receipt["build"] or
                receipt["missing_by_kind"].get("55", 0) != dialog["original_dialog_events"] or
                receipt["emitted_by_kind"].get("55", 0) != 0):
            raise ValueError("Dialog partial fields belong to a different match or projection")
        add("dialog/partial-fields.json", dialog_projection/"dialog-fields.private.json", dialog["partial_ledger_sha256"])
    if loadout_projection is not None:
        loadout = json.loads(add("loadout/receipt.json", loadout_projection/"receipt.json",
                                 "7e7bc0fdb0435ed9c407bdd5472c6a38b4f2900496a65d1a1d203be7bfaf8b6a"))
        if (loadout["original"] != SOURCE or loadout["map"] != receipt["map_sha256"] or
                loadout["root"] != receipt["root"] or loadout["build"] != receipt["build"]):
            raise ValueError("Loadout and game projection identities differ")
        for path,member in (("layout-mask.private.bin","lobby/layout-mask.bin"),
                            ("layout-values.private.bin","lobby/layout-values.bin"),
                            ("qualified-attributes.private.bin","lobby/qualified-attributes.bin"),
                            ("setup-parts.private.json","setup/setup-parts.json"),
                            ("loadout-choices.private.json","loadout/choices.json")):
            if member in paths:
                paths["before-loadout/"+member] = paths.pop(member)
            add(member, loadout_projection/path, loadout["files"][path]["sha256"])
        if "lobby/receipt.json" in paths:
            paths["before-loadout/lobby/receipt.json"] = paths.pop("lobby/receipt.json")
    if match_objectives is not None:
        objectives = json.loads(add("tracker/match-statistics/receipt.json", match_objectives/"receipt.json",
                                    "b77250c82c612d372da8f860214711dcb3e20d6d98e2941fb3fe7f1df1830c31"))
        if (objectives["build"],objectives["root"],objectives["original"],objectives["map"]) != (
                receipt["build"],receipt["root"],receipt["source_sha256"],receipt["map_sha256"]):
            raise ValueError("Objective statistics belong to a different match or target")
        for name,filename,key in (
                ("sparse.bin","objectives.private.bin","wire_sha256"),
                ("ordinals.json","ordinals.private.json","ordinals_sha256"),
                ("town-fields.json","town-fields.private.json","partial_towns_sha256")):
            add("tracker/match-statistics/"+name,match_objectives/filename,objectives[key])
    if match_scores is not None:
        score = json.loads(add("tracker/partial-score-values.json", match_scores,
                               "7e28e91533146cd86588d5f1e1c895692f5437f1c99187d7f9cc7c73ac259333"))
        if (score["build"],score["root"],score["original"],score["map"]) != (
                receipt["build"],receipt["root"],receipt["source_sha256"],receipt["map_sha256"]):
            raise ValueError("Score values belong to a different match or target")
    if match_end_score is not None:
        dispatch = json.loads(add("tracker/terminal-score-dispatch.json", match_end_score,
                                  "071506664509ed4907b682964fd3aecdbecb3d00dbce7805046001bf42afc719"))
        if (dispatch["original"], dispatch["root"], dispatch["build"]) != (
                receipt["source_sha256"], receipt["root"], receipt["build"]):
            raise ValueError("Terminal score timing belongs to a different match or target")
    if terminal_players is not None:
        terminal = json.loads(add("tracker/terminal/receipt.json", terminal_players/"receipt.json",
                                  EXTENDED_TERMINAL if extended_talents else PRIOR_TERMINAL))
        if (terminal["original"],terminal["root"],terminal["build"]) != (
                receipt["source_sha256"],receipt["root"],receipt["build"]):
            raise ValueError("Terminal player statistics belong to a different match or target")
        for file, member in (("terminal.private.bin","sparse.bin"), ("wire-index.private.json","wire-index.json"),
                             ("partial-talents.private.json","partial-talents.json"),
                             ("time-spent-dead-score.private.json","time-spent-dead-score.json")):
            add("tracker/terminal/"+member,terminal_players/file,terminal["files"][file]["sha256"])
    if input_life_windows is not None:
        from input_revive_windows_98858 import inspect as verify_windows
        with TemporaryDirectory(dir=projection.parent if memory else output.parent) as tmp:
            rebuilt=Path(tmp)/"verified"
            life=verify_windows(original,input_life_windows/"intervals.private.json",projection,rebuilt)
            for file,member in (("affected.private.jsonl","affected.jsonl"), ("intervals.private.json","intervals.json"),
                                ("receipt.json","receipt.json")):
                add("game/hero-revival/"+member,input_life_windows/file,digest((rebuilt/file).read_bytes()))
    if unit_target_fields is not None:
        from heroprotocol.decoders import BitPackedDecoder
        from opening_birth_wire import target_protocol
        raw_fields = add("game/unit-targets/receipt.json", unit_target_fields/"report.json")
        if digest(raw_fields) not in {
                *(stage[2] for stage in ORDER_STAGES),
                "62ccc5d6e5f9b9c7d7171515bc7db691f7ffb253825e9fbe532b9a052f6cdd96",
                "d6b2fc41ff856c1439ad900d6e79771ce618711909e3e74cc85c96b401462bad",
                "d477163ac1974d96f04950cd73dded113e5255a699f4c2d3d9491664af6d362c",
                "425b605c3b2d43a85c52cb13159079696493e7ad10bb6c020ad80b54257bbcde",
                "52bd3446e0e907dc17d2cf108ebe1785315ff23cf7b13d7df64451d9b2fb1e5c"}:
            raise ValueError("Unrecognized detached unit-target receipt")
        field_report = json.loads(raw_fields)
        if (field_report["source"],field_report["build"],field_report["root"]) != (
                receipt["source_sha256"],receipt["build"],receipt["root"]):
            raise ValueError("Detached targets belong to a different match or build")
        encoded = add("game/unit-targets/fields.bin",unit_target_fields/"unit-targets.private.bin",field_report["wire_sha256"])
        targets = add("game/unit-targets/source-index.jsonl",unit_target_fields/"unit-targets.private.jsonl",field_report["index_sha256"])
        fields = {r["ordinal"]:r for r in map(json.loads,targets.splitlines())}
        p = target_protocol()
        outer,_ = p.game_event_types[105]
        child, = [c for name,c,_ in p.typeinfos[outer][1][0] if name=="m_target"]
        conflicts = set(field_report.get("prior_position_conflicts", ()))
        if not conflicts.issubset(fields):
            raise ValueError("Missing excluded target")
        complete_with_field = 0
        for (i,t,k),row in zip(json.loads(paths["game/source-ordinals.json"]),
                               p.decode_replay_game_events(paths["game/sparse-game-inputs.bin"]),strict=True):
            if i in conflicts:
                raise ValueError("Complete input uses a conflicting snapshot")
            if i in fields:
                loc = fields[i]
                start = loc["offset"]
                decoder = BitPackedDecoder(encoded[start:start+(loc["bits"]+7)//8],p.typeinfos)
                if (k,t)!=(105,loc["loop"]) or row["m_target"]!=decoder.instance(child) or decoder.used_bits()!=loc["bits"]:
                    raise ValueError("Complete event and detached target disagree")
                complete_with_field += 1
    if any(name in receipt["branches"] for name,_,_ in ORDER_STAGES):
        validate_defender_orders(receipt,paths["game/sparse-game-inputs.bin"],paths["game/source-ordinals.json"],
                                 paths["game/all-source-inputs.jsonl"],digest(paths.get("game/unit-targets/receipt.json",b"")))
    elif digest(paths.get("game/unit-targets/receipt.json",b"")) in {stage[2] for stage in ORDER_STAGES}:
        raise ValueError("Detached fields require the matching orders")
    if "talents" in receipt["branches"]:
        if talent_awards is None or talent_receipt is None:
            raise ValueError("Provide the award stream and receipt for the selected talents")
        add("tracker/sparse-talent-awards.bin", talent_awards,
            "22e80d88f779576eebee3aaf2c7b26b9188ea85c0907501a1dc38ca744e8de47" if extended_talents else
            "7a60fb1b59297d12d393a71e66b56598937b085d996172bd8da7141d0bdd3d42")
        evidence = json.loads(add("tracker/talent-receipt.json", talent_receipt,
                                  EXTENDED_TALENT_RECEIPT if extended_talents else None))
        if extended_talents:
            validate_talent_branch(receipt,evidence,paths["game/sparse-game-inputs.bin"],paths["game/source-ordinals.json"])
        base_files = evidence["prior_files"] if extended_talents else evidence["files"]
        if not (evidence["target_build"] == 98858 and evidence["map_sha256"] == receipt["map_sha256"]
                and base_files["game-inputs.private.bin"]["sha256"] == receipt["branches"]["talents"][0][1]
                and evidence["files"]["talent-awards.sparse.private.bin"]["sha256"] ==
                    digest(paths["tracker/sparse-talent-awards.bin"])):
            raise ValueError("Inconsistent talent-award receipt")
    for name in ("64","65"):
        stem = "TEN.game-through-loop"+name+".private.bin"
        add("game/through-loop"+name+".bin", opening/stem,
            {"64":"438cba8bf1d5ab43c2486f7858e300125fc1a2008902976be4bdbef29f2a390a",
             "65":"bbbaffff41fcf56963aaa5751db3ce2ded7487495d65eaf12b672b06c5484ca5"}[name])
    if sound_bindings is not None:
        from audit_sound_bindings_98858 import reconstruct, serialized
        sound_info = json.loads(add("game/sound-roles/receipt.json",sound_bindings/"receipt.json",
                                    "27b985dc47ec196a6cfcdd56e9b5da82c4418dcd0b7b64c3837c47297db669e0"))
        sound_rows = add("game/sound-roles/source-index.jsonl",sound_bindings/"source-sound-bindings.private.jsonl",
                         sound_info["ledger_sha256"])
        if (loadout_projection is None or digest(paths["loadout/choices.json"])!=sound_info["choices"] or
                sound_info["source"]!=receipt["source_sha256"] or sound_info["build"]!=receipt["build"] or
                serialized(reconstruct(original))!=sound_rows):
            raise ValueError("Source sound reports or projected announcer choices differ")
        identities = {r[0]:r[1:3] for r in map(json.loads,sound_rows.splitlines())}
        accounted = {r[0]:r[1:3] for r in map(json.loads,paths["game/all-source-inputs.jsonl"].splitlines())
                     if r[3]==46 and r[4] is None}
        if (identities!=accounted or len(identities)!=sound_info["source_reports"] or
                any(kind==46 for _,_,kind in json.loads(paths["game/source-ordinals.json"]))):
            raise ValueError("Symbolic sound data cannot substitute for projected event 46")
    if constant_slots is not None:
        from galaxy_constant_slots_98858 import first_sound
        data = add("game/sound-roles/constant-slots.json",constant_slots,
                   "4e7f80d8b544eefd24fc61b40b91f3a215cd679f595403a85c32a7aaa4852a1b",crlf=True)
        proof = json.loads(data)
        if (sound_bindings is None or proof["latest"]!=receipt["build"]
                or proof["first_report"]!=first_sound(original) or proof["ten_sound_word"] is not None):
            raise ValueError("Constant-slot evidence requires the original unsolved sound report")
    if literal_cache is not None:
        cache = json.loads(add("game/sound-roles/literal-cache.json", literal_cache,
                           "8b9bbab8de9a5e1c285efcda493fce5168b2ed556fc5fe3298110883ca5fcb74",crlf=True))
        if (constant_slots is None or cache["target"]!=receipt["build"]
                or cache["parent_base"]!=proof["model"]["conditional_live"]
                or cache["hook_order"]!=proof["direct_registrations"]["ordered_sha256"]
                or cache["first_report"]!=proof["first_report"] or cache["target_sound_word"] is not None):
            raise ValueError("Literal hypotheses require the matching unsolved sound and constant evidence")
    manifest = dict(build=receipt["build"], root=receipt["root"], original_sha256=receipt["source_sha256"],
                    projected_game_inputs=receipt["projected"], missing_game_inputs=receipt["missing"],
                    source_game_inputs=receipt["source_inputs"], first_gap=receipt["first_gap"],
                    messages=155, conditional_tracker_rows=349, source_sync_records_preserved=len(marks),
                    complete_sync_records=0,
                    mod_word_verified=False, native_playback_verified=False,
                    files={n:{"bytes":len(v),"sha256":digest(v)} for n,v in sorted(paths.items())})
    if lobby_projection is not None:
        manifest["lobby_attributes"] = dict(qualified=402, original_retained=388, layout_records=582,
                                             target_fields_unresolved=180, complete=False)
    if dialog_projection is not None:
        manifest["dialog_fields"] = dict(original_frames=dialog["original_dialog_events"],
                                         structural_bits=dialog["known_bits"], unknown_bits=dialog["unknown_bits"],
                                         recovered_events=dialog["full_input_events"])
    if loadout_projection is not None:
        manifest["lobby_attributes"] = dict(qualified=loadout["qualified_attributes"],original_retained=388,
                                             layout_records=582,target_fields_unresolved=loadout["unresolved_attributes"],
                                             complete=False, receipt="loadout/receipt.json")
        manifest["setup_loadout"] = dict(qualified_fields=loadout["qualified_loadout_rows"],
                                         bytes=loadout["setup_bytes"], mod_word_verified=False)
    if match_objectives is not None:
        manifest["sparse_objective_statistics"] = dict(conditional_records=objectives["records"],
                                                      partial_town_deaths=objectives["partial_towns"],
                                                      extends_continuous_prefix=False)
    if match_scores is not None:
        manifest["score_values"] = dict(conditional_cells=score["source"]["conditional_fields"],
                                        complete_score_frames=score["complete_score_frames"])
    if match_end_score is not None:
        manifest["terminal_score_dispatch"] = dict(
            conditional_loop=dispatch["conditional_terminal_dispatch_loop"],
            qualified_sample_time=dispatch["qualified_target_sample_time"],
            complete_frames=dispatch["complete_target_score_frames"])
    if terminal_players is not None:
        manifest["terminal_players"] = dict(conditional_records=terminal["tracker_records"],
                                            conditional_score_cells=terminal["score_cells"],
                                            complete_batch=terminal["complete_terminal_batch"])
    if input_life_windows is not None:
        manifest["hero_revival_windows"] = dict(represented_inputs=life["represented_unique"],
                                                all_affected_inputs=life["source_unique"],
                                                target_execution_verified=False)
    if unit_target_fields is not None:
        manifest["unit_target_fields"] = dict(fields=len(fields), part_of_complete_input=complete_with_field,
                                              outside_projected_inputs=len(fields)-complete_with_field,
                                              complete_inputs_added=0)
    if sound_bindings is not None:
        manifest["sound_roles"] = dict(source_reports=sound_info["source_reports"],
            recognized=sound_info["bound_occurrences"],unbound=sound_info["categories"]["no_role"],
            conditional_permutation=sound_info["categories"]["two_cycle_candidate"],
            target_handle_values=0,complete_inputs_added=0,target_timing_verified=False)
    if constant_slots is not None:
        manifest["sound_roles"]["constant_slots"] = proof["model"]
    if literal_cache is not None:
        manifest["sound_roles"]["literal_cache_hypotheses"] = cache["hypotheses"]
    paths["manifest.json"] = (json.dumps(manifest, indent=2)+"\n").encode()
    if memory:
        return write_verified(paths,output)
    with TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp)/"checkpoint.zip"
        result = write_verified(paths,archive)
        archive.rename(output)
    return result


if __name__ == "__main__":
    cli = ArgumentParser()
    for argument in ("projection", "original", "message_dir", "message_receipt", "tracker", "tracker_receipt",
                     "wells", "setup", "opening", "output"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--talent-awards", type=Path)
    cli.add_argument("--talent-receipt", type=Path)
    cli.add_argument("--lobby-projection", type=Path, help="Partial lobby selections, indices and known-bit masks")
    cli.add_argument("--dialog-projection", type=Path, help="Known wire fields of historical dialog reports")
    cli.add_argument("--loadout-projection", type=Path, help="Qualified starting equipment and updated setup template")
    cli.add_argument("--match-objectives", type=Path, help="Sparse statistics on the original match timeline")
    cli.add_argument("--match-scores", type=Path, help="Partial end-of-match score values")
    cli.add_argument("--match-end-score", type=Path, help="Terminal score timing conditional on the original core death")
    cli.add_argument("--terminal-players", type=Path, help="Terminal death and talent digests on the original match timeline")
    cli.add_argument("--input-life-windows", type=Path, help="Input ordinals affected by changed normal revival timing")
    cli.add_argument("--unit-target-fields",type=Path,help="Detached unit-update targets bound to original ordinals")
    cli.add_argument("--sound-bindings",type=Path,help="Symbolic sound reports with no projected handles")
    cli.add_argument("--constant-slots",type=Path,help="Conditional count of script objects without a target sound word")
    cli.add_argument("--literal-cache",type=Path,help="Conditional literal models without a target sound word")
    print(json.dumps(seal(**vars(cli.parse_args()))))
