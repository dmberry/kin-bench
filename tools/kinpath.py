"""Where a family's records are, and its settings.

A family repository holds `family/` (the records, a kintrace project), `kin.yaml` (settings) and this
framework in a folder of its own. The tools are run from anywhere inside the family repository.
KIN_FAMILY names the records folder when that is not so. Standard library only.
"""
import os
from pathlib import Path


def family() -> Path:
    """The records folder: the one that holds kintrace.yaml."""
    if os.environ.get("KIN_FAMILY"):
        return Path(os.environ["KIN_FAMILY"]).expanduser().resolve()
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        for cand in (d, d / "family"):
            if (cand / "kintrace.yaml").exists():
                return cand
    raise SystemExit("No family/kintrace.yaml here or above. Run this inside a family repository, or set KIN_FAMILY.")


def repo() -> Path:
    """The family repository: the folder that holds family/."""
    return family().parent


def local() -> Path:
    """The explorer as it runs on this computer, with the family's data. Never committed."""
    return repo() / "_local"


def settings() -> dict:
    """kin.yaml as plain `key: value` lines."""
    out, f = {}, repo() / "kin.yaml"
    if f.exists():
        for ln in f.read_text(encoding="utf-8").splitlines():
            ln = ln.split(" #", 1)[0].strip()
            if ln and not ln.startswith("#") and ":" in ln:
                k, v = ln.split(":", 1)
                out[k.strip()] = v.strip().strip("\"'")
    return out
