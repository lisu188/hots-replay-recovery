"""Score the fixed unit-update predicate on three previously unexamined Dragon Shire recordings."""

import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import followup_unit_commands_98785 as model

CASES = {
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093": 1235078,
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734": 1081143,
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa": 1351155,
}
PREDICATE_AST_311 = "0eed6e62d2550ed073e2ee9f55e8fdf8f41aedd21e855a0a6b826eaf4e6c310f"


def verify(directory):
    source = ast.parse(Path(model.__file__).read_bytes())
    functions = [
        ast.dump(node)
        for node in source.body
        if isinstance(node, ast.FunctionDef) and node.name in {"identify", "eligible", "predictions"}
    ]
    fingerprint = sha256("\n".join(functions).encode()).hexdigest()
    model.check(fingerprint == PREDICATE_AST_311, "Use the frozen predicate and Python 3.11")
    cases = [(directory / (h + ".private.StormReplay"), h, n) for h, n in CASES.items()]
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(model.score, cases))
    for row in rows:
        row.pop("held_out")
    key = "implicit/next_loop_new_instance/"
    matched = sum(r["counts"].get(key + "match", 0) for r in rows)
    wrong = sum(r["counts"].get(key + "different", 0) for r in rows)
    return {
        "build": 98785,
        "blind_dragon_controls": rows,
        "predicate_ast_python311": fingerprint,
        "matched": matched,
        "different": wrong,
        "all_three_positive": all(r["counts"].get(key + "match", 0) > 0 for r in rows),
        "prediction_passed": all(r["counts"].get(key + "match", 0) > 0 for r in rows) and wrong == 0,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    print(json.dumps(verify(cli.parse_args().directory), indent=2))
