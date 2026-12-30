# Changes

The version is in `VERSION`. It goes up by 0.0.1 each time the framework gains something or a fault is
mended, with `python3 tools/release.py "what changed"`, which also stamps the page's files and tags the
commit. A family repository says which version it runs with `cat kin/VERSION`.

## 0.1.18

- A dot shows how sure a fact is when the pointer rests on it or it is tapped, and a help page behind the ? in the top bar explains every mark on the site.

## 0.1.17

- The move-over tool leaves family/.claude/settings.json, the agents' permissions, where it is, and moves only kintrace's agents and commands. The template carries a settings file that denies removing folders, sudo, pushing and reading secret files.

## 0.1.16

- The rules for research agents are shared: rules/agents.md in the framework, which a family's family/CLAUDE.md reads in with @../kin/rules/agents.md and adds its own below. An update to the framework updates them for every family.

## 0.1.15

- No longer tied to kintrace: settings (project, root, start) are in kin.yaml, the framework has its own rules for research agents in template/family/CLAUDE.md, and tools/migrate_from_kintrace.py moves an existing family across. A family not yet moved keeps working.

## 0.1.14

- The Pictures tab can be narrowed by kind of picture, by theme and by words in the captions; a picture may carry kind: in groups.json. "Connected with" after a date in a caption is in Norwegian.

## 0.1.13

- The Photographs tab is now Pictures (Bilder), as it holds pictures of places, documents and newspapers as well as photographs.

## 0.1.12

- The key under the tree stays in view when the chart is scrolled sideways.

## 0.1.11

- The tree can be made larger or smaller, by the buttons beside the generations or with two fingers on a touch screen, and on a narrow screen it begins with four generations.

## 0.1.10

- On a phone nothing is wider than the screen: the top bar wraps, so text and the rows under it are no longer cut off at the right. A page opens at its top after a flick on an iPhone.

## 0.1.9

- For Safari and iPhones: the tree no longer has a sideways-scrolling box of its own, so the page can be moved down, and it opens on the person it starts from; map tiles are toned and placed singly, for a small map that stayed grey until zoomed.

## 0.1.8

- Languages are kept whole by a check: every view of an invented family is opened in each language and any of the page's own wording left in English fails it. Norwegian now covers all of it, with dates, counts, kinds of source and the checks' wording; a family's own word list also serves the page; a person with one name is no longer shown with it twice.

## 0.1.7

- Maps ask again for a tile that fails to arrive, and redraw when their box changes size, for a small map that opened grey.

## 0.1.6

- Portraits: a crop at the bottom edge is square again; --zoom stands back from or closes in on a face, filling past the edge from the picture's own background, and --left moves the crop across.

## 0.1.5

- The tree's boxes are as wide as the family's names need, with a smaller name font and a third line where names run long; the chart scrolls sideways before it cuts a name.

## 0.1.4

- Norwegian: stories and notes are left wholly as written, map lists and more fact names are in Norwegian.

## 0.1.3

- Mixed-language records: a section can be in a language of its own, and text shown as written names its language. The link card takes card_title and card_description from kin.yaml and no longer adds an English word to a title on a page that opens in another language.

## 0.1.2

- Records in one language with optional translations: records: in kin.yaml, Story (en) and Translations (en) in a person's file, title_en on a source, and family/translations/en.json. Text with no translation is shown as written and says so.

## 0.1.1

- Languages: the explorer can be shown in other languages, with a switch in the top bar for the ones a family lists in kin.yaml. Norwegian (bokmål) is the first.

## 0.1.0

The first numbered version: the framework as it stood when it was split from one family's records.

- The explorer: tree, fan, person pages, people, relationships, checks, households, places, surnames,
  photographs, sources and the research queue.
- Maps that follow the family: they keep to the districts where its people were, open on its own towns,
  and show where people were born, lived or died.
- Town names matched in any alphabet. The towns list takes a Wikipedia title in any language, or a
  position given by hand for a farm, hamlet or parish.
- Occupations read into social classes from English, Norwegian and some Swedish words, with a family's
  own wording in `family/jobs.json`.
- Tools for the records: GEDCOM import, portraits and the photo inbox, index entries, the gazetteer.
- `share`: export, lock with a passphrase, and push the family repository and its site. It refuses to
  push a family repository that is public.
- Settings in `kin.yaml`, and a template for a new family repository.
