#!/usr/bin/env python3
"""Move a family repository set up with kintrace onto the framework's own format.

    python3 kin/tools/migrate_from_kintrace.py --dry-run     # say what would happen
    python3 kin/tools/migrate_from_kintrace.py               # do it

Run at the top of the family repository. It
- writes `project:`, `root:` and `start:` from family/kintrace.yaml into kin.yaml, where kin.yaml lacks them;
- moves kintrace's own files (family/kintrace.yaml, family/.kintrace/, and kintrace's agents and commands in
  family/.claude/) into _tmp/kintrace-retired/, so nothing is lost. family/.claude/settings.json, which holds
  the agents' permissions, stays where it is;
- leaves family/CLAUDE.md as it is. kin/rules/agents.md holds the framework's shared rules, which a family's
  file brings in with the line `@../kin/rules/agents.md`.
Standard library only.
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import read_settings  # noqa: E402

KINTRACE_AGENTS = {"historian.md", "planner.md", "researcher.md", "verifier.md"}


def main() -> int:
    dry = "--dry-run" in sys.argv
    top = Path.cwd()
    fam, kin, old = top / "family", top / "kin.yaml", top / "family" / "kintrace.yaml"
    if not fam.is_dir():
        raise SystemExit("Run this at the top of a family repository, the folder that holds family/.")
    if not old.exists():
        print("No family/kintrace.yaml: nothing to move.")
        return 0
    was, have = read_settings(old), read_settings(kin)
    add = [(new, was[k]) for new, k in (("project", "project"), ("root", "root"), ("start", "explorer_start"))
           if not have.get(new) and was.get(k) not in (None, "", "null")]
    retire = [p for p in (old, fam / ".kintrace") if p.exists()]
    # kintrace's agents and commands go; family/.claude/settings.json stays where it is. It holds the agents'
    # permissions (what they may not run or read), and moving it would loosen them.
    claude = fam / ".claude"
    if (claude / "agents").is_dir() and KINTRACE_AGENTS & {f.name for f in (claude / "agents").glob("*.md")}:
        retire.append(claude / "agents")
    if (claude / "commands").is_dir() and any(f.name.startswith("kin-") for f in (claude / "commands").glob("*.md")):
        retire.append(claude / "commands")
    for k, v in add:
        print(f"kin.yaml: {k}: {v}")
    for p in retire:
        print(f"moved to _tmp/kintrace-retired/: {p.relative_to(top)}")
    if dry:
        print("(dry run: nothing changed)")
        return 0
    if add:
        text = kin.read_text(encoding="utf-8") if kin.exists() else ""
        head = "".join(f"{k}: {v}\n" for k, v in add)
        lines = text.splitlines(keepends=True)
        at = next((i for i, ln in enumerate(lines) if not ln.startswith("#")), len(lines))
        kin.write_text("".join(lines[:at]) + head + "".join(lines[at:]), encoding="utf-8")
    dest = top / "_tmp" / "kintrace-retired"
    for p in retire:
        to = dest / p.relative_to(fam)
        to.parent.mkdir(parents=True, exist_ok=True)
        if to.exists():
            to = to.with_name(to.name + "-2")
        shutil.move(str(p), str(to))
    left = [ln for ln in (fam / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if re.search(r"kintrace", ln, re.I)] if (fam / "CLAUDE.md").exists() else []
    if left:
        print(f"family/CLAUDE.md still names kintrace on {len(left)} lines; its shared rules are in kin/rules/agents.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
