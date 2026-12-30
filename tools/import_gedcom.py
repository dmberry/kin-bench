#!/usr/bin/env python3
"""Import a GEDCOM 5.5 / 5.5.1 file into a family's records.

    python3 kin/tools/import_gedcom.py family.ged --dry-run
    python3 kin/tools/import_gedcom.py family.ged --root "Eve Stone"

Writes people/<id>.md for every INDI record and sources/<id>.md for every SOUR
record, plus one source for the GEDCOM file itself. Everything is graded F
(family information): the tree is somebody's compilation and none of it has
been checked against a record here. Citations in the tree are carried over as
sources so the verifier and researchers can find and check them.

A second tree can be imported into the same project. A person already in the
project is recognised by the same full date of birth and first given name, and
the two records are merged: missing fields are filled, new facts and citations
are appended, nothing already there is changed. Sources with the same title are
shared. Importing the same file twice changes nothing unless --force is given,
and --force rewrites that file's people from scratch.

Standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

MONTHS = {m: i + 1 for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
APPROX = {"ABT", "ABOUT", "EST", "CAL", "CIR", "CIRCA", "C", "CA"}
RANGE = {"BEF", "AFT", "BET", "FROM", "TO", "INT"}
WORDS = {"ABT": "about", "ABOUT": "about", "EST": "estimated", "CAL": "calculated", "CIR": "about",
         "CIRCA": "about", "C": "about", "CA": "about", "BEF": "before", "AFT": "after", "BET": "between",
         "AND": "and", "FROM": "from", "TO": "to", "INT": "interpreted"}

EVENTS = {"BIRT": "Born", "CHR": "Baptised", "BAPM": "Baptised", "CONF": "Confirmed", "DEAT": "Died",
          "BURI": "Buried", "CREM": "Cremated", "RESI": "Residence", "ADDR": "Residence", "CENS": "Census",
          "EMIG": "Migration", "IMMI": "Migration", "NATU": "Naturalisation", "PROB": "Probate", "WILL": "Will",
          "GRAD": "Education", "RETI": "Retired", "ADOP": "Adopted", "EVEN": "Event", "FACT": "Fact",
          "MARR": "Married", "DIV": "Divorced", "OCCU": "Occupation", "RELI": "Religion", "NATI": "Nationality",
          "EDUC": "Education", "TITL": "Title", "DSCR": "Description",
          "_MILT": "Military", "_MILI": "Military", "_MSER": "Military"}
PREFIX = {"EMIG": "emigrated", "IMMI": "immigrated"}
DEATH_TAGS = {"DEAT", "BURI", "CREM", "PROB"}
HANDLED = set(EVENTS) | {"NAME", "SEX", "FAMC", "FAMS", "SOUR", "NOTE", "OBJE", "CHAN", "REFN", "RIN", "_UID"}
NOT_BIRTH = {"adopted", "foster", "sealing"}
FULL_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
UNION_KEYS = ("spouses", "sources", "gedcom_id")


# ---------------------------------------------------------------- reading
class Node:
    __slots__ = ("level", "xref", "tag", "value", "children")

    def __init__(self, level, xref, tag, value):
        self.level, self.xref, self.tag, self.value, self.children = level, xref, tag, value, []

    def all(self, tag):
        return [c for c in self.children if c.tag == tag]

    def first(self, tag):
        return next((c for c in self.children if c.tag == tag), None)

    def val(self, tag):
        c = self.first(tag)
        return c.value.strip() if c and c.value else ""


LINE = re.compile(r"^\s*(\d+)\s+(?:(@[^@\s]+@)\s+)?([A-Za-z0-9_]+)(?: (.*))?$")


def decode(raw: bytes) -> tuple[str, str]:
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", "replace"), "UTF-8"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16"), "UTF-16"
    try:
        return raw.decode("utf-8"), "UTF-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace"), "Windows-1252 (assumed; the file is not valid UTF-8)"


def parse(text: str) -> tuple[list[Node], int]:
    roots: list[Node] = []
    stack: list[Node] = []
    bad = 0
    for ln in text.splitlines():
        if not ln.strip():
            continue
        m = LINE.match(ln)
        if not m:
            bad += 1
            if stack:  # a wrapped line from a careless exporter: keep the text
                stack[-1].value = (stack[-1].value or "") + "\n" + ln.strip()
            continue
        level, xref, tag, value = int(m.group(1)), m.group(2), m.group(3).upper(), (m.group(4) or "")
        value = value.replace("@@", "@")
        while stack and stack[-1].level >= level:
            stack.pop()
        if tag in ("CONC", "CONT") and stack:
            stack[-1].value = (stack[-1].value or "") + ("" if tag == "CONC" else "\n") + value
            continue
        node = Node(level, xref, tag, value)
        if stack:
            stack[-1].children.append(node)
        else:
            roots.append(node)
        stack.append(node)
    return roots, bad


# ---------------------------------------------------------------- dates
def parse_date(raw: str) -> tuple[str | None, str]:
    """GEDCOM date -> (record date or None, readable form). Record dates: YYYY, YYYY-MM, YYYY-MM-DD, ~YYYY."""
    s = re.sub(r"@#[^@]*@", "", raw or "").strip()
    if not s:
        return None, ""
    up = s.upper().replace(".", " ")
    q = re.fullmatch(r"(?:(JAN-FEB-MAR|APR-MAY-JUN|JUL-AUG-SEP|OCT-NOV-DEC)|Q([1-4])|(MAR|JUN|SEP|DEC) Q(?:TR|UARTER)?)\s+(\d{4})", up.strip())
    if q:  # the quarters of the England and Wales civil registration indexes
        end = q.group(1)[-3:] if q.group(1) else ["MAR", "JUN", "SEP", "DEC"][int(q.group(2)) - 1] if q.group(2) else q.group(3)
        return f"~{q.group(4)}", f"{end.title()} quarter {q.group(4)}"
    tokens = up.split()
    shown = " ".join(WORDS.get(t, t.title() if t[:3] in MONTHS and t.isalpha() else t.lower() if t.isalpha() else t)
                     for t in tokens)
    if s.startswith("(") and not re.search(r"\d{4}", s):
        return None, s.strip("()")
    if re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s):
        return s, s
    fuzzy = bool(tokens) and (tokens[0] in APPROX or tokens[0] in RANGE)
    core = [t for t in tokens if t not in APPROX and t not in RANGE and t != "AND"]
    if not fuzzy and 1 <= len(core) <= 3:
        m = re.fullmatch(r"(\d{3,4})(?:/(\d{1,4}))?", core[-1])
        if m:
            year = int(m.group(1)) + (1 if m.group(2) else 0)  # 1723/24 is 1724 in the modern calendar
            mon = MONTHS.get(core[-2][:3]) if len(core) >= 2 and core[-2].isalpha() else None
            day = int(core[0]) if len(core) == 3 and core[0].isdigit() else None
            if len(core) == 1:
                return f"{year:04d}", shown
            if mon and len(core) == 2:
                return f"{year:04d}-{mon:02d}", shown
            if mon and day and 1 <= day <= 31:
                return f"{year:04d}-{mon:02d}-{day:02d}", shown
    years = re.findall(r"(?<!\d)(\d{4})(?!\d)", up)
    if years:  # ranges, dd/mm/yyyy and anything else with a year in it
        return f"~{years[0]}", shown
    return None, shown


def year_of(d: str | None) -> int | None:
    m = re.search(r"\d{4}", str(d or ""))
    return int(m.group(0)) if m else None


# ---------------------------------------------------------------- files
SAFE = re.compile(r"^[\w .,/()@+\-]*$")


def scalar(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    if (s == "" or not SAFE.match(s) or s.lower() in ("true", "false", "yes", "no", "null", "~")
            or re.fullmatch(r"-?\d+(\.\d+)?", s) or s.startswith(("-", " ")) or s.endswith(" ")):
        return json.dumps(s.replace("\\", "/"), ensure_ascii=False)
    return s


def item(v) -> str:
    out = scalar(v)
    if isinstance(v, str) and not out.startswith('"') and any(c in v for c in ",[]#"):
        out = json.dumps(v, ensure_ascii=False)
    return out


def frontmatter(meta: dict) -> str:
    lines = []
    for k, v in meta.items():
        if v is None or v == [] or v == "":
            continue
        lines.append(f"{k}: [" + ", ".join(item(x) for x in v) + "]" if isinstance(v, list) else f"{k}: {scalar(v)}")
    return "---\n" + "\n".join(lines) + "\n---\n"


def _unquote(v: str):
    v = v.strip()
    if v.startswith('"'):
        try:
            return json.loads(v)
        except ValueError:
            return v.strip('"')
    if v in ("null", "~", ""):
        return None
    if v in ("true", "false"):
        return v == "true"
    return v.strip("'")


def read_file(path: Path) -> tuple[dict, str]:
    """Frontmatter and body of a file written by this script (flat keys, inline lists)."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---") or "\n---" not in text:
        return {}, text
    head, rest = text[3:].split("\n---", 1)
    body = rest.split("\n", 1)[1] if "\n" in rest else ""
    meta: dict = {}
    for ln in head.splitlines():
        if ":" not in ln or ln.lstrip().startswith(("#", "-")):
            continue
        k, v = ln.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k.strip()] = [_unquote(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"|[^,]+', v[1:-1]) if x.strip()]
        else:
            meta[k.strip()] = _unquote(v)
    return meta, body


def as_list(v) -> list:
    return [] if v is None else v if isinstance(v, list) else [v]


def one_line(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def cell(s: str) -> str:
    return one_line(s).replace("|", "/")


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def first_slug(name: str) -> str:
    return slug((name or "").split()[0]) if (name or "").split() else ""


# ---------------------------------------------------------------- import
def split_name(node: Node | None) -> tuple[str, str, str]:
    """-> (given, surname, full)"""
    if node is None:
        return "", "", ""
    raw = one_line(node.value)
    m = re.match(r"^(.*?)/(.*?)/(.*)$", raw)
    if m:
        given, surname, suffix = (x.strip() for x in m.groups())
    else:
        given, surname, suffix = node.val("GIVN"), node.val("SURN"), ""
        if not (given or surname):
            parts = raw.split()
            given, surname = " ".join(parts[:-1]), (parts[-1] if parts else "")
    full = one_line(" ".join(x for x in (given, surname, suffix) if x))
    return given, surname, full


def find_project(start: Path) -> Path:
    for cand in [start, *start.parents]:
        for repo in (cand, cand.parent):
            if (repo / "family" / "people").is_dir() and ((repo / "kin.yaml").exists() or (repo / "family" / "kintrace.yaml").exists()):
                return repo / "family"
    raise SystemExit("No family repository found (the folder that holds kin.yaml and family/). Pass --project <family folder>.")


def run(a) -> int:
    ged = Path(a.gedcom).expanduser().resolve()
    proj = Path(a.project).expanduser().resolve() if a.project else find_project(Path.cwd().resolve())
    text, encoding = decode(ged.read_bytes())
    roots, bad_lines = parse(text)
    head = next((r for r in roots if r.tag == "HEAD"), Node(0, None, "HEAD", ""))
    declared = head.val("CHAR")
    indis = {r.xref: r for r in roots if r.tag == "INDI" and r.xref}
    fams = {r.xref: r for r in roots if r.tag == "FAM" and r.xref}
    sours = {r.xref: r for r in roots if r.tag == "SOUR" and r.xref}
    repos = {r.xref: r for r in roots if r.tag == "REPO" and r.xref}
    notes = {r.xref: r for r in roots if r.tag == "NOTE" and r.xref}
    subm = next((r for r in roots if r.tag == "SUBM"), None)
    warnings: list[str] = []
    if declared.upper() == "ANSEL" and re.search(r"[^\x00-\x7f]", text):
        warnings.append("The file declares ANSEL encoding; accented letters may have come out wrong.")
    if bad_lines:
        warnings.append(f"{bad_lines} lines were not valid GEDCOM and were joined to the line before them.")

    # --- families
    fam_info = {}
    child_fams: dict[str, list[str]] = {}
    spouse_fams: dict[str, list[str]] = {}
    for fx, f in fams.items():
        h, w = f.val("HUSB"), f.val("WIFE")
        kids = [c.value.strip() for c in f.all("CHIL") if c.value.strip() in indis]
        fam_info[fx] = {"husb": h if h in indis else None, "wife": w if w in indis else None, "kids": kids, "node": f}
        for k in kids:
            child_fams.setdefault(k, []).append(fx)
        for s in (h, w):
            if s in indis:
                spouse_fams.setdefault(s, []).append(fx)
    for ix, n in indis.items():  # files that only link from the person's side
        for c in n.all("FAMC"):
            fx = c.value.strip()
            if fx in fam_info and fx not in child_fams.get(ix, []):
                child_fams.setdefault(ix, []).append(fx)
                fam_info[fx]["kids"].append(ix)
        for c in n.all("FAMS"):
            fx = c.value.strip()
            if fx in fam_info and fx not in spouse_fams.get(ix, []):
                spouse_fams.setdefault(ix, []).append(fx)

    def birth_family(ix: str) -> str | None:
        fxs = child_fams.get(ix, [])
        pedi = {c.value.strip(): c.val("PEDI").lower() for c in indis[ix].all("FAMC")}
        return next((f for f in fxs if pedi.get(f, "") not in NOT_BIRTH), fxs[0] if fxs else None)

    # --- basic facts per person
    info: dict[str, dict] = {}
    unparsed: list[str] = []

    def dated(ev: Node) -> tuple[str | None, str]:
        raw = ev.val("DATE")
        d, shown = parse_date(raw)
        if raw and d is None:
            unparsed.append(raw)
        return d, shown

    for ix, n in indis.items():
        names = n.all("NAME")
        given, surname, full = split_name(names[0] if names else None)
        sex = n.val("SEX")[:1].upper()
        p = {"given": given, "surname": surname, "name": full or "Unknown", "sex": sex if sex in ("M", "F") else "",
             "birth": None, "death": None, "dead": any(n.first(t) is not None for t in DEATH_TAGS)}
        for tag, key in (("BIRT", "birth"), ("CHR", "birth"), ("BAPM", "birth"), ("DEAT", "death"), ("BURI", "death")):
            if p[key]:
                continue
            for ev in n.all(tag):
                d, _ = dated(ev)
                if d:
                    exact = tag in ("BIRT", "DEAT")
                    p[key] = (d if exact else "~" + str(year_of(d)), ev.val("PLAC") if exact else "")
                    break
        info[ix] = p
    unparsed.clear()  # counted again when the facts are written

    # --- estimated birth years, for people the tree gives no dates for (used only to decide `living`)
    est = {ix: year_of(p["birth"][0]) for ix, p in info.items() if p["birth"]}
    for _ in range(40):
        changed = False
        for ix in indis:
            if ix in est:
                continue
            kids = [est[k] for fx in spouse_fams.get(ix, []) for k in fam_info[fx]["kids"] if k in est]
            bf = birth_family(ix)
            pars = [est[x] for x in ((fam_info[bf]["husb"], fam_info[bf]["wife"]) if bf else ()) if x in est]
            sps = [est[x] for fx in spouse_fams.get(ix, []) for x in (fam_info[fx]["husb"], fam_info[fx]["wife"])
                   if x and x != ix and x in est]
            guess = min(kids) - 28 if kids else max(pars) + 28 if pars else sps[0] if sps else None
            if guess:
                est[ix] = guess
                changed = True
        if not changed:
            break
    cutoff = date.today().year - 100
    undated = 0
    for ix, p in info.items():
        if p["dead"]:
            p["living"] = False
        elif ix in est:
            p["living"] = est[ix] > cutoff
        else:
            p["living"] = True  # nothing to date this person by: hidden from public exports until someone checks
            undated += 1

    # --- people already in the project
    people_dir = proj / "people"
    have: dict[str, tuple[dict, str]] = {}
    by_gid: dict[str, str] = {}
    by_dob: dict[tuple[str, str], str] = {}
    for f in (sorted(people_dir.glob("*.md")) if people_dir.is_dir() else []):
        if f.name.lower() == "readme.md" or f.name.startswith(("_", ".")):
            continue
        meta, body = read_file(f)
        have[f.stem] = (meta, body)
        for g in as_list(meta.get("gedcom_id")):
            by_gid[str(g)] = f.stem
        if FULL_DATE.fullmatch(str(meta.get("birth_date") or "")):
            by_dob[(str(meta["birth_date"]), first_slug(str(meta.get("name") or "")))] = f.stem

    # --- ids
    ids: dict[str, str] = {}
    status: dict[str, str] = {}  # new | same (this file imported before) | merge (same person from another tree)
    used: set[str] = set(have)
    claimed: set[str] = set()
    for ix, p in info.items():
        gid = ix.strip("@")
        dob = p["birth"][0] if p["birth"] else ""
        hit = by_gid.get(gid)
        kind = "same"
        if not hit and FULL_DATE.fullmatch(dob):
            hit, kind = by_dob.get((dob, first_slug(p["given"]))), "merge"
        if hit and hit not in claimed:
            ids[ix], status[ix] = hit, kind
            claimed.add(hit)
    for ix, p in info.items():
        if ix in ids:
            continue
        first = p["given"].split()[0] if p["given"] else ""
        yr = year_of(p["birth"][0]) if p["birth"] else None
        base = "-".join(x for x in (slug(p["surname"]) or "unknown", slug(first) or "unknown", str(yr) if yr else "") if x)
        pid, n = base, 1
        while pid in used:
            n += 1
            pid = f"{base}-{n}"
        used.add(pid)
        ids[ix], status[ix] = pid, "new"

    # --- sources
    src_dir = proj / "sources"
    taken, earlier, by_title, earlier_tree = [], {}, {}, None
    for f in (sorted(src_dir.glob("S*.md")) if src_dir.is_dir() else []):
        if not (m := re.fullmatch(r"S(\d+)", f.stem)):
            continue
        taken.append(int(m.group(1)))
        meta, _ = read_file(f)
        gids = [str(g) for g in as_list(meta.get("gedcom_id"))]
        for g in gids:
            earlier["@" + g + "@"] = f.stem
        if gids and meta.get("title"):
            by_title.setdefault(str(meta["title"]), f.stem)
        elif not gids and str(meta.get("reference") or "") == ged.name:
            earlier_tree = f.stem
    counter = max(taken, default=0)

    def next_sid() -> str:
        nonlocal counter
        counter += 1
        return f"S{counter:03d}"

    def source_title(sx: str) -> str:
        s = sours[sx]
        return one_line(s.val("TITL") or s.val("ABBR") or s.value)[:160] or f"Untitled source {sx.strip('@')}"

    tree_sid = earlier_tree or next_sid()
    sids: dict[str, str] = {}
    shared_sources: set[str] = set()  # sources another tree already brought in under the same title
    for sx in sours:
        if sx in earlier:
            sids[sx] = earlier[sx]
        elif source_title(sx) in by_title:
            sids[sx] = by_title[source_title(sx)]
            shared_sources.add(sx)
        else:
            sids[sx] = next_sid()
            by_title[source_title(sx)] = sids[sx]
    src_people: dict[str, set[str]] = {s: set() for s in sids.values()}
    citations: dict[str, dict[tuple, str]] = {}

    def cite(node: Node, pid: str) -> tuple[list[str], str]:
        """Citations under a name, an event or a person -> (source ids, text for the 'Where found' cell)."""
        got, where = [], []
        for s in node.all("SOUR"):
            ref = s.value.strip()
            if ref in sids:
                sid = sids[ref]
                src_people[sid].add(pid)
                if sid not in got:
                    got.append(sid)
                page = one_line(s.val("PAGE"))
                if page:
                    where.append(f"{sid}: {page}")
                data = s.first("DATA")
                said = "; ".join(one_line(x) for x in (data.val("TEXT") if data is not None else "").splitlines() if x.strip())
                links = " ".join([data.val("WWW") if data is not None else ""] + [c.value for c in s.all("NOTE")])
                url = re.search(r"https?://\S+", html.unescape(links))
                line = sid + (f", {page}" if page else "")
                if said:
                    line += f". As indexed: {said}"
                if url:
                    line += f". <{url.group(0)}>"
                if page or said or url:
                    citations.setdefault(pid, {}).setdefault((sid, page, said), line)
            elif ref:
                where.append(f"tree cites: {one_line(ref)}")
        return got, "; ".join(where)

    def note_text(node: Node) -> list[str]:
        out = []
        for c in node.all("NOTE"):
            v = c.value.strip()
            out.append(html.unescape(notes[v].value.strip() if v in notes else v))
        return [x for x in out if x]

    # --- people
    skipped_tags: Counter = Counter()
    media = sum(1 for n in indis.values() for c in n.children if c.tag == "OBJE")
    files: dict[Path, str] = {}
    counts = Counter()
    merged_names: list[str] = []
    unchecked = "As given in the family tree; not checked against a record"
    head_src = head.first("SOUR")
    tree_name = head_src.val("_TREE") if head_src is not None else ""
    for ix, n in indis.items():
        p, pid = info[ix], ids[ix]
        if status[ix] == "same" and not a.force:
            counts["left alone"] += 1
            for c in n.children:  # still count citations, so the shared sources keep their people lists
                if c.tag in EVENTS or c.tag == "NAME":
                    cite(c, pid)
            cite(n, pid)
            continue
        rows: list[list] = []
        findings: list[str] = []
        all_sources: list[str] = []

        def add(fact: str, value: str, node: Node | None = None):
            got, where = cite(node, pid) if node is not None else ([], "")
            for s in got:
                if s not in all_sources:
                    all_sources.append(s)
            value = cell(value)
            for r in rows:
                if r[0] == fact and r[1] == value:  # the same statement twice: keep one row, pool the citations
                    r[2] = [*r[2], *[s for s in got if s not in r[2]]]
                    r[3] = [*r[3], *[w for w in ([where] if where else []) if w not in r[3]]]
                    return
            rows.append([fact, value, got, [where] if where else []])

        bf = birth_family(ix)
        father = mother = None
        if bf:
            for slot, px in (("father", fam_info[bf]["husb"]), ("mother", fam_info[bf]["wife"])):
                if not px:
                    continue
                role = {"M": "father", "F": "mother"}.get(info[px]["sex"], slot)
                if (role == "father" and father) or (role == "mother" and mother):
                    role = "mother" if role == "father" else "father"
                if role == "father":
                    father = px
                else:
                    mother = px
        for c in n.all("FAMC"):
            if c.val("PEDI").lower() in NOT_BIRTH and c.value.strip() in fam_info:
                f = fam_info[c.value.strip()]
                who = " and ".join(info[x]["name"] for x in (f["husb"], f["wife"]) if x)
                findings.append(f"The tree records a {c.val('PEDI').lower()} family: {who or 'parents not named'}.")

        names = n.all("NAME")
        person_sources: list[str] = []
        for nm in names:
            person_sources += cite(nm, pid)[0]
        for extra in names[1:]:
            _, _, alt = split_name(extra)
            if alt and alt != p["name"]:
                kind = extra.val("TYPE")
                add("Name variant", alt + (f" ({kind})" if kind else ""))
        nick = names[0].val("NICK") if names else ""
        if nick:
            add("Name variant", f"{nick} (nickname)")

        occupation = religion = None
        for c in n.children:
            if c.tag in EVENTS:
                d, shown = dated(c)
                value = "" if c.value.strip().upper() == "Y" else c.value.strip()
                fact = (c.val("TYPE") or EVENTS[c.tag]) if c.tag in ("EVEN", "FACT") else EVENTS[c.tag]
                bits = [PREFIX.get(c.tag, ""), value, shown, c.val("PLAC")]
                addr = c.first("ADDR")
                if addr is not None and not c.val("PLAC"):
                    bits.append(", ".join(x for x in [addr.value.strip(), addr.val("CITY"), addr.val("CTRY")] if x))
                if c.val("AGE"):
                    bits.append(f"aged {c.val('AGE')}")
                if c.val("CAUS"):
                    bits.append(f"cause: {c.val('CAUS')}")
                text = ", ".join(one_line(b) for b in bits if b)
                if text:
                    add(fact, text, c)
                elif c.tag in DEATH_TAGS:
                    add(fact, "date and place not given", c)
                else:
                    cite(c, pid)
                if c.tag == "OCCU" and value and not occupation:
                    occupation = one_line(value)
                if c.tag == "RELI" and value and not religion:
                    religion = one_line(value)
                for t in note_text(c):
                    findings.append(f"Note on {fact.lower()} in the tree: {one_line(t)}")
            elif c.tag not in HANDLED:
                skipped_tags[c.tag] += 1

        if father:
            add("Father", info[father]["name"])
        if mother:
            add("Mother", info[mother]["name"])
        spouses = []
        for fx in spouse_fams.get(ix, []):
            f = fam_info[fx]
            other = next((x for x in (f["husb"], f["wife"]) if x and x != ix), None)
            if other and ids[other] not in spouses:
                spouses.append(ids[other])
            partner = info[other]["name"] if other else "spouse not named"
            marr = f["node"].all("MARR")
            for ev in marr:
                d, shown = dated(ev)
                add("Married", ", ".join(x for x in [shown, ev.val("PLAC"), f"to {partner}"] if x), ev)
            if not marr and other:
                add("Spouse", partner)
            for ev in f["node"].all("DIV"):
                d, shown = dated(ev)
                add("Divorced", ", ".join(x for x in [shown, f"from {partner}"] if x), ev)
            for t in note_text(f["node"]):
                findings.append(f"Note on the family with {partner}: {one_line(t)}")

        person_sources += cite(n, pid)[0]
        for s in person_sources:
            if s not in all_sources:
                all_sources.append(s)
        person_notes = note_text(n)

        meta = {"id": pid, "name": p["name"], "surname": p["surname"] or None, "sex": p["sex"] or None}
        if p["birth"]:
            meta.update(birth_date=p["birth"][0], birth_place=p["birth"][1] or None, birth_grade="F")
        if p["death"]:
            meta.update(death_date=p["death"][0], death_place=p["death"][1] or None, death_grade="F")
        if father:
            meta.update(father=ids[father], father_grade="F")
        if mother:
            meta.update(mother=ids[mother], mother_grade="F")
        meta.update(spouses=spouses, living=p["living"], occupation=occupation, religion=religion, grade="F",
                    sources=[tree_sid] + all_sources, gedcom_id=[ix.strip("@")])

        fact_lines = []
        for fact, value, got, where in rows:
            why = "; ".join(where)
            why = (why + "; " if why else "") + ("cited in the tree, not checked here" if got else unchecked)
            fact_lines.append(f"| {fact} | {value} | F | {', '.join(got) or tree_sid} | {cell(why)} |")
        finding_lines = [f"- Imported from the family tree file `{ged.name}` ({tree_sid}). "
                         "Nothing from it has been checked against a record yet."]
        finding_lines += [f"- {x}" for x in findings]
        finding_lines += [f"- Tree citation: {line}" for line in citations.get(pid, {}).values()]
        note_lines = [t.strip() for t in person_notes]
        path = people_dir / f"{pid}.md"

        if status[ix] == "merge":
            old_meta, old_body = have[pid]
            for k, v in meta.items():
                if k in UNION_KEYS:
                    old_meta[k] = as_list(old_meta.get(k)) + [x for x in as_list(v) if x not in as_list(old_meta.get(k))]
                elif old_meta.get(k) in (None, "", []) and v not in (None, "", []):
                    old_meta[k] = v
            if old_meta.get("father") and not old_meta.get("father_grade"):
                old_meta["father_grade"] = "F"
            if old_meta.get("mother") and not old_meta.get("mother_grade"):
                old_meta["mother_grade"] = "F"
            def key(ln):
                return [x.strip() for x in ln.split("|")[1:3]]
            old_keys = [key(ln) for ln in old_body.splitlines() if ln.startswith("|")]
            new_facts = [ln for ln in fact_lines if key(ln) not in old_keys]
            new_findings = [ln for ln in finding_lines + note_lines if ln not in old_body]
            lines = old_body.splitlines()
            table_end = max((i for i, ln in enumerate(lines) if ln.startswith("|")), default=None)
            if table_end is None:
                lines = ["## Facts", "| Fact | Value | Grade | Source | Where found / why |", "|---|---|---|---|---|",
                         *new_facts, "", *lines]
            else:
                lines[table_end + 1:table_end + 1] = new_facts
            oq = next((i for i, ln in enumerate(lines) if ln.strip() == "## Open questions"), len(lines))
            lines[oq:oq] = new_findings + [""]
            files[path] = frontmatter(old_meta) + "\n".join(lines).rstrip("\n") + "\n"
            counts["merged"] += 1
            merged_names.append(f"{p['name']} ({pid})")
        else:
            body = ["## Facts", "| Fact | Value | Grade | Source | Where found / why |", "|---|---|---|---|---|"]
            body += fact_lines + ["", "## Story", "", "## Findings"] + finding_lines
            if note_lines:
                body += ["", "### Notes carried over from the tree", "", "\n\n".join(note_lines)]
            body += ["", "## Open questions", ""]
            files[path] = frontmatter(meta) + "\n".join(body)
            counts["rewritten" if status[ix] == "same" else "new"] += 1

    # --- source files
    who = subm.val("NAME").replace("/", "").strip() if subm is not None else ""
    soft = (head_src.val("NAME") or head_src.value.strip()) if head_src is not None else ""
    tree_date, _ = parse_date(head.val("DATE"))
    title = (f"{tree_name} ({soft or 'family tree file'})" if tree_name
             else f"Family tree compiled by {who}" if who and "ancestry" not in who.lower() else f"Family tree file {ged.name}")
    tree_meta = {"id": tree_sid, "title": title, "type": "other", "repository": "Family papers",
                 "reference": ged.name, "date": tree_date, "accessed": date.today().isoformat(),
                 "reliability": "secondary"}
    tree_body = (f"A GEDCOM file, `{ged.name}`" + (f", exported from {soft}" if soft else "") + ". "
                 f"It holds {len(indis)} people, {len(fams)} families and {len(sours)} source records. "
                 "It is a compiled tree, so each statement in it stands as family information until it is "
                 "checked against the record it rests on.\n")
    if not earlier_tree or a.force:
        files[src_dir / f"{tree_sid}.md"] = frontmatter(tree_meta) + tree_body
    kinds = (("census", "census"), ("1939", "census"), ("baptism", "baptism"), ("christening", "baptism"),
             ("marriage", "marriage"), ("banns", "marriage"), ("burial", "death"), ("death", "death"),
             ("probate", "other"), ("birth", "civil-birth"), ("newspaper", "newspaper"), ("index", "index"))
    patched_sources = 0
    for sx, s in sours.items():
        sid = sids[sx]
        path = src_dir / f"{sid}.md"
        if (sx in earlier and not a.force) or sx in shared_sources:
            if path.exists() and src_people[sid]:  # already in the project: only widen its list of people
                meta, body = read_file(path)
                both = as_list(meta.get("people")) + sorted(x for x in src_people[sid] if x not in as_list(meta.get("people")))
                if both != as_list(meta.get("people")):
                    meta["people"] = both
                    files[path] = frontmatter(meta) + body
                    patched_sources += 1
            continue
        if path in files:  # two records with one title in this file
            continue
        repo = s.first("REPO")
        repo_name = ""
        if repo is not None:
            r = repos.get(repo.value.strip())
            repo_name = (r.val("NAME") if r is not None else repo.value.strip()) or ""
        url = re.search(r"https?://\S+", html.unescape("\n".join(c.value for c in s.children)))
        meta = {"id": sid, "title": source_title(sx),
                "type": next((k for w, k in kinds if w in source_title(sx).lower()), "other"),
                "repository": one_line(repo_name) or None,
                "reference": one_line(repo.val("CALN")) if repo is not None and repo.val("CALN") else None,
                "url": url.group(0).rstrip(".,)") if url else None,
                "people": sorted(src_people[sid]), "reliability": "derivative", "gedcom_id": [sx.strip("@")]}
        parts = [f"Source record carried over from the family tree ({tree_sid}). The record itself has not been seen here.\n"]
        for tag, label in (("AUTH", "Author"), ("PUBL", "Publication"), ("TEXT", "Text given in the tree")):
            if s.val(tag):
                parts.append(f"**{label}:** {html.unescape(s.val(tag))}\n")
        for t in note_text(s):
            parts.append(f"**Note:** {t}\n")
        files[path] = frontmatter(meta) + "\n".join(parts)
        counts["new sources"] += 1

    # --- root
    root_id = None
    if a.root:
        want = a.root.strip()
        hits = sorted({ids[ix] for ix, p in info.items()
                       if want in (ix, ix.strip("@"), ids[ix]) or want.lower() in p["name"].lower()})
        if len(hits) == 1:
            root_id = hits[0]
        else:
            warnings.append(f"--root {want!r} matched {len(hits)} people" + (": " + ", ".join(hits[:8]) if hits else "") + ". Root not set.")

    # --- write
    if not a.dry_run:
        for path, content in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        if root_id:
            cfg = proj.parent / "kin.yaml" if (proj.parent / "kin.yaml").exists() or not (proj / "kintrace.yaml").exists() else proj / "kintrace.yaml"
            txt = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
            new, n = re.subn(r"(?m)^root:[ \t]*\S+", f"root: {root_id}", txt, count=1)
            cfg.write_text(new if n else f"root: {root_id}\n" + txt, encoding="utf-8")

    # --- report
    years = [y for y in (year_of(p["birth"][0]) for p in info.values() if p["birth"]) if y]
    print(f"{'DRY RUN: ' if a.dry_run else ''}{ged.name} -> {proj}")
    print(f"  encoding          {encoding}" + (f" (file declares {declared})" if declared else ""))
    print(f"  people in file    {len(indis)}  ({sum(1 for p in info.values() if p['living'])} marked living, "
          f"{undated} of them because the tree gives nothing to date them by)")
    print(f"  people files      {counts['new']} new, {counts['merged']} merged into a person already here, "
          f"{counts['left alone']} imported before and left alone" + (f", {counts['rewritten']} rewritten" if counts['rewritten'] else ""))
    print(f"  families          {len(fams)}")
    print(f"  sources           {len(sours)} in file: {counts['new sources']} new, {len(shared_sources)} shared with a "
          f"tree already here, {patched_sources} people lists widened; tree itself is {tree_sid}")
    if years:
        print(f"  birth years       {min(years)} to {max(years)}")
    if merged_names:
        print("  merged            " + "; ".join(merged_names))
    if root_id:
        print(f"  root              {root_id}")
    if media:
        print(f"  media             {media} photo or document links in the tree; the files are not inside a GEDCOM")
    if unparsed:
        print(f"  dates not read    {len(unparsed)}: " + "; ".join(repr(k) for k, _ in Counter(unparsed).most_common(12)))
    if skipped_tags:
        print("  tags not imported " + ", ".join(f"{t} x{n}" for t, n in skipped_tags.most_common(15)))
    for w in warnings:
        print(f"  WARNING           {w}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Import a GEDCOM file into a family's records.")
    ap.add_argument("gedcom", help="path to the .ged file")
    ap.add_argument("--project", help="the family's records folder (default: family/ in the repository this is run in)")
    ap.add_argument("--root", help="the person the tree starts from: a name, a GEDCOM id (I12) or a person id")
    ap.add_argument("--dry-run", action="store_true", help="report what would be written, write nothing")
    ap.add_argument("--force", action="store_true",
                    help="rewrite from scratch the people and sources this same file created before")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
