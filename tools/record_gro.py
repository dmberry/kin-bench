#!/usr/bin/env python3
"""Record one entry read from the GRO Online Index of births (a search made by a person at gro.gov.uk).

    python3 kin/tools/record_gro.py <person id> "<NAME AS INDEXED>" <MOTHER'S MAIDEN SURNAME> \
        <year> <M|J|S|D> "<DISTRICT>" <volume> <page> ["note"]

Writes a source file with a copy of the entry in sources/files/, adds the facts to the person's file,
raises the grades the entry supports, and adds a line to the day's research log. The index entry is a
record seen, so the registration is graded D. The mother's link is graded P where her surname agrees,
because the index gives a surname and no forename.
"""
import re
import string
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import family  # noqa: E402

FAMILY = family()
QUARTERS = {"M": "March", "J": "June", "S": "September", "D": "December"}


def main() -> int:
    if len(sys.argv) < 9:
        raise SystemExit(__doc__)
    pid, name, mother, year, q, district, vol, page = sys.argv[1:9]
    note = sys.argv[9] if len(sys.argv) > 9 else ""
    person = FAMILY / "people" / f"{pid}.md"
    text = person.read_text(encoding="utf-8")
    head, body = text[3:].split("\n---", 1)
    today = date.today().isoformat()
    quarter = QUARTERS[q.upper()]
    ref = f"{year} {q.upper()} quarter, {string.capwords(district)}, volume {vol.upper()}, page {page}"

    nums = [int(m.group(1)) for f in (FAMILY / "sources").glob("S*.md") if (m := re.fullmatch(r"S(\d+)", f.stem))]
    sid = f"S{max(nums) + 1:03d}"
    copy = f"sources/files/{today}_gro-birth-index_{pid}.txt"
    entry = (f"GRO Online Index, births (England and Wales). Search made by hand at gro.gov.uk on {today}.\n\n"
             f"Name: {name}\nMother's Maiden Surname: {mother}\n"
             f"GRO Reference: {year}  {q.upper()} Quarter in {district.upper()}  Volume {vol.upper()}  Page {page}\n")
    (FAMILY / copy).parent.mkdir(parents=True, exist_ok=True)
    (FAMILY / copy).write_text(entry, encoding="utf-8")
    (FAMILY / "sources" / f"{sid}.md").write_text(
        f"---\nid: {sid}\ntitle: \"GRO birth index, {year}: {name}, {string.capwords(district)} {vol.lower()} {page}\"\ntype: index\n"
        f"repository: General Register Office\nreference: \"{ref}\"\ndate: {year}\n"
        f"url: https://www.gro.gov.uk/gro/content/certificates/indexes_search.asp\naccessed: {today}\n"
        f"files: [{copy}]\npeople: [{pid}]\nreliability: index\n---\n"
        f"**Transcription:** {name}; mother's maiden surname {mother}; {quarter} quarter {year}; "
        f"{string.capwords(district)}; volume {vol.upper()}, page {page}.\n\n"
        "The GRO's own index, made from the registers. It gives the mother's maiden surname for every birth, "
        "which the older printed index (and FreeBMD) does not before the September quarter of 1911. It gives no "
        "forename for the mother and does not name the father. Free to search with an account; the search is "
        "made by a person, since the site's terms rule out automated searching.\n" + (f"\n{note}\n" if note else ""),
        encoding="utf-8")

    mid = re.search(r"(?m)^mother:\s*(\S+)", head)
    mother_file = FAMILY / "people" / f"{mid.group(1)}.md" if mid else None
    msur = mname = ""
    if mother_file and mother_file.is_file():
        mh = mother_file.read_text(encoding="utf-8")
        msur = (re.search(r'(?m)^surname:\s*"?(.*?)"?\s*$', mh) or [None, ""])[1]
        mname = (re.search(r'(?m)^name:\s*"?(.*?)"?\s*$', mh) or [None, ""])[1]
    agrees = bool(msur) and msur.strip().lower() == mother.strip().lower()

    rows = [f"| Born | registered {quarter} quarter {year}, {string.capwords(district)} district | D | {sid} | GRO birth index: "
            f"{name}, {ref}. Agrees with the date in the tree if the birth was registered within the usual six weeks |"]
    sur, _, given = name.partition(",")              # "STONE, BEN ABEL" -> "Ben Abel Stone"
    indexed = string.capwords((given + " " + sur).strip()) if given else string.capwords(name)
    rows.append(f"| Name variant | {indexed} (as indexed) | D | {sid} | The form of the name in the GRO birth index |")
    if agrees:
        rows.append(f"| Mother | {mname} | P | {sid} | The GRO birth index gives the mother's maiden surname as {mother.title()}, "
                    "which agrees with the tree. The index gives no forename |")
    else:
        rows.append(f"| Mother's maiden surname | {mother.title()} | D | {sid} | GRO birth index, {ref}"
                    + (f". The tree gives the mother as {mname}, which does not agree" if mname else "") + " |")

    lines = body.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|"))
    lines[last + 1:last + 1] = rows
    body = "\n".join(lines)
    finding = (f"- {today}: GRO birth index entry seen ({sid}): {name}, mother's maiden surname {mother}, {ref}."
               + (" The mother's surname agrees with the tree." if agrees else "") + (f" {note}" if note else ""))
    body = body.replace("## Findings\n", "## Findings\n" + finding + "\n", 1)

    def setkey(h, k, v):
        return re.sub(rf"(?m)^{k}:.*$", f"{k}: {v}", h) if re.search(rf"(?m)^{k}:", h) else h.rstrip("\n") + f"\n{k}: {v}"
    head = setkey(head, "birth_grade", "P")
    if agrees:
        head = setkey(head, "mother_grade", "P")
    if re.search(r"(?m)^grade:\s*F", head):
        head = setkey(head, "grade", "P")
    head = re.sub(r"(?m)^(sources:\s*\[.*?)\]", rf"\1, {sid}]", head, count=1)
    person.write_text("---" + head + "\n---" + body, encoding="utf-8")

    log = FAMILY / "research-log" / f"{today}-GRO.md"
    if not log.exists():
        log.write_text(f"---\ndate: {today}\nlead: GRO\nperson: {pid}\n---\nSearches of the GRO Online Index of births, made by "
                       "hand at gro.gov.uk.\n\n| # | Source | Query | Result |\n|---|---|---|---|\n", encoding="utf-8")
    n = sum(1 for ln in log.read_text(encoding="utf-8").splitlines() if re.match(r"\| \d+ ", ln)) + 1
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"| {n} | GRO Online Index, births | {pid}: {year}, {string.capwords(district)} | {name}; mother {mother}; {ref} ({sid}) |\n")
    print(f"{pid}: {sid} recorded. Mother's maiden surname {mother}" + (" agrees with the tree." if agrees else
          f" (tree has {mname or 'no mother'})."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
