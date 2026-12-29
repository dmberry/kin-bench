#!/usr/bin/env python3
"""Record a person's occupation from the family's own knowledge.

    python3 kin/tools/set_job.py <person id> "<occupation>" ["who said so, or a note"]

Sets `occupation:` in the person's file and adds an Occupation row to the Facts table, graded F.
"""
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import family  # noqa: E402

FAMILY = family()
if len(sys.argv) < 3:
    raise SystemExit(__doc__)
pid, job = sys.argv[1], sys.argv[2].strip()
why = sys.argv[3] if len(sys.argv) > 3 else f"Told by the family, {date.today().isoformat()}"
p = FAMILY / "people" / f"{pid}.md"
if not p.is_file():
    raise SystemExit(f"No such person: {pid}")
head, body = p.read_text(encoding="utf-8")[3:].split("\n---", 1)
value = job if re.fullmatch(r"[\w .,/()\-]+", job) else '"' + job.replace('"', "'") + '"'
head = re.sub(r"(?m)^occupation:.*$", f"occupation: {value.lower()}", head) if re.search(r"(?m)^occupation:", head) \
    else head.rstrip("\n") + f"\noccupation: {value.lower()}"
lines = body.split("\n")
row = f"| Occupation | {job[0].upper() + job[1:]} | F | family | {why} |"
if row not in lines:
    last = max((i for i, ln in enumerate(lines) if ln.startswith("|")), default=None)
    if last is None:
        lines = ["## Facts", "| Fact | Value | Grade | Source | Where found / why |", "|---|---|---|---|---|", row, ""] + lines
    else:
        lines.insert(last + 1, row)
p.write_text("---" + head + "\n---" + "\n".join(lines), encoding="utf-8")
print(f"{pid}: occupation {job}")
