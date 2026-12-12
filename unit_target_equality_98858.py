"""Identify the valid unit-tag comparison in the 98348 producer and record its evidence limit."""
from argparse import ArgumentParser
import json
from pathlib import Path

from command_target_writer_98858 import TEXT, TEXT_RVA, check, pinned, verify

SECTIONS = {
    # Two masks at +20. Disagreeing point/unit bits branch to false. Point absent goes to 63dd45.
    0x63dc60: ("40535641564883ec20440fb74a20488bf24963d8410fb6c1440fb741204c8bf1"
               "c0e804450fb6d041c0ea0424014180e201443ad00f8536010000410fb6c8410fb6c1"
               "c0e905c0e80580e10124013ac80f851b01000048897c24504584d20f8482000000"),
    # Both bit 6 set, both handles in range. Compare the first dwords and return.
    0x63dd45: ("84c9747741c0e80633c041f6c0017405418b0eeb028bc841c0e90641f6c10174028b02"
               "8d51ff83fafd771b8d50ff83fafd7713488b7c24503bc80f94c04883c420415e5e5bc3"),
    # Serialized unit target begins with flags, timer and that dword at output +4.
    0x63cd00: ("48895c2418574883ec30488bf9488bda0fb749200fb6c1c0e805a8010f849c000000"
               "66890a488d4f080fb647228842028b07894204"),
}


def same_tag(a, b):
    for snap in (a, b):
        if snap["m_targetUnitFlags"] & 0x70 != 0x60 or not 1 <= snap["m_tag"] <= 0xfffffffe:
            return None
    return a["m_tag"] == b["m_tag"]


def inspect(old, prior, latest, text):
    proof = verify(old, prior, latest, text)
    code = pinned(text, TEXT)
    for site, data in SECTIONS.items():
        start = site - TEXT_RVA
        check(code[start:start+len(data)//2] == bytes.fromhex(data), f"Changed code at {site:#x}")
    return dict(images=proof["images"], text98348=TEXT, producer_rvas=proof["sites"]["equal_target"],
                instructions_checked=[98348], metadata_only=[98785,98858],
                lengths={hex(a):len(s)//2 for a,s in SECTIONS.items()},
                mask=0x70, masked_flags=0x60, valid_inclusive=[1,0xfffffffe],
                compared="m_tag", proves_old_action=False, proves_current_simulation=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old","prior","latest","text","output"):
        cli.add_argument(key,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = inspect(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["lengths"])
