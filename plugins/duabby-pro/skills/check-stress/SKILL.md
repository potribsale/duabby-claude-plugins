---
name: check-stress
description: Check Ukrainian word stress in a finished dUAbby Pro voice-over or dubbing, mark the right stress with '+', and re-voice only the changed sentences. Use after a tts_… or j_… job finishes, or when the user says a word is stressed wrong, asks to check or fix stress (наголос), or wants to re-voice a few words.
---

# Checking and fixing Ukrainian stress with dUAbby Pro

All actions go through the `duabby-pro` MCP server tools. Reading results is free; only `tts` (and `create_job`) spend credits.

Stress marks and the stress report are for Ukrainian voice-overs only (`target_language` `uk`, the default). For other target languages there is nothing to check here.

## 1. Read the report

1. Find the id. If the user didn't give one, call `job_status()` without `id` and take the latest finished `tts_…` or `j_…`; say which one you picked.
2. Call `get_results(id=…)` and read its `stress` object:

   ```json
   "stress": {"checked": true, "passed": true, "error": null, "issues": 2,
     "items": [{"sentence": 4, "words": [{"word": "переклад", "status": "uncertain",
       "expected": "перекла́д", "heard": "пере́клад", "certain": false}]}]}
   ```

   - `items[].sentence` (text voice-over) or `items[].line` (video, a subtitle line) says where the word is.
   - `status: "uncertain"` — the audio was checked and the voice was **heard** stressing the word differently from `expected`. `certain: true` means the service is sure about what it heard. These are the main suspects.
   - `status: "guess"` — not heard in the audio (`heard: null`); only a dictionary guess. Mention it only if the word is a homograph (за́мок/замо́к), a name, a foreign or rare word.
   - `issues` counts the `uncertain` words; `items` can hold more (the `guess` ones).
   - `checked: false` or `error` set (for example `stress_check_failed`) — the check did not run. Say so, and offer to read the text yourself for homographs, names and rare words instead. A common cause of `stress_check_failed` is a text that was not Ukrainian (for example English sent to a Ukrainian voice without `translate_from`): if so, tell the user the audio is a Ukrainian voice reading foreign text and offer a proper re-voicing with `translate_from` (new price, new consent).
   - `items` empty and `passed: true` — nothing to fix. Tell the user in one line and stop.

## 2. Decide for each word — don't trust `expected` blindly

`expected` is the service's guess and is sometimes wrong. For every flagged word decide from the sentence's meaning and standard Ukrainian (СУМ, «Орфоепічний словник»):

- `heard` is right → leave it, say "звучить правильно". Example: `пра́вильні` is correct, even if `expected` says `прави́льні`.
- `expected` is right → propose the fix.
- Depends on meaning → pick by context and say why: `ви́ходять` (will nurse back) vs `вихо́дять` (go out); `за́мок` vs `замо́к`.
- Names and foreign words → ask the user if you can't know (`Дуа́ббі`?).

Show one short table: where (sentence or line), word, heard, your verdict, the fix written with `+` right after the stressed vowel (`перекла+д`, `озву+чка`). Ask the user which fixes to apply; they can also add words the report missed.

## 3a. Text voice-over (`tts_…`): re-voice only the changed sentences

1. **Get the exact text that was voiced.** In order: the text from this conversation; `translation` from `get_results` if the voice-over was translated (if `translation_truncated` is true, the full text is only at `editor_url`); otherwise ask the user to paste it. Don't rebuild it from memory: any change in an untouched sentence makes it new and paid.
2. **Change only the chosen words.** Insert `+` after the stressed vowel in those words; keep every other character — other sentences, `[[pause]]` cues, empty lines, existing `+` marks — exactly as it was. If the original was sent as `sentences` with `delivery`, send the same `sentences` with only the `text` of the affected ones changed.
3. **Same settings.** From `job_status(id=tts_…)` take `voice` (the visible name, not `voice_id`), `target_language` and `format`. Pass `based_on` = the old `tts_…` id. Do not pass `translate_from`: send the text already in the voice-over language.
4. **Price first.** `estimate_price(kind="tts", text|sentences, voice, target_language, based_on)`. Show `credits` (and `promo`, if present) and say that unchanged sentences reuse the old audio; a minimum charge may still apply. Ask for explicit consent.
5. **Only after a clear yes:** `tts` with the same text/sentences, `voice`, `target_language`, `format`, `based_on`, `expected_credits` = the agreed price, `user_confirmed: true`, and a new `request_id` (8–100 letters, digits, `_`, `-`). On `quote_stale`, show the new price and ask again.
6. Poll `job_status(id=new tts_…)` every 15–30 s, then `get_results`. Give the new audio link and check its `stress` report once more; report what changed. Don't start another paid round without asking.

## 3b. Video dubbing (`j_…`): fix in the editor

A video job can't be re-voiced line by line through these tools, and a new `create_job` would charge for the whole video again — don't do it. Give the user `editor_url` from `get_results` and the list of lines to fix: line number, word, the stress to use (with `+`). They re-voice those lines in the editor.

## Rules

- Never call `tts` or `create_job` without an `estimate_price` for exactly the same input and the user's explicit consent in this conversation. Never set `user_confirmed` on your own.
- Not enough credits → https://pro.duabby.com/app/billing.
- Errors come with `reason` and `hint` — follow the hint, and quote it if it needs the user's action.
- Reply in the user's language.
