"""Reassemble an OrCAD/PSpice project snapshot and its original Probe data."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "pspice"


def main() -> None:
    inventory = json.loads((ARCHIVE / "inventory.json").read_text())
    snapshots = inventory["project_snapshots"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", choices=snapshots)
    parser.add_argument("--output", type=Path, help="New directory for the restored project")
    args = parser.parse_args()
    output = args.output or ROOT / "reproduced" / "pspice" / args.snapshot
    if output.exists():
        parser.error(f"{output} already exists. Supply an unused --output directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    spec = snapshots[args.snapshot]
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "project"
        staging.mkdir()
        with zipfile.ZipFile(ARCHIVE / spec["archive"]) as archive:
            if sorted(archive.namelist()) != sorted(spec["native_members"]):
                raise ValueError(f"{spec['archive']} does not match the inventory")
            archive.extractall(staging)
        for original_name, stored_name in spec["probe_data"].items():
            file = staging / original_name
            with gzip.open(ARCHIVE / stored_name, "rb") as source, file.open("wb") as target:
                shutil.copyfileobj(source, target)
            expected = inventory["probe_files"][stored_name]
            with file.open("rb") as target:
                digest = hashlib.file_digest(target, "sha256").hexdigest()
            if file.stat().st_size != expected["uncompressed_bytes"] or digest != expected["uncompressed_sha256"]:
                raise ValueError(f"Probe data checksum failed for {original_name}")
        staging.rename(output)
    print(f"Restored {args.snapshot} to {output}")


if __name__ == "__main__":
    main()
