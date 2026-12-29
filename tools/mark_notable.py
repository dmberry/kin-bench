#!/usr/bin/env python3
"""Mark a person as notable, with a few words saying why. The explorer shows a star on them.

    python3 kin/tools/mark_notable.py <person id> "<why, in a few words>"
    python3 kin/tools/mark_notable.py <person id> --clear
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import family  # noqa: E402

FAMILY = family()
if len(sys.argv) != 3:
    raise SystemExit(__doc__)
pid, why = sys.argv[1], sys.argv[2].strip()
p = FAMILY / "people" / f"{pid}.md"
if not p.is_file():
    raise SystemExit(f"No such person: {pid}")
head, body = p.read_text(encoding="utf-8")[3:].split("\n---", 1)
head = re.sub(r"(?m)^notable:.*\n?", "", head).rstrip("\n")
if why != "--clear":
    head += '\nnotable: "' + why.replace('"', "'") + '"'
p.write_text("---" + head + "\n---" + body, encoding="utf-8")
print(f"{pid}: " + ("mark removed" if why == "--clear" else f"notable, {why}"))
