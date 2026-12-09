---
name: pronunciation-dictionary
description: Create, update or check a per-series pronunciation dictionary for dUAbby Pro (character names, places, terms, Ukrainian stress, homographs). Use when the user wants names or words always read the same way across episodes, asks to fix how a name is pronounced, add a word to the dictionary, or build a dictionary from a TMDB/IMDb page, subtitles or a stress report.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" *)
---

# Pronunciation dictionary for a series or project

One dictionary per series (or project) keeps names, places and tricky words read the same way in every episode. The `voice-text` and `dub-video` skills look for it automatically and send it to dUAbby Pro with the job.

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

## Sending it to dUAbby Pro (used by voice-text and dub-video)

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" rows duabby-dictionaries/_common.md duabby-dictionaries/<series>.md
```

Prints the JSON rows (`spelling`, `pronunciation`, `original`, `note`) for the `dictionary` field of `estimate_price`, `tts` and `create_job`. Common first, series last: on the server a later row with the same spelling replaces the earlier one **entirely** (an empty **Вимова** or **Оригінал** in the series file cancels the common one — repeat them if you only want to change the note).

- **Text:** the server applies the dictionary before voicing and returns `dictionary_report` (applied, case forms, homographs left for you, words that already had `+`).
- **Video:** rows with **Оригінал** keep names consistent in the translation; rows with a `+` stress set the stress in a Ukrainian dub. Homographs and respellings are not applied to a video — `dictionary_usage.ignored` lists them; fix those lines in the editor.
- Server limits (`check` enforces them): up to 500 rows, 80 characters per cell (200 in the note), no `= # | [ ]` in the first three columns, a respelling at most 3× (or +40 characters) longer than the spelling.
- The dictionary is not stored in the user's account: send it with every job. Usable rows of an accepted job also feed dUAbby's shared pronunciation dictionary: stressed proper names (every stressed word capitalised) at once, common words, names with **Оригінал** and Chinese/Japanese rows after dUAbby's review; notes are never shared. A one-word `?` row without **Оригінал** (Ukrainian voice) marks the word for dUAbby's review as a homograph in a separate homograph dictionary; such a word is not applied to other videos from customers' dictionaries until dUAbby decides. Shared rows may be applied to other customers' videos, and shared names and stresses may appear in the user's video — a row of their own dictionary always wins. So keep private or confidential terms out of the dictionary.

## Applying it locally (preview)

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" apply duabby-dictionaries/_common.md duabby-dictionaries/<series>.md --in text.txt --out text.marked.txt
```

The same rules as on the server, without sending anything. The text with stress marks goes to `--out`, the report to stderr:
- *Застосовано* — exact matches, done.
- *Відмінкові форми* — case forms (Ве+я, Се+ула) marked by the stem; glance at them.
- *Омографи* — not changed: read the context, put `+` yourself, and mention the choice to the user if it is not obvious.
- Words that already had `+` in the text are left as they are — the user's own marks win over the dictionary.

Inline cues (`[[pause]]`, `[[sound:…]]`) are never touched. Missing dictionary files: skip them silently (only `_common.md` or only the series file is fine).
