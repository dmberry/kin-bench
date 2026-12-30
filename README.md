# Kin bench

A framework for a family tree kept as plain files: tools that build and check the records, an explorer
that reads them in the browser, and a way to share the tree on the web behind a passphrase.

This repository holds code only. A family's records live in a repository of their own, which is private,
and use this one as a folder inside it.

## A family repository

```
stone-tree/             private
  family/               the records: people/, sources/, media/, and the agents' rules in CLAUDE.md
  kin/                  this framework, as a git submodule
  kin.yaml              settings: the family's title, the starting people, languages, where its shared page is
  card.png              optional: the picture a link to the shared page shows (1200 by 630)
  share                 runs kin/share
  PHOTOS_TO_BE_IMPORTED/
  _local/               made by the export: the explorer with the family's data. Never committed
```

A family repository is named `<family name>-tree`, for example `stone-tree`, and its site's folder
`<family name>-site`. The `title` in `kin.yaml` ends in "family" ("The Stone family"): the card a link shows
adds "tree" to it.

To start one:

```
mkdir stone-tree && cd stone-tree && git init
git submodule add https://github.com/dmberry/kin-bench kin
cp kin/template/kin.yaml kin/template/share . && cp kin/template/gitignore .gitignore
cp -R kin/template/PHOTOS_TO_BE_IMPORTED kin/template/family .
```

then edit `kin.yaml` (`project:`, `root:`, the person relationships are counted from, and `start:`, the person
the explorer opens on). `family/CLAUDE.md` is what the research agents read. It brings in the framework's
shared rules (`rules/agents.md`, with the format of the records) by the line `@../kin/rules/agents.md`, and
adds what holds for the family alone. Updating the framework updates the shared rules for every family. Keep the repository private:
`share` refuses to push one that GitHub reports as public.

A repository set up earlier with kintrace keeps working. `python3 kin/tools/migrate_from_kintrace.py` moves it
onto this format: the settings from `family/kintrace.yaml` go into `kin.yaml`, and kintrace's own files are
moved into `_tmp/kintrace-retired/`.

## Looking at the tree

```
python3 kin/explorer/tools/export_data.py     # reads family/, writes _local/
open _local/index.html
```

Run the export again after a research run, an import or a new photo.

## Adding to the records

```
python3 kin/tools/import_photos.py                      # take in PHOTOS_TO_BE_IMPORTED
python3 kin/tools/add_photo.py <image> <person id>      # one portrait, with --top to move the crop
python3 kin/tools/import_gedcom.py <file.ged>           # import or merge a GEDCOM file
python3 kin/tools/gazetteer.py                          # map positions for the towns in family/towns.txt
```

The tools find `family/` from the folder they are run in.

## Sharing on the web

`./share` takes in waiting photos, exports, locks the data with the passphrase, and pushes the family
repository and the site. The site is a second repository, public, that holds the explorer and encrypted
files only: `family.enc`, and each document scan, photograph and recording as its own locked file. The
passphrase is read from the macOS Keychain under the name in `kin.yaml`, and asked for otherwise.

Anyone with the address can download the locked files, so the passphrase is the protection: four or more
unrelated words.

## What is general and what is not yet

The maps follow the family: they show the parts of the world where a twentieth or more of the births and
deaths are, and give the few places further off in words. `family/towns.txt` lists the towns, with a
Wikipedia title in any language or a position given by hand, and names are matched in any alphabet.

A line in `towns.txt` need not be a town. A farm, a hamlet or a parish can have one, and a place written
as "farm, parish" is put at whichever of the two is listed, the first named if both are. The maps read the
place of birth and death in each person's header and the places in their facts, so a farm that appears
only in a person's name is not on the map until a fact names it.

Occupations are read into social classes from English, Norwegian and some Swedish words. The classes
themselves are the broad groups of the Registrar General for England and Wales, so for another country
they are a rough guide. `family/jobs.json` puts a family's own wording in the class it belongs to.

A surname written as "Unknown", "Ukjent" or "?" is treated as no surname. `family/jobs.json` holds a family's own job wording where the general rules
misplace it.

## Pictures

`family/media/groups/groups.json` lists the family's pictures: photographs, and pictures of places, documents and
newspapers. Each may have `kind:` (`photo`, `place`, `newspaper` or `document`). Without it a picture with
`place: true` is a place and any other a photograph. The Pictures tab can be narrowed by kind, by theme, and by
words in the captions and the names of the people in them.

## Languages

The explorer is written in English and can be shown in other languages. `languages:` in `kin.yaml` lists the
ones a family's page offers, for example `languages: no, en`. The first is the one the page opens in. With
two or more, a switch appears in the top bar, and each visitor's choice is kept in their own browser.

How the wording is kept whole, and how to add a language, is in `explorer/lang/README.md`: a check opens
every view in every language and fails on any of the page's own wording left in English.

A language is one file, `explorer/lang/<code>.js`: the page's wording in that language, and rules for text
with a name or a number in it or text the pack works out, such as relationships. `explorer/lang/no.js`
(Norwegian, bokmål) is the model for another. Wording the pack does not have stays in English.

Only the explorer's own wording is put into the language. What is written in a family's records (stories,
notes, the wording of facts) is shown as it was written, unless the records carry a translation.

### Records in one language, with translations

`records:` in `kin.yaml` says which language a family's records are written in (`records: no`; English if
the line is absent). The records keep that language. A record may also carry the same text in another, and
a visitor reading in that language sees it:

- In a person's file, `## Story (en)`, `## Findings (en)` and `## Open questions (en)`, beside the sections
  as written. The headings `## Facts`, `## Story` and the rest stay in English, as do the names of facts
  and the grades: they are the format's own words, and the page shows them in the visitor's language.
- In a person's file, `## Translations (en)`: a table `| Original | English |`. The first cell is the exact
  text of a fact's value, of its "Where found / why" cell, or of `occupation:`, `notable:` or `religion:` in
  the header.
- In a source's header, `title_en:`.
- For words that recur across the family, `family/translations/en.json`: `{"words": {"gårdbruker": "farmer"}}`.
  A person's own table comes first.

Where there is no translation the text is shown as written, and a story or notes section says so beside its
heading, naming the language. Dates are shown as the records give them.

A family's records may be mixed. Set `records:` to the language most of the writing is in. A section kept
in another language, as its source has it, is given under that language alone: `## Story (sv)` with no plain
`## Story`. It is shown to everyone, with its language named.

The card a link to the page shows takes its title from `title:` in `kin.yaml`. `card_title:` and
`card_description:` give it other wording, for a page that opens in a language other than English.

## Versions

`VERSION` holds the framework's version and `CHANGELOG.md` what each one brought. A family repository runs
the version its `kin/` folder is at (`cat kin/VERSION`) and takes the latest with
`git submodule update --remote kin`. In the framework's own repository,
`python3 tools/release.py "what changed"` makes the next version, 0.0.1 up.

## Tests

```
node explorer/tests/engine.test.js
node explorer/tests/lang.test.js
```

The tests use an invented family.
