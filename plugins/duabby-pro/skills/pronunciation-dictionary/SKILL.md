---
name: pronunciation-dictionary
description: Create, update or check a per-series pronunciation dictionary for dUAbby Pro (character names, places, terms, Ukrainian stress, homographs). Use when the user wants names or words always read the same way across episodes, asks to fix how a name is pronounced, add a word to the dictionary, or build a dictionary from a TMDB/IMDb page, subtitles or a stress report.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" *)
---

# Pronunciation dictionary for a series or project

One dictionary per series (or project) keeps names, places and tricky words read the same way in every episode. The `voice-text` and `dub-video` skills look for it automatically before voicing.

## Where it lives

- `duabby-dictionaries/<series-slug>.md` in the user's working folder, or next to the episodes (the folder that holds the video files). Slug: lowercase Latin, hyphens, e.g. `duabby-dictionaries/moon-lovers.md`.
- Optional `duabby-dictionaries/_common.md` — words for every project (frequent stress mistakes, the user's brand names). Applied first; the series file overrides it.
- If several series dictionaries exist and the request doesn't say which, ask once.

## Format

A Markdown file: optional front matter, then one table. Start from `${CLAUDE_PLUGIN_ROOT}/skills/pronunciation-dictionary/example.md`.

```markdown
---
title: Назва серіалу
language: uk
official_url: https://www.themoviedb.org/tv/…
---

| Написання | Вимова | Оригінал | Примітка |
|---|---|---|---|
| Лі Вей | Лі Ве+й | 李伟 | головний герой, ч. |
| Хан Ин Хо | | 한은호 | лише написання |
| замок | ? | | омограф: за+мок — палац, замо+к — на дверях |
```

- **Написання** — how the word is written in the Ukrainian text (nominative / base form). No `+` here.
- **Вимова** — what the voice must read: the same word with `+` right after the stressed vowel (`Ве+й`), or a respelling. One `+` per word.
  - empty — spelling only: keeps the translation consistent, nothing to change in the audio;
  - `?` — homograph: the stress depends on meaning; the note must list the variants. These are never changed automatically — decide by context and mark by hand.
- **Оригінал** — the name in the source language (hanzi, hangul, kana, Latin). Used to keep the translation of names consistent.
- **Примітка** — gender, role, meaning; free text.
- `language` in the front matter is the target language of the voice-over (`uk` by default). `+` stress marks are for Ukrainian; for other target languages use respellings in **Вимова**.
- `official_url` — TMDB/IMDb page; `dub-video` passes it as `official_url`.

## Building and updating

- **From a TMDB/IMDb page or a cast list:** add every named character with the established Ukrainian spelling (Chinese — Palladius system, Korean — Kontsevych, Japanese — Kovalenko/Hepburn adapted), the original in **Оригінал**, gender in the note, and the stress. Ask the user only about names whose stress you can't be sure of; don't invent stress for unfamiliar names — leave **Вимова** empty and list them for the user.
- **From a stress report** (`get_results` → `stress`) or the user's correction ("he says Ве́й, not Вей́"): add or fix the row, show the change.
- **From subtitles or a script:** collect recurring proper names, propose rows, add them after the user agrees.
- Keep rows sorted: characters first, then places, then other words. Never delete rows the user added without asking.
- After every edit run the check and fix what it reports:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" check duabby-dictionaries/_common.md duabby-dictionaries/<series>.md
```

## Applying it (used by voice-text and dub-video)

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" apply duabby-dictionaries/_common.md duabby-dictionaries/<series>.md --in text.txt --out text.marked.txt
```

The text with stress marks goes to `--out`, the report to stderr:
- *Застосовано* — exact matches, done.
- *Відмінкові форми* — case forms (Ве+я, Се+ула) marked by the stem; glance at them.
- *Омографи* — not changed: read the context, put `+` yourself, and mention the choice to the user if it is not obvious.
- Words that already had `+` in the text are left as they are — the user's own marks win over the dictionary.

Inline cues (`[[pause]]`, `[[sound:…]]`) are never touched. Missing dictionary files: skip them silently (only `_common.md` or only the series file is fine).
