#!/usr/bin/env python3
"""Take in the pictures waiting in PHOTOS_TO_BE_IMPORTED.

    python3 kin/tools/import_photos.py            # do it
    python3 kin/tools/import_photos.py --dry-run  # say what would happen, change nothing

A picture is matched to a person by its file name, which is the person's name with or without the
year of birth, or their id:

    Cal Stone.jpg          Cal Stone 1900.jpg          stone-cal-1900.jpg

Middle names may be left out. A picture that matches one person becomes their portrait
(tools/add_photo.py) and leaves the inbox. A picture that matches nobody, or more than one person,
stays where it is and is listed, with the people it could be. A name that begins "group" or "place"
is filed under media/groups/ or media/places/ as it is.
Standard library only; the cropping uses sips, which ships with macOS.
"""
import re
import shutil
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_photo import FAMILY, attach  # noqa: E402

INBOX = FAMILY.parent / "PHOTOS_TO_BE_IMPORTED"
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".gif", ".bmp"}


def words(s: str) -> list[str]:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.findall(r"[a-z]+|\d{4}", s.replace("'", ""))


def people() -> dict[str, dict]:
    out = {}
    for f in sorted((FAMILY / "people").glob("*.md")):
        if f.name.lower() == "readme.md":
            continue
        head = f.read_text(encoding="utf-8").split("\n---", 1)[0]
        name = re.search(r'(?m)^name:\s*"?(.*?)"?\s*$', head)
        born = re.search(r"(?m)^birth_date:.*?(\d{4})", head)
        out[f.stem] = {"name": name.group(1) if name else f.stem, "year": born.group(1) if born else ""}
    return out


def match(stem: str, everyone: dict[str, dict]) -> list[str]:
    if stem.lower() in everyone:
        return [stem.lower()]
    w = words(stem)
    year = next((x for x in w if x.isdigit()), "")
    names = [x for x in w if not x.isdigit()]
    if len(names) < 2:
        return []
    hits = []
    for pid, p in everyone.items():
        pw = words(p["name"])
        if not pw or pw[0] != names[0] or pw[-1] != names[-1]:      # first name and surname must agree
            continue
        if not all(n in pw for n in names) or (year and year != p["year"]):
            continue
        hits.append(pid)
    return hits


def main() -> int:
    dry = "--dry-run" in sys.argv
    everyone = people()
    waiting = sorted(f for f in INBOX.iterdir() if f.is_file() and f.suffix.lower() in PICTURES) if INBOX.is_dir() else []
    if not waiting:
        print(f"Nothing waiting in {INBOX.name}.")
        return 0
    done = left = 0
    for f in waiting:
        kind = re.match(r"(?i)^(group|place)s?\b", f.stem)
        if kind:
            dest = FAMILY / "media" / (kind.group(1).lower() + "s") / f.name
            print(f"{f.name}: filed as {dest.relative_to(FAMILY.parent)}")
            if not dry:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(dest))
            done += 1
            continue
        hits = match(f.stem, everyone)
        if len(hits) == 1:
            print(f"{f.name}: " + (f"would become the portrait of {everyone[hits[0]]['name']} ({hits[0]})" if dry
                                   else attach(f, hits[0], move=True)))
            done += 1
        else:
            left += 1
            print(f"{f.name}: left in the inbox, " + ("no person of that name" if not hits else
                  "it could be " + "; ".join(f"{everyone[h]['name']} {everyone[h]['year']} ({h})" for h in hits[:8])
                  + ". Add the year of birth to the file name, or use the id"))
    print(f"{done} taken in, {left} left." + ("" if dry or not done else " Run python3 kin/explorer/tools/export_data.py to show them in the explorer."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
