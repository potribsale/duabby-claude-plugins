---
name: voice-text
description: Voice text with an emotional dUAbby Pro voice (MP3 or WAV) in Ukrainian, English, Spanish, French, Chinese or Japanese, translating it first if needed — narration, ads, podcasts, audiobooks, lessons. Use when the user asks to voice, read aloud, narrate or make audio from a text in one of these languages, choose a voice, or asks how much voicing a text costs.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" *)
---

# Voicing text with dUAbby Pro

All actions go through the `duabby-pro` MCP server tools. The first call opens a dUAbby Pro sign-in in the browser (OAuth); the user signs in once and approves access.

## Before the price

1. **Voice language.** `target_language`: `uk` Ukrainian (default), `en` English, `es` Spanish, `fr` French, `zh` Chinese, `ja` Japanese. Same voices and same price in every language. Take it from the request; if none is named and the text is Ukrainian, voice it in Ukrainian.
2. **Text in another language → `translate_from`.** If the text is not in the voice language, don't translate it yourself: pass `translate_from` = the text's language code (`uk`, `en`, `ko`, …) or `auto`, and dUAbby translates it first. The translation is included in the price, counted from the user's text. `get_results` returns the translation in `translation`; show it to the user.
   - Text already in the voice language → omit `translate_from`.
   - Cyrillic text with a non-Ukrainian target and no `translate_from` is rejected (`text_language_mismatch`).
   - A Ukrainian target (`uk`, also the default) is **not** checked by the server: English, Chinese or any other text without `translate_from` is accepted, charged and read by the Ukrainian voice as is, and its stress check then fails (`stress_check_failed`). So check the script yourself: if the text is not Ukrainian (beyond single foreign names), pass `translate_from` or ask the user which language they want to hear.
3. **Voice.** If the user named a voice or wants to choose, call `list_voices` (`name` to search, `gender`, `only_allowed: true` for voices on their plan) and pass the visible name as `voice`. The same voice speaks all six languages. Without `voice` the user's default voice is used — but only if they have one: when `list_voices(mine: true)` shows `default: null`, `estimate_price` and `tts` answer `voice_required`. Then offer two or three fitting voices from `list_voices(only_allowed: true)` (or pick one that fits the request and say which), and pass it as `voice`. In `job_status` use the `voice` field (the visible name), never `voice_id`, which can be an internal name.
4. **Pronunciation dictionary (Ukrainian voice).** Look for `duabby-dictionaries/*.md` in the working folder (and next to the source files). If the text belongs to a series or project that has one, apply it — `_common.md` first, then the series file:
   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" apply duabby-dictionaries/_common.md duabby-dictionaries/<series>.md --in text.txt --out text.marked.txt
   ```
   Voice the `--out` text. Resolve the homographs the report lists by context. Tell the user in one line how many dictionary words were applied. For `sentences`, apply it to each sentence's `text` (one sentence per line in the input file keeps the order). If the text is going to be translated (`translate_from`), the server translates after you, so the dictionary can't reach the result: instead translate it yourself using the dictionary's spellings, show the translation, apply the dictionary and voice it without `translate_from`. Full format: the `pronunciation-dictionary` skill.
5. **Pronunciation.**
   - **Ukrainian:** in ambiguous words put `+` right after the stressed vowel: `за+мок` (castle) vs `замо+к` (lock), `па+ра`, `доро+га`. Mark names and rare words too. After voicing, the result includes a stress report — use the `check-stress` skill to review flagged words and re-voice only the fixed sentences, and offer to add the fixes to the series dictionary so the next episode gets them right.
   - **English, Spanish, French:** no `+` marks. Write numbers, dates, abbreviations and units the way they should be read when it matters (`2024` → "twenty twenty-four", `Dr.` → "Doctor"). Spanish and French keep their accents (`á`, `é`, `ç`…); don't strip them.
   - **Chinese:** Simplified or Traditional characters, no pinyin, no `+`. Use Chinese punctuation (`，。！？`) — it drives the pauses. For a polyphonic character in a name, rephrase or tell the user it may be misread.
   - **Japanese:** normal kanji/kana text, no `+`, no romaji. Write rare names or ambiguous readings in kana (e.g. `日本` → `にほん` / `にっぽん` as intended). Use `、。` for pauses.
   - Don't mix scripts within a sentence beyond names and brands.
6. **Delivery — only if the user asked.** Emotions, style (`hushed`, `shouting`, `singing`), pitch, speed and sound cues (`[[sound:laughter]]`) go in `sentences[].delivery` or inline cues. Pauses: `[[pause]]`, `[[long_pause]]`; an empty line starts a new paragraph. They work the same in every language. Don't add effects nobody asked for.

## Price, consent, voicing

1. `estimate_price(kind="tts", text=…, voice=…, target_language=…, translate_from=…)` with exactly the text, voice and language options you will use. Show `credits` (and `promo`, if present), say which language it will be voiced in (and that it will be translated from which language, if so), and ask for explicit consent.
2. After a clear yes: `tts` with the same `text`/`sentences`, `voice`, `target_language`, `translate_from`, `format` (`mp3` default or `wav`), `expected_credits` = agreed price, `user_confirmed: true`, and a `request_id` you make up (8–100 letters, digits, `_` or `-`; a retry with the same `request_id` never charges twice). If the server answers `quote_stale`, show the new price and ask again.
3. Poll `job_status(id=tts_…)` every 15–30 s. If it shows `waiting` (voices busy), tell the user it is queued; it starts on its own, and if it can't start within an hour it fails with the credits returned.
4. `get_results(id=tts_…)` gives the audio link (and `translation`, if it was translated; a long one comes shortened with `translation_truncated: true` — point to `editor_url`). To fix a few sentences later, voice the edited text with `based_on` = previous `tts_…` id, the same voice and `target_language`, sentences already in that language and no `translate_from`: unchanged sentences reuse their audio and cost nothing.

## Rules

- `tts` spends credits: never call it without an `estimate_price` for the same text, voice and language options and the user's explicit consent in this conversation. Never set `user_confirmed` on your own.
- One call = one voice language. For several languages, price and voice each separately.
- Up to 50 000 characters per call; split longer texts by chapters and price each.
- Not enough credits → https://pro.duabby.com/app/billing.
