#!/usr/bin/env python3
"""Correct one line of a recording's transcript, found by its time.

    python3 kin/tools/fix_line.py <lines.json> <m:ss> "<the line as it should read>"

Replaces the line nearest that time in the timed lines file and the same words in the plain
transcript beside it (the .txt whose name starts the same way). Prints the old and new line.
"""
import json
import sys
from pathlib import Path

if len(sys.argv) != 4:
    raise SystemExit(__doc__)
path, when, new = Path(sys.argv[1]), sys.argv[2], sys.argv[3].strip()
parts = [int(x) for x in when.split(":")]
at = sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
lines = json.loads(path.read_text(encoding="utf-8"))
i = min(range(len(lines)), key=lambda k: abs(lines[k][0] - at))
if abs(lines[i][0] - at) > 6:
    raise SystemExit(f"No line within six seconds of {when}; nearest is at {int(lines[i][0]) // 60}:{int(lines[i][0]) % 60:02d}: {lines[i][1]}")
old = lines[i][1]
lines[i][1] = new
path.write_text(json.dumps(lines, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"was: {old}\nnow: {new}")
fixes = path.parent / (path.name.split("_lines")[0] + "_corrections.json")
if fixes.is_file():
    kept = json.loads(fixes.read_text(encoding="utf-8"))
    kept["lines"].append([lines[i][0], old, new])
    fixes.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
for txt in path.parent.glob(path.name.split("_lines")[0] + "_transcript.txt"):
    head = txt.read_text(encoding="utf-8").split("\n\n", 1)[0]          # the plain transcript is written out again from the timed lines
    txt.write_text(head + "\n\n" + "\n".join(f"{int(t) // 60}:{int(t) % 60:02d}  {x}" for t, x in lines) + "\n", encoding="utf-8")
