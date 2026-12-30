# Kin bench: the rules for research agents

These rules are shared by every family that uses the framework. A family's own `family/CLAUDE.md` reads them
in with the line `@../kin/rules/agents.md`, and adds what holds for that family alone below it. Where the
family's file says otherwise, the family's file is followed. When the framework is updated
(`git submodule update --remote kin`) the family has the new rules at once.

Several agents may work on the records at once, and often nobody is watching. What is learnt goes into a
file: the files are the only memory between one session and the next.

The records are read by the Kin bench explorer (`kin/` in the family's repository). Its format is set out below.

## Rules

1. **Cite every fact.** A fact names its source: the archive, the reference (collection, volume, page or
   image number) and the address. A fact without a source stays a possibility (grade H).
2. **Grade every fact.** The family sees these grades:
   - **D, documented:** read in a record, or in a good image or index of it.
   - **P, probable:** strong indirect evidence, such as a year of birth worked out from an age, or two
     derivative records that agree.
   - **F, family:** what the family says or a family tree gives, not yet seen in a record.
   - **H, possible:** some evidence, not proved.
   A fact becomes D only when a record is seen. Where the evidence allows more than one answer, each answer
   is its own row in the Facts table, with its own grade, source and reason, the likeliest first.
3. **Log every search, including those that find nothing,** in `research-log/`.
4. **A name is not a person.** Before linking a record to someone, check at least two of: age or year of
   birth (two years either way), place, parents' or spouse's names, occupation, religion. Say why it matches.
5. **Include everyone.** Every person a record or the family names goes into the tree, whatever their age,
   with a file in `people/` and links to their parents, spouses and children. Prose alone does not put
   someone in the tree.
6. **Mark someone living only on proof.** `living: true` is set only for a person known to be alive, and the
   proof is written in their Findings. Age alone is not proof.
7. **Every record you read updates the people in it.** Each person a record names gets the fact in their
   Facts table, and their Story is rewritten to tell what is now known, in order of time.
8. **Keep a copy of each record page you cite** in `sources/files/`, listed under `files:` in the source.
   The pages cited, not whole books or films.
9. **If you cannot get the information,** add a line to `needs-you.md` saying exactly what the person should
   search for and where, then move on.
10. **Stay in your own files.** When given a lead, edit only the files it concerns. Another agent may be
    working on the person next to yours.
11. **Delete nothing the family has collected.** No picture, scan, recording or source file is deleted
    without the family's say. A file that is replaced is moved into `_tmp/replaced/`.
12. **Scratch work goes in `_tmp/`** at the top of the repository: downloads, working copies, one-off scripts.

## A person's Story

- Tell the life. Comments on the research (what is checked, what is a transcript) go in Findings or in the
  source's file, once.
- Name every other person by first name and surname each time ("his son Ole Dal"): the explorer links a name
  to its person only when it can tell who is meant.

## Files

| Path | What |
|---|---|
| `../kin.yaml` | settings: `project`, `root` (the person relationships are counted from), `start`, languages |
| `people/<id>.md` | one person: a header, then Facts, Story, Findings, Open questions |
| `sources/<id>.md` | one source: a header, then transcription and notes |
| `sources/files/` | copies of record pages, named `<date>_<person id>_<what>.<ext>` |
| `research-log/<date>-<subject>.md` | the searches of one session |
| `leads.yaml` | the research queue |
| `needs-you.md` | what a person has to do: searches by hand, papers to find, questions for the family |
| `media/` | portraits (`media/people/<id>/`) and other pictures (`media/groups/groups.json`) |
| `towns.txt`, `gazetteer.json` | the places the records name, and their map positions |
| `jobs.json`, `translations/` | the family's own wording for jobs, and translations |

### Person file

```markdown
---
id: dal-ole-1885                 # surname-given-year of birth, lowercase latin letters
name: Ole Olsen Dal
surname: Dal
sex: M
birth_date: 1885-03-12           # YYYY, YYYY-MM, YYYY-MM-DD, or "~1885"
birth_place: Bø, Telemark
death_date: 1942
death_place: Skien
father: dal-ola-1850
mother: null
father_grade: D                  # how sure the link to the parent is: D, P, F or H
spouses: [vik-kari-1890]
living: false
occupation: farmer
grade: D                         # how sure this person's place in the tree is
sources: [S001]
---
## Facts
| Fact | Value | Grade | Source | Where found / why |
|---|---|---|---|---|
| Born | 12 Mar 1885, Bø | D | S001 | Parish register, baptisms 1885, no. 37 |
| Died | 1942, Skien | F | family | as the family remembers it |

## Story
A few sentences on the life, in plain words. The family reads this first.

## Findings
What each record says, and why it is taken to be this person.

## Open questions
```

Fact names in English, as the explorer reads them: Born, Baptised, Died, Buried, Cremated, Married, Father,
Mother, Spouse, Child, Residence, Census, Occupation, Religion, Education, Military, Migration, Name variant,
Probate. Others may be used. A source cell holds source ids separated by commas, or `family`. A burial is
written `date, burial ground; grave`.

### Source file

```markdown
---
id: S001
title: Baptism entry 37, Bø parish register, 1885
type: baptism        # civil-birth, baptism, marriage, death, census, military, newspaper, index, probate, oral history, photograph, other
repository: The regional archive
reference: Parish register 3, p. 14, no. 37
date: 1885-03-14
url: https://...
accessed: 2026-10-24
files: [sources/files/1885-03-12_dal-ole-1885_baptism.jpg]
people: [dal-ole-1885]
reliability: original   # original, derivative, index, oral
---
Transcription, as the record has it, then a translation, then notes.
```

## Languages

`records:` in `kin.yaml` names the language most of the writing is in. Text is written in that language, and
names, places and quotations are kept as the record has them. A text kept in another language, as its source
has it, goes under that language alone: `## Story (sv)`. Translations go beside the original:
`## Story (en)`, `## Translations (en)` (a table `| Original | English |` for the wording of facts),
`title_en:` on a source, and `translations/en.json` for words that recur. The format's own words stay in
English: header keys, the Facts table's heading, fact names and the `##` headings.

## Pictures

`media/groups/groups.json` lists the pictures: photographs, and pictures of places, documents and newspapers,
each with `kind:` (`photo`, `place`, `newspaper`, `document`), a theme, the people in it or connected with it,
and a caption.

## Method

Work from the known towards the unknown, a generation at a time. Indexed and free sources first, then
unindexed images. A person's own birth or marriage record gives the parents; their marriage gives their
births. Note what a record gives besides its subject: ages, witnesses, addresses, religion. Where a set of
images is unindexed, say how many pages it has before starting, and where you stopped.
