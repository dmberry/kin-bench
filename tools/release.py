#!/usr/bin/env python3
"""Give the framework its next version: 0.0.1 more than the last.

    python3 tools/release.py "what changed, in a line"       # the next version
    python3 tools/release.py --set 0.2.0 "what changed"      # a version you name
    python3 tools/release.py --check                         # do VERSION and the page agree?

Writes VERSION, stamps the page's files with it (so browsers fetch the new ones), adds the line to
CHANGELOG.md, commits and tags. It does not push: `git push --follow-tags` does. Run it in the framework's
own repository, with the change already made and the tests passing. Standard library only.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION, PAGE, LOG = ROOT / "VERSION", ROOT / "explorer" / "index.html", ROOT / "CHANGELOG.md"


def stamped() -> set:
    return set(re.findall(r"\?v=([0-9.]+)", PAGE.read_text(encoding="utf-8")))


def main() -> int:
    args = sys.argv[1:]
    now = VERSION.read_text(encoding="utf-8").strip()
    if args == ["--check"]:
        ok = stamped() == {now}
        print(f"VERSION {now}; page stamped {', '.join(sorted(stamped()))}" + ("" if ok else ": they differ"))
        return 0 if ok else 1
    new = None
    if args[:1] == ["--set"]:
        new, args = args[1], args[2:]
        if not re.fullmatch(r"\d+\.\d+\.\d+", new):
            raise SystemExit("A version is three numbers, such as 0.2.0.")
    if len(args) != 1 or not args[0].strip():
        raise SystemExit(__doc__)
    what = args[0].strip()
    if new is None:
        a, b, c = (int(x) for x in now.split("."))
        new = f"{a}.{b}.{c + 1}"
    for test in sorted((ROOT / "explorer" / "tests").glob("*.test.js")):
        if subprocess.run(["node", str(test)], cwd=ROOT, capture_output=True).returncode:
            raise SystemExit(f"{test.name} fails. Nothing was changed.")
    VERSION.write_text(new + "\n", encoding="utf-8")
    PAGE.write_text(re.sub(r"\?v=[0-9.]+", "?v=" + new, PAGE.read_text(encoding="utf-8")), encoding="utf-8")
    log = LOG.read_text(encoding="utf-8")
    at = log.index("\n## ")
    LOG.write_text(log[:at] + f"\n## {new}\n\n- {what}\n" + log[at:], encoding="utf-8")
    for cmd in (["git", "add", "-A"], ["git", "commit", "-q", "-m", f"{new}: {what}"], ["git", "tag", "-a", "v" + new, "-m", f"{new}: {what}"]):
        subprocess.run(cmd, cwd=ROOT, check=True)
    print(f"{now} -> {new}. Push with: git push --follow-tags")
    return 0


if __name__ == "__main__":
    sys.exit(main())
