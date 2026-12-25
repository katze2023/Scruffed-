"""Builds Scruffed.unitypackage from the Assets/Scruffed folder.

Usage, from the repository root: python tools/build_package.py
"""
import io
import re
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "Scruffed.unitypackage"
# The scene and materials are created by the Build Room menu, so they stay out of the package.
FOLDERS = ["Scripts", "Editor", "Data", "Models", "Textures"]


def add_file(tar, name, data):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o644
    tar.addfile(info, io.BytesIO(data))


def main():
    base = ROOT / "Assets" / "Scruffed"
    paths = [base]
    for name in FOLDERS:
        paths.append(base / name)
        paths += sorted(p for p in (base / name).rglob("*") if p.suffix != ".meta")

    with tarfile.open(OUTPUT, "w:gz", format=tarfile.USTAR_FORMAT) as tar:
        for path in paths:
            meta = Path(f"{path}.meta").read_bytes()
            guid = re.search(rb"^guid: ([0-9a-f]{32})", meta, re.M).group(1).decode()
            folder = tarfile.TarInfo(guid)
            folder.type = tarfile.DIRTYPE
            folder.mode = 0o755
            tar.addfile(folder)
            if path.is_file():
                add_file(tar, f"{guid}/asset", path.read_bytes())
            add_file(tar, f"{guid}/asset.meta", meta)
            add_file(tar, f"{guid}/pathname", path.relative_to(ROOT).as_posix().encode())
    print(f"{OUTPUT.name}: {len(paths)} items")


if __name__ == "__main__":
    main()
