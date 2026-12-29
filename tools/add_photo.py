#!/usr/bin/env python3
"""Give a person a portrait.

    python3 kin/tools/add_photo.py <image file> <person id> [--top 0.2]

Writes media/people/<person id>/portrait.jpg, a square crop of 240 pixels, sets `photo:` in the
person's file, and keeps the picture as it arrived in media/people/<person id>/originals/.

The crop is the largest square, centred across the width; for an upright picture it starts a fifth
of the spare height from the top, where a face usually is, and --top moves it (0 = top edge,
0.5 = centre, 1 = bottom). Uses sips, which ships with macOS. A new portrait replaces the old one;
the originals of both are kept.

tools/import_photos.py does this for every picture in PHOTOS_TO_BE_IMPORTED.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

SIZE = 240
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import family  # noqa: E402

FAMILY = family()


def sips(*a) -> str:
    return subprocess.run(["sips", *a], check=True, capture_output=True, text=True).stdout


def attach(img: Path, pid: str, top: float = 0.2, move: bool = False) -> str:
    """Crop img as the portrait of person pid. Returns a line saying what was done."""
    person = FAMILY / "people" / f"{pid}.md"
    if not img.is_file():
        raise SystemExit(f"No such image: {img}")
    if not person.is_file():
        raise SystemExit(f"No such person: {pid}")
    folder = FAMILY / "media" / "people" / pid
    originals = folder / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    if img.resolve().parent == originals.resolve():
        kept = img                                    # cropping an original again
    else:
        kept, n = originals / img.name, 1
        while kept.exists() and kept.read_bytes() != img.read_bytes():   # an earlier picture of the same name stays
            n += 1
            kept = originals / f"{img.stem}-{n}{img.suffix}"
        (shutil.move if move else shutil.copyfile)(str(img), str(kept))
        kept.chmod(0o644)

    info = sips("-g", "pixelWidth", "-g", "pixelHeight", str(kept))
    w, h = int(re.search(r"pixelWidth: (\d+)", info).group(1)), int(re.search(r"pixelHeight: (\d+)", info).group(1))
    side = min(w, h)
    dest = folder / "portrait.jpg"
    sips("-s", "format", "jpeg", "-s", "formatOptions", "72", "-c", str(side), str(side),
         "--cropOffset", str(int((h - side) * top)), str((w - side) // 2), str(kept), "--out", str(dest))
    sips("-Z", str(SIZE), str(dest))
    dest.chmod(0o644)

    text = person.read_text(encoding="utf-8")
    head, rest = text[3:].split("\n---", 1)
    line = f"photo: media/people/{pid}/portrait.jpg"
    head = re.sub(r"(?m)^photo:.*$", line, head) if re.search(r"(?m)^photo:", head) else head.rstrip("\n") + "\n" + line
    person.write_text("---" + head + "\n---" + rest, encoding="utf-8")
    return f"{pid}: {w}x{h}, {kept.stat().st_size // 1024} KB -> {SIZE}x{SIZE}, {dest.stat().st_size // 1024} KB"


if __name__ == "__main__":
    argv = sys.argv[1:]
    top = 0.2
    if "--top" in argv:
        i = argv.index("--top")
        top = float(argv[i + 1])
        del argv[i:i + 2]
    if len(argv) != 2:
        raise SystemExit(__doc__)
    print(attach(Path(argv[0]).expanduser(), argv[1], top))
