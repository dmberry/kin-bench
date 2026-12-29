#!/usr/bin/env python3
"""Record one entry read from the GRO Online Index of deaths (a search made by a person at gro.gov.uk).

    python3 kin/tools/record_gro_death.py <person id> "<NAME AS INDEXED>" <age> <year> <M|J|S|D> \
        "<DISTRICT>" <volume> <page> ["why this is the person"]

Writes a source file with a copy of the entry, adds a Died row to the person's file (graded P: the
index gives a name, an age and a district, and the match to this person is a judgement), sets the
death year where the file has none or only an approximate one, and adds a line to the day's log.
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
if len(sys.argv) < 9:
    raise SystemExit(__doc__)
pid, name, age, year, q, district, vol, page = sys.argv[1:9]
why = sys.argv[9] if len(sys.argv) > 9 else ""
person = FAMILY / "people" / f"{pid}.md"
head, body = person.read_text(encoding="utf-8")[3:].split("\n---", 1)
today, quarter, dist = date.today().isoformat(), QUARTERS[q.upper()], string.capwords(district)
ref = f"{year} {q.upper()} quarter, {dist}, volume {vol.upper()}, page {page}"
nums = [int(m.group(1)) for f in (FAMILY / "sources").glob("S*.md") if (m := re.fullmatch(r"S(\d+)", f.stem))]
sid = f"S{max(nums) + 1:03d}"
copy = f"sources/files/{today}_gro-death-index_{pid}.txt"
(FAMILY / copy).write_text(f"GRO Online Index, deaths (England and Wales). Search made by hand at gro.gov.uk on {today}.\n\n"
                           f"Name: {name}\nAge at Death (in years): {age}\n"
                           f"GRO Reference: {year}  {q.upper()} Quarter in {district.upper()}  Volume {vol.upper()}  Page {page}\n", encoding="utf-8")
(FAMILY / "sources" / f"{sid}.md").write_text(
    f"---\nid: {sid}\ntitle: \"GRO death index, {year}: {name}, age {age}, {dist} {vol.lower()} {page}\"\ntype: index\n"
    f"repository: General Register Office\nreference: \"{ref}\"\ndate: {year}\n"
    f"url: https://www.gro.gov.uk/gro/content/certificates/indexes_search.asp\naccessed: {today}\n"
    f"files: [{copy}]\npeople: [{pid}]\nreliability: index\n---\n"
    f"**Transcription:** {name}; age at death {age}; {quarter} quarter {year}; {dist}; volume {vol.upper()}, page {page}.\n\n"
    "The GRO's own index of deaths, which gives the age at death. It names no parish, cause, spouse or informant; "
    "those are on the certificate, a paid order. Searched by a person: the site's terms rule out automated searching.\n"
    + (f"\n{why}\n" if why else ""), encoding="utf-8")
born = int(year) - int(age)
lines = body.split("\n")
last = max(i for i, ln in enumerate(lines) if ln.startswith("|"))
lines.insert(last + 1, f"| Died | registered {quarter} quarter {year}, {dist} district, aged {age} | P | {sid} | GRO death index: {name}, age {age}, {ref}. "
                       f"An age of {age} gives a birth about {born - 1} or {born}" + (f". {why}" if why else "") + " |")
body = "\n".join(lines).replace("## Findings\n", f"## Findings\n- {today}: death found in the GRO death index ({sid}): {name}, aged {age}, {ref}." + (f" {why}" if why else "") + "\n", 1)
m = re.search(r'(?m)^death_date:\s*"?([^"\n]*)"?', head)
if not m or m.group(1).startswith("~") or not m.group(1).startswith(year):
    head = re.sub(r"(?m)^death_date:.*$", f"death_date: {year}", head) if m else head.rstrip("\n") + f"\ndeath_date: {year}"
head = re.sub(r"(?m)^death_grade:.*$", "death_grade: P", head) if re.search(r"(?m)^death_grade:", head) else head.rstrip("\n") + "\ndeath_grade: P"
if not re.search(r"(?m)^death_place:", head):
    head = head.rstrip("\n") + f"\ndeath_place: {dist} registration district"
head = re.sub(r"(?m)^living:.*$", "living: false", head)
head = re.sub(r"(?m)^(sources:\s*\[.*?)\]", rf"\1, {sid}]", head, count=1)
person.write_text("---" + head + "\n---" + body, encoding="utf-8")
log = FAMILY / "research-log" / f"{today}-GRO.md"
if not log.exists():
    log.write_text(f"---\ndate: {today}\nlead: GRO\nperson: {pid}\n---\nSearches of the GRO Online Index, made by hand at gro.gov.uk.\n\n| # | Source | Query | Result |\n|---|---|---|---|\n", encoding="utf-8")
with log.open("a", encoding="utf-8") as fh:
    fh.write(f"| D | GRO Online Index, deaths | {pid}: {year}, {dist} | {name}; age {age}; {ref} ({sid}) |\n")
print(f"{pid}: {sid} recorded, died {year} aged {age}")
