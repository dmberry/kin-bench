"""Where a family's records are, and its settings.

A family repository holds `family/` (the records), `kin.yaml` (its settings) and this framework in a folder
of its own. The tools are run from anywhere inside the family repository. KIN_FAMILY names the records
folder when that is not so. Standard library only.

A repository set up with kintrace, before the framework had a format of its own, has `family/kintrace.yaml`
in place of kin.yaml's `project:`, `root:` and `start:`. It is still read, until `tools/migrate_from_kintrace.py`
has been run in that repository.
"""
import os
from pathlib import Path


def _is_repo(d: Path) -> bool:
    return (d / "family").is_dir() and ((d / "kin.yaml").exists() or (d / "family" / "kintrace.yaml").exists())


def family() -> Path:
    """The records folder: family/, beside kin.yaml."""
    if os.environ.get("KIN_FAMILY"):
        return Path(os.environ["KIN_FAMILY"]).expanduser().resolve()
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if _is_repo(d):
            return d / "family"
        if d.name == "family" and _is_repo(d.parent):
            return d
    raise SystemExit("No family repository here or above: it is the folder that holds kin.yaml and family/. Set KIN_FAMILY otherwise.")


def repo() -> Path:
    """The family repository: the folder that holds family/."""
    return family().parent


def local() -> Path:
    """The explorer as it runs on this computer, with the family's data. Never committed."""
    return repo() / "_local"


def read_settings(f: Path) -> dict:
    out = {}
    if f.exists():
        for ln in f.read_text(encoding="utf-8").splitlines():
            ln = ln.split(" #", 1)[0].strip()
            if ln and not ln.startswith("#") and ":" in ln:
                k, v = ln.split(":", 1)
                out[k.strip()] = v.strip().strip("\"'")
    return out


def settings() -> dict:
    """kin.yaml as plain `key: value` lines; project, root and start from an old kintrace.yaml where kin.yaml lacks them."""
    out = read_settings(repo() / "kin.yaml")
    old = read_settings(family() / "kintrace.yaml")
    for new, was in (("project", "project"), ("root", "root"), ("start", "explorer_start")):
        if not out.get(new) and old.get(was) not in (None, "", "null"):
            out[new] = old[was]
    return out
