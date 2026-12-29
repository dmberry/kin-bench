#!/usr/bin/env python3
"""Give a person a portrait.

    python3 kin/tools/add_photo.py <image file> <person id> [--top 0.2] [--left 0.5] [--zoom 1]

Writes media/people/<person id>/portrait.jpg, a square crop of 240 pixels, sets `photo:` in the
person's file, and keeps the picture as it arrived in media/people/<person id>/originals/.

The crop is the largest square, centred across the width; for an upright picture it starts a fifth
of the spare height from the top, where a face usually is. --top moves it down (0 = top edge,
0.5 = centre, 1 = bottom) and --left moves it across (0 = left edge, 1 = right edge). --zoom above 1
crops closer; below 1 it stands further back, and where that goes past the picture's edge the space
is filled from the picture's own blurred background (--zoom 0.8 for a head that fills the frame).
Uses ffmpeg where it is installed, and otherwise sips, which ships with macOS and cannot zoom.
A new portrait replaces the old one; the originals of both are kept.

tools/import_photos.py does this for every picture in PHOTOS_TO_BE_IMPORTED.
"""
from __future__ import annotations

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


def ffmpeg() -> str | None:
    return shutil.which("ffmpeg") or next((x for x in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg") if Path(x).exists()), None)


def crop(src: Path, dest: Path, w: int, h: int, top: float, left: float, zoom: float) -> None:
    """A square of SIZE pixels from src: the window is min(w, h) / zoom across, placed by top and left."""
    top, left = min(1.0, max(0.0, top)), min(1.0, max(0.0, left))
    tool = ffmpeg()
    if not tool:
        if zoom != 1:
            print("ffmpeg is not installed, so --zoom is left out.")
        side = min(w, h)
        sips("-s", "format", "jpeg", "-s", "formatOptions", "72", "-c", str(side), str(side),
             "--cropOffset", str(min(int((h - side) * top), max(0, h - side - 1))), str(min(int((w - side) * left), max(0, w - side - 1))),
             str(src), "--out", str(dest))
        sips("-z", str(SIZE), str(SIZE), str(dest))
        return
    want = max(8, round(min(w, h) / max(0.2, min(8.0, zoom))))          # the window's side, in the picture's pixels
    cw, ch = min(w, want), min(h, want)                                  # the part of the picture inside it
    cx, cy = round((w - cw) * left), round((h - ch) * top)
    if cw == want and ch == want:
        graph = f"crop={cw}:{ch}:{cx}:{cy},scale={SIZE}:{SIZE}:flags=lanczos"
    else:                                                                # the window is larger than the picture one way or both
        graph = (f"split[a][b];[a]scale={want}:{want}:force_original_aspect_ratio=increase,crop={want}:{want},boxblur={max(4, want // 24)}:2[bg];"
                 f"[b]crop={cw}:{ch}:{cx}:{cy}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,scale={SIZE}:{SIZE}:flags=lanczos")
    r = subprocess.run([tool, "-v", "error", "-y", "-i", str(src), "-filter_complex", graph, "-frames:v", "1", "-q:v", "3", str(dest)],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr.strip() or "ffmpeg failed")


def attach(img: Path, pid: str, top: float = 0.2, move: bool = False, left: float = 0.5, zoom: float = 1.0) -> str:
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
    dest = folder / "portrait.jpg"
    crop(kept, dest, w, h, top, left, zoom)
    dest.chmod(0o644)

    text = person.read_text(encoding="utf-8")
    head, rest = text[3:].split("\n---", 1)
    line = f"photo: media/people/{pid}/portrait.jpg"
    head = re.sub(r"(?m)^photo:.*$", line, head) if re.search(r"(?m)^photo:", head) else head.rstrip("\n") + "\n" + line
    person.write_text("---" + head + "\n---" + rest, encoding="utf-8")
    return f"{pid}: {w}x{h}, {kept.stat().st_size // 1024} KB -> {SIZE}x{SIZE}, {dest.stat().st_size // 1024} KB"


if __name__ == "__main__":
    argv = sys.argv[1:]
    opt = {"--top": 0.2, "--left": 0.5, "--zoom": 1.0}
    for name in opt:
        if name in argv:
            i = argv.index(name)
            opt[name] = float(argv[i + 1])
            del argv[i:i + 2]
    if len(argv) != 2:
        raise SystemExit(__doc__)
    print(attach(Path(argv[0]).expanduser(), argv[1], opt["--top"], left=opt["--left"], zoom=opt["--zoom"]))
