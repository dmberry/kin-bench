#!/usr/bin/env python3
"""Read a family's records and write the explorer, with their data, into the family repository's _local/.

    python3 kin/explorer/tools/export_data.py                   # run inside a family repository
    python3 kin/explorer/tools/export_data.py /path/to/family   # another records folder

_local/index.html then opens from the file system with no server. _local/ holds living people's
details and stays out of version control (.gitignore).
Standard library only.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent          # the explorer's own files
sys.path.insert(0, str(CODE.parent / "tools"))
from kinpath import family, local, settings  # noqa: E402

PAGE = ["index.html", "css", "js", "lang", ".nojekyll", "robots.txt"]


def languages(listed: str | None) -> str:
    """The tags that tell the page which languages a family offers: `languages: en, no` in kin.yaml."""
    codes = [c for c in re.split(r"[,\s]+", (listed or "en").strip().lower()) if re.fullmatch(r"[a-z]{2,3}(-[a-z0-9]+)?", c)]
    codes = [c for i, c in enumerate(codes) if codes.index(c) == i and (c == "en" or (CODE / "lang" / f"{c}.js").exists())] or ["en"]
    version = (CODE.parent / "VERSION").read_text(encoding="utf-8").strip() if (CODE.parent / "VERSION").exists() else "0"
    return "<script>window.KIN_LANGS = " + json.dumps(codes) + ";</script>" + "".join(
        f'\n<script src="lang/{c}.js?v={version}"></script>' for c in codes if c != "en")


def unquote(v: str):
    v = v.strip()
    if v.startswith('"'):
        try:
            return json.loads(v)
        except ValueError:
            return v.strip('"')
    if " #" in v:
        v = v.split(" #", 1)[0].rstrip()
    if v in ("null", "~", ""):
        return None
    if v in ("true", "false"):
        return v == "true"
    return v.strip("'")


def read_md(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---") or "\n---" not in text:
        return {}, text
    head, rest = text[3:].split("\n---", 1)
    body = rest.split("\n", 1)[1] if "\n" in rest else ""
    meta: dict = {}
    key = None
    for ln in head.splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if ln.lstrip().startswith("- ") and key:  # a block list under the key before it
            if not isinstance(meta.get(key), list):
                meta[key] = []
            meta[key].append(unquote(ln.lstrip()[2:]))
            continue
        if ":" not in ln:
            continue
        key, v = ln.split(":", 1)
        key, v = key.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[key] = [unquote(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"|[^,]+', v[1:-1]) if x.strip()]
        else:
            meta[key] = unquote(v)
    return meta, body


def as_list(v) -> list:
    return [] if v is None else v if isinstance(v, list) else [v]


def sections(body: str) -> dict[str, str]:
    out, name, buf = {}, "", []
    for ln in body.splitlines():
        m = re.match(r"^##\s+(.*)$", ln)
        if m:
            out[name] = "\n".join(buf).strip()
            name, buf = m.group(1).strip().lower(), []
        else:
            buf.append(ln)
    out[name] = "\n".join(buf).strip()
    return out


def facts(table: str) -> list[list]:
    rows = []
    for ln in table.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] in ("Fact", "") or set(cells[0]) <= set("-: "):
            continue
        src = [s.strip() for s in cells[3].split(",") if s.strip()]
        rows.append([cells[0], cells[1], cells[2], src, cells[4]])
    return rows


def pairs(table: str) -> dict[str, str]:
    """A two-column table, `| Original | Translation |`: the wording in the records and the same in another language."""
    out = {}
    for ln in table.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] and cells[1] and not set(cells[0]) <= set("-: ") and cells[0].lower() != "original":
            out[cells[0]] = cells[1]
    return out


def translations(s: dict[str, str], m: dict) -> dict:
    """What a record carries in other languages: sections named "Story (en)", a table "Translations (en)",
    and header lines such as title_en."""
    out: dict = {}
    for name, text in s.items():
        k = re.fullmatch(r"(story|findings|open questions|translations) \(([a-z]{2,3})\)", name)
        if k and text:
            to = out.setdefault(k.group(2), {})
            if k.group(1) == "translations":
                to["map"] = pairs(text)
            else:
                to[{"open questions": "open"}.get(k.group(1), k.group(1))] = text
    for key, value in m.items():
        k = re.fullmatch(r"(title|caption)_([a-z]{2,3})", str(key))
        if k and value:
            out.setdefault(k.group(2), {})[k.group(1)] = value
    return out


def leads(path: Path) -> list[dict]:
    """leads.yaml as kintrace writes it: a list of flat maps."""
    out, cur = [], None
    if not path.exists():
        return out
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if ln.startswith("- "):
            cur = {}
            out.append(cur)
            ln = "  " + ln[2:]
        if cur is None or ":" not in ln:
            continue
        k, v = ln.strip().split(":", 1)
        v = v.strip()
        cur[k.strip()] = ([unquote(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"|[^,]+', v[1:-1]) if x.strip()]
                          if v.startswith("[") and v.endswith("]") else unquote(v))
    return out


def main() -> int:
    proj = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else family()
    HERE = proj.parent / "_local" if len(sys.argv) > 1 else local()
    HERE.mkdir(parents=True, exist_ok=True)
    for name in PAGE:                                # the page beside the data, so it opens from the file system
        src, dst = CODE / name, HERE / name
        if src.is_dir():
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        elif src.exists():
            shutil.copyfile(src, dst)
    page = HERE / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("<!-- kin:langs -->", languages(settings().get("languages") if len(sys.argv) < 2 else None)), encoding="utf-8")
    if not (proj / "kintrace.yaml").exists():
        raise SystemExit(f"No kintrace.yaml in {proj}")
    cfg, _ = read_md(proj / "kintrace.yaml") if False else ({}, "")
    for ln in (proj / "kintrace.yaml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(project|root|language|explorer_start):\s*(.*)$", ln)
        if m:
            cfg[m.group(1)] = unquote(m.group(2))

    people = {}
    photos = HERE / "data" / "photos"
    if photos.is_dir():           # start clean, so a photo that was replaced or removed does not stay behind
        shutil.rmtree(photos)

    def photo(value, pid) -> str | None:
        """A person's `photo:`, a URL or a path inside the project; a file is copied to data/photos/."""
        if not value:
            return None
        value = str(value)
        if re.match(r"^https?://", value):
            return value
        src = (proj / value).resolve()
        if not src.is_file() or proj.resolve() not in src.parents:
            print(f"  photo not found, left out: {value}")
            return None
        photos.mkdir(parents=True, exist_ok=True)
        name = pid + src.suffix.lower()      # every portrait is called portrait.jpg, so the copy takes the person's id
        shutil.copy2(src, photos / name)
        return "data/photos/" + name
    for f in sorted((proj / "people").glob("*.md")):
        if f.name.lower() == "readme.md" or f.name.startswith(("_", ".")):
            continue
        m, body = read_md(f)
        s = sections(body)
        pid = str(m.get("id") or f.stem)
        people[pid] = {
            "name": m.get("name") or pid, "surname": m.get("surname"), "sex": m.get("sex"),
            "b": str(m["birth_date"]) if m.get("birth_date") is not None else None, "bp": m.get("birth_place"),
            "d": str(m["death_date"]) if m.get("death_date") is not None else None, "dp": m.get("death_place"),
            "f": m.get("father"), "m": m.get("mother"), "sp": [str(x) for x in as_list(m.get("spouses"))],
            "living": bool(m.get("living")), "occ": m.get("occupation"), "rel": m.get("religion"), "grade": m.get("grade"),
            "fg": m.get("father_grade"), "mg": m.get("mother_grade"),
            "fc": [str(x) for x in as_list(m.get("father_candidates"))], "mc": [str(x) for x in as_list(m.get("mother_candidates"))],
            "src": [str(x) for x in as_list(m.get("sources"))], "photo": photo(m.get("photo"), str(m.get("id") or f.stem)), "notable": m.get("notable"),
            "facts": facts(s.get("facts", "")), "story": s.get("story", ""),
            "findings": s.get("findings", ""), "open": s.get("open questions", ""), "tr": translations(s, m),
        }
        people[pid] = {k: v for k, v in people[pid].items() if v not in (None, "", [])}

    sources = {}
    docs = HERE / "data" / "docs"
    if docs.is_dir():             # start clean, as with photos
        shutil.rmtree(docs)

    def doc(value, sid) -> str | None:
        """A source's `image:`, a reduced copy of the document inside the project, copied to data/docs/."""
        if not value:
            return None
        src = proj / str(value)
        if not src.is_file():
            print(f"  document image not found, left out: {value}")
            return None
        docs.mkdir(parents=True, exist_ok=True)
        name = sid + src.suffix.lower()
        shutil.copy2(src, docs / name)
        return "data/docs/" + name

    def thumb(value, sid) -> str | None:
        """A small picture of the document, carried inside the data so a page shows it at once."""
        src = proj / str(value) if value else None
        if not src or not src.is_file():
            return None
        out = docs / "thumbs" / (sid + ".jpg")
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "50", "-Z", "300", str(src), "--out", str(out)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode("ascii")

    sounds = HERE / "data" / "audio"
    if sounds.is_dir():
        shutil.rmtree(sounds)

    def sound(value, sid) -> str | None:
        """A source's `audio:`, a recording inside the project, copied to data/audio/."""
        if not value:
            return None
        src = proj / str(value)
        if not src.is_file():
            print(f"  recording not found, left out: {value}")
            return None
        sounds.mkdir(parents=True, exist_ok=True)
        name = sid + src.suffix.lower()
        shutil.copy2(src, sounds / name)
        return "data/audio/" + name

    def timed(value) -> list | None:
        """A recording's `lines:`, a JSON file of [seconds, text] pairs for the transcript beside the player."""
        src = proj / str(value) if value else None
        return json.loads(src.read_text(encoding="utf-8")) if src and src.is_file() else None

    for f in sorted((proj / "sources").glob("*.md")):
        if f.name.lower() == "readme.md":
            continue
        m, body = read_md(f)
        sid = str(m.get("id") or f.stem)
        sources[sid] = {k: v for k, v in {
            "title": m.get("title") or sid, "type": m.get("type"), "date": m.get("date"), "repository": m.get("repository"),
            "reference": m.get("reference"), "url": m.get("url"), "reliability": m.get("reliability"), "tr": translations({}, m),
            "tree": bool(str(m.get("reference") or "").lower().endswith(".ged")),
            "files": as_list(m.get("files")), "img": doc(m.get("image"), sid), "thumb": thumb(m.get("image"), sid), "audio": sound(m.get("audio"), sid), "who": (as_list(m.get("people")) or [None])[0] if m.get("audio") else None, "lines": timed(m.get("lines")), "dur": int(m["duration"]) if str(m.get("duration") or "").isdigit() else None, "n": len(as_list(m.get("people"))), "body": body.strip()[:1500],
        }.items() if v not in (None, "", [], False)}

    # photographs (family/media/groups/groups.json): a reduced copy of each, named from its own contents so the name
    # stays the same when the list is added to. They go on the pages of the people in them and in the Photographs tab.
    groups, gdir, gsrc = [], HERE / "data" / "groups", proj / "media" / "groups"
    if gdir.is_dir():
        shutil.rmtree(gdir)
    if (gsrc / "groups.json").is_file():
        import hashlib
        for g in json.loads((gsrc / "groups.json").read_text(encoding="utf-8")).get("photos", []):
            src = (proj / "media" / g["folder"] if g.get("folder") else gsrc) / g.get("file", "")
            if not src.is_file():
                print(f"  photograph not found, left out: {g.get('file')}")
                continue
            gdir.mkdir(parents=True, exist_ok=True)
            name = hashlib.sha1(src.read_bytes()).hexdigest()[:12] + ".jpg"
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "64", "-Z", "1300", str(src), "--out", str(gdir / name)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            groups.append({k: v for k, v in {"img": "data/groups/" + name, "title": g.get("title"), "date": g.get("date"), "people": g.get("people") or [],
                                             "theme": g.get("theme"), "place": g.get("place"), "others": g.get("others"), "where": g.get("where"), "order": g.get("order"), "by": g.get("by"),
                                             "byNote": g.get("by_note"), "note": g.get("caption"), "kind": g.get("kind")}.items() if v})

    data = {"project": cfg.get("project") or proj.name, "root": cfg.get("root"), "start": cfg.get("explorer_start"),
            "made": datetime.now().isoformat(timespec="minutes"),
            "kin": (CODE.parent / "VERSION").read_text(encoding="utf-8").strip() if (CODE.parent / "VERSION").exists() else None,
            "people": people, "groups": groups, "sources": sources, "leads": leads(proj / "leads.yaml"),
            "surnames": (json.loads((proj / "surnames.json").read_text(encoding="utf-8")).get("surnames", {})
                         if (proj / "surnames.json").exists() else {}),
            "places": (json.loads((proj / "places.json").read_text(encoding="utf-8")).get("places", [])
                       if (proj / "places.json").exists() else []),
            "records": (settings().get("records") or "en") if len(sys.argv) < 2 else "en",
            "words": {f.stem: json.loads(f.read_text(encoding="utf-8")).get("words", {}) for f in sorted((proj / "translations").glob("*.json"))}
                     if (proj / "translations").is_dir() else {},
            "jobs": (json.loads((proj / "jobs.json").read_text(encoding="utf-8")).get("classes", {})
                     if (proj / "jobs.json").exists() else {}),
            "towns": ([[t["name"], t["lat"], t["lon"], "|".join(t["match"])] for t in json.loads((proj / "gazetteer.json").read_text(encoding="utf-8"))["towns"]]
                      if (proj / "gazetteer.json").exists() else [])}
    out = HERE / "data" / "family.js"
    out.parent.mkdir(exist_ok=True)
    out.write_text("window.KIN_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                   encoding="utf-8")
    print(f"{len(people)} people, {len(sources)} sources, {len(data['leads'])} leads -> {out} "
          f"({out.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
