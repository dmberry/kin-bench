#!/usr/bin/env python3
"""Map positions for the towns the records name: reads family/towns.txt, writes family/gazetteer.json.

    python3 kin/tools/gazetteer.py       # fetch any position not yet held, and say what was not found

towns.txt lists each town with its Wikipedia title and the spellings in the records that mean it. Only the
titles are sent to Wikipedia: no names of people and no street addresses. Standard library only.

A line is: name | Wikipedia title | spellings, separated by ";". A spelling may be a regular expression.
Without a third part the name itself is the spelling; with one, "=" stands for the name. For example:

    York | York
    Hull | Kingston upon Hull | =;Kingston upon Hull;Kingston-upon-Hull
    Bø | no:Bø (Telemark) | =;Bö              a title in the Norwegian Wikipedia: a language code and a colon
    Nordgard | @59.41, 9.07                    a farm or hamlet with no article: its latitude and longitude

A position given by hand is taken again each time, so it can be corrected in towns.txt.
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kinpath import family  # noqa: E402

FAMILY = family()
OUT = FAMILY / "gazetteer.json"
LIST = FAMILY / "towns.txt"


def towns():
    if not LIST.exists():
        raise SystemExit(f"No {LIST}. Write one line for each town; see the top of this file.")
    for ln in LIST.read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        parts = [x.strip() for x in ln.split(" | ")]
        name, title = parts[0], parts[1]
        spell = parts[2].split(";") if len(parts) > 2 else ["="]
        yield name, title, [re.escape(name).replace("\\ ", " ") if s == "=" else s for s in spell]


FIXED = re.compile(r"@\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)$")
LANG = re.compile(r"([a-z]{2,3}):(.+)$")


def look_up(titles: list[str]) -> dict[str, tuple]:
    """Positions by title. "@59.41, 9.07" is a position given by hand; "no:Bø" is a title in another Wikipedia."""
    at, by_lang = {}, {}
    for t in titles:
        if m := FIXED.match(t):
            at[t] = (round(float(m[1]), 4), round(float(m[2]), 4))
        else:
            m = LANG.match(t)
            by_lang.setdefault(m[1] if m else "en", []).append((t, m[2].strip() if m else t))
    for lang, pairs in by_lang.items():
        for i in range(0, len(pairs), 40):
            batch = pairs[i:i + 40]
            q = urllib.parse.urlencode({"action": "query", "prop": "coordinates", "colimit": "max", "redirects": 1,
                                        "format": "json", "titles": "|".join(b for _, b in batch)})
            req = urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?" + q, headers={"User-Agent": "gazetteer-script/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)["query"]
            go = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in d.get(k, [])}
            pos = {p["title"]: p["coordinates"][0] for p in d["pages"].values() if p.get("coordinates")}
            for key, title in batch:
                u = title
                while u in go and go[u] != u:
                    u = go[u]
                if u in pos:
                    at[key] = (round(pos[u]["lat"], 4), round(pos[u]["lon"], 4))
    return at


def main() -> int:
    held = {}
    if OUT.exists():
        held = {t["title"]: (t["lat"], t["lon"]) for t in json.loads(OUT.read_text(encoding="utf-8"))["towns"]}
    held.update(look_up([t for _, t, _ in towns() if t not in held or FIXED.match(t)]))
    out = [{"name": n, "title": t, "lat": held[t][0], "lon": held[t][1], "match": m} for n, t, m in towns() if t in held]
    OUT.write_text(json.dumps({"about": "Positions from Wikipedia, by the gazetteer tool, from towns.txt. `match` holds regular expressions.",
                               "towns": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(out), "towns placed; no position found for:", ", ".join(t for _, t, _ in towns() if t not in held) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
