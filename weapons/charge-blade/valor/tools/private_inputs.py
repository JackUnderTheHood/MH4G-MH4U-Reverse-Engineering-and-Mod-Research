"""Populate a private stage input store using a user's own historical source tree."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def extract_include(data: bytes, name: str) -> bytes:
    """Extract an authored private-table declaration, preserving every byte."""
    pattern = (rb"(?m)^(?:static )?constexpr (?:u16|unsigned short) "
               + re.escape(name.encode("ascii")) + rb"\[\]\[11\] = \{\r?\n.*?^\};\r?\n")
    matches = re.findall(pattern, data, flags=re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"Expected one complete declaration of {name}, found {len(matches)}")
    return matches[0]


def collect(stage_source: Path, label: str, inventory: dict) -> dict[str, bytes]:
    """Verify a complete region's local Valor source inputs before storing anything."""
    result = {}
    for expected, record in inventory.items():
        if record["owner"] != "cb-valor" or label not in record["stages"]:
            continue
        name = Path(record["name"]).name
        if name.startswith("private_red") and name.endswith(".inc"):
            data = extract_include((stage_source / "valor_steps.inc").read_bytes(), name[8:-4])
        else:
            data = (stage_source / name).read_bytes()
        if digest(data) != expected or len(data) != record["bytes"]:
            raise ValueError(f"{label}: unexpected private input {name}")
        result[expected] = data
    if len(result) != 9:
        raise ValueError(f"{label}: expected six headers and three include declarations")
    return result


def store_inputs(inputs: dict[str, bytes], output: Path) -> None:
    """Allow a shared external store across regions, retaining checked existing inputs."""
    output = output.resolve()
    if output.is_relative_to(ROOT):
        raise ValueError("Private data must stay outside the repository")
    for key, data in inputs.items():
        if digest(data) != key:
            raise ValueError("Invalid content address")
        path = output / key
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Existing store object differs: {key}")
    output.mkdir(parents=True, exist_ok=True)
    for key, data in inputs.items():
        path = output / key
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-source", type=Path, required=True,
                        help="Existing user's local source directory, after historical integration")
    parser.add_argument("--profile", choices=("meadow", "feedback7"), required=True)
    parser.add_argument("--region", choices=("jpn", "usa", "eur"), required=True)
    parser.add_argument("--out", type=Path, required=True, help="Private content-addressed input store")
    args = parser.parse_args()
    inventory = json.loads((ROOT / "catalog/local-inputs.json").read_text(encoding="utf-8"))
    label = f"{args.profile}-{args.region}"
    inputs = collect(args.stage_source, label, inventory)
    store_inputs(inputs, args.out)
    print(f"Verified {len(inputs)} private Valor inputs for {label}")


if __name__ == "__main__":
    main()
