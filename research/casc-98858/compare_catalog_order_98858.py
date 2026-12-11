"""Compare direct catalog declarations in every XML file changed between 98785 and 98858."""

import argparse
from collections import Counter
from hashlib import md5, sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from tact_restore import decode_blte, encoding_lookup, require

ENCODING = ("1c3cabe499dab78ce16280a427fc5743", "822af1bf28969cde07a18fbc3af5ba5e", 92622371)
DELTA = "3e97a58372866559350396bd00b40902e4a83c06e05be4d052d8cad76e91ef71"


def stored(directory, indices, key, expected, limit):
    """Validate all 16 key bytes and BLTE hashes after a nine-byte local index lookup."""
    ekey = bytes.fromhex(key)
    locators = set()
    for data in indices:
        start = 0
        while (pos := data.find(ekey[:9], start)) != -1:
            row = data[pos:pos+18]
            start = pos + 1
            if len(row) == 18:
                locators.add((int.from_bytes(row[9:14], "big"), int.from_bytes(row[14:], "little")))
    for loc, size in sorted(locators):
        if not 30 < size <= limit + 30:
            continue
        archive, offset = divmod(loc, 1 << 30)
        path = directory / f"data.{archive:03d}"
        if not path.is_file() or offset + size > path.stat().st_size:
            continue
        with path.open("rb") as fp:
            fp.seek(offset)
            header = fp.read(30)
            # Local headers may preserve only the nine-byte key. decode_blte then
            # authenticates the complete EKey against the BLTE object itself.
            if header[:16] not in (ekey[::-1], bytes(7) + ekey[:9][::-1]) or int.from_bytes(header[16:20], "little") != size:
                continue
            raw, _ = decode_blte(fp.read(size - 30), key, expected)
            require(len(raw) == expected, "Wrong decoded length")
            return raw
    raise ValueError(f"No physical record found for EKey {key}")


def entries(root, families):
    return [(e.tag, e.get("id"), e.get("parent"), e.get("default")) for e in root
            if e.tag.startswith(families)]


def tree_value(element):
    return (element.tag, sorted(element.attrib.items()), (element.text or "").strip(),
            [tree_value(child) for child in element])


def command_fields(entry):
    """Keep ordered tag, subscript and values on command/ability and UI button subtrees."""
    def selected(element):
        return (any(word in element.tag.lower() for word in ("cmd", "command", "abil", "button", "cardlayout"))
                or element.tag == "InfoArray" or any("cmd" in key.lower() for key in element.attrib))

    def visit(element):
        if selected(element):
            return [tree_value(element)]
        return [(element.tag, sorted(element.attrib.items()), descendants)
                for child in element if (descendants := visit(child))]

    return [found for child in entry if (found := visit(child))]


def compare(store, delta, selected):
    full = delta.read_bytes()
    require(sha256(full).hexdigest() == DELTA, "Wrong CASC delta")
    changes = [r.split("\t") for r in full.decode("utf-8-sig").splitlines()
               if "/gamedata/" in r.split("\t")[0] and r.split("\t")[0].endswith(".xml")]
    require(len(changes) == 8, "Unexpected number of XML files")
    indices = [p.read_bytes() for p in store.glob("*.idx") if p.stat().st_size <= 16 << 20]
    key, ckey, length = ENCODING
    encoding = stored(store, indices, key, length, 92552746)
    require(md5(encoding).hexdigest() == ckey, "Wrong historical encoding")
    results = {}
    for path, old, size, new, size2 in sorted(changes):
        locator = encoding_lookup(encoding, old)
        require(locator["file_size"] == int(size) and len(locator["ekeys"]) == 1, "Ambiguous XML key")
        ekey, = locator["ekeys"]
        before = stored(store, indices, ekey, int(size), 4 << 20)
        after = (selected / "members.private" / path).read_bytes()
        require(md5(before).hexdigest() == old and md5(after).hexdigest() == new
                and len(after) == int(size2), "Wrong XML content")
        a, b = ET.fromstring(before), ET.fromstring(after)
        keys_a = [(e.tag, e.get("id")) for e in a]
        keys_b = [(e.tag, e.get("id")) for e in b]
        ability = {family: {"before": len(entries(a, family)), "after": len(entries(b, family)),
                            "same_declarations_and_order": entries(a, family) == entries(b, family)}
                   for family in ("CAbil", "CUnit")}
        for family in ability:
            left = [e for e in a if e.tag.startswith(family)]
            right = [e for e in b if e.tag.startswith(family)]
            require(ability[family]["same_declarations_and_order"], "Family has changed declaration order")
            ability[family]["changed_command_fields"] = [
                e.get("id") for e, f in zip(left, right) if command_fields(e) != command_fields(f)]
            ability[family]["changed_definition_ids"] = [
                e.get("id") for e, f in zip(left, right) if tree_value(e) != tree_value(f)]
        add = list((Counter(keys_b) - Counter(keys_a)).elements())
        remove = list((Counter(keys_a) - Counter(keys_b)).elements())
        results[path] = dict(before_sha256=sha256(before).hexdigest(), after_sha256=sha256(after).hexdigest(),
                             old_ekey=ekey, declarations=ability, all_direct_order_identical=keys_a==keys_b,
                             added=add, removed=remove)
    return dict(builds=[98785,98858], old_encoding_ckey=ckey, old_encoding_ekey=key,
                full_delta_sha256=DELTA, files=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("store", "delta", "selected"):
        cli.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
