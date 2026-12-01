---
name: voice-text
description: Voice Ukrainian text with an emotional dUAbby Pro voice (MP3 or WAV) — narration, ads, podcasts, audiobooks, lessons. Use when the user asks to voice, read aloud, narrate or make audio from a Ukrainian text, choose a Ukrainian voice, or asks how much voicing a text costs.
---

# Voicing Ukrainian text with dUAbby Pro

All actions go through the `duabby-pro` MCP server tools. The first call opens a dUAbby Pro sign-in in the browser (OAuth); the user signs in once and approves access.

## Before the price

1. **Ukrainian only.** Text in Chinese/Japanese/Korean script is refused (`unsupported_language`). If the source is in another language, translate it into Ukrainian first, show the translation, and voice that. Single foreign names inside Ukrainian text are fine.
2. **Voice.** If the user named a voice or wants to choose, call `list_voices` (`name` to search, `only_allowed: true` for voices on their plan) and pass the visible name as `voice`. Without `voice` the user's default voice is used.
3. **Stress marks.** In ambiguous words put `+` right after the stressed vowel: `за+мок` (castle) vs `замо+к` (lock), `па+ра`, `доро+га`. Mark names and rare words too. After voicing, the result includes a stress report — mention words it flags.
4. **Delivery — only if the user asked.** Emotions, style (`hushed`, `shouting`…), and sound cues (`[[sound:laughter]]`) go in `sentences[].delivery` or inline cues. Pauses: `[[pause]]`, `[[long_pause]]`; an empty line starts a new paragraph. Don't add effects nobody asked for.

## Price, consent, voicing

1. `estimate_price(kind="tts", text=…, voice=…)` with exactly the text and voice you will use. Show `credits` (and `promo`, if present) and ask for explicit consent.
2. After a clear yes: `tts` with the same `text`/`sentences` and `voice`, `format` (`mp3` default or `wav`), `expected_credits` = agreed price, `user_confirmed: true`, and a `request_id` you make up (8–100 letters, digits, `_` or `-`; a retry with the same `request_id` never charges twice).
3. Poll `job_status(id=tts_…)` every 15–30 s. If it shows `waiting` (voices busy), tell the user it is queued; it starts on its own, and if it can't start within an hour it fails with the credits returned.
4. `get_results(id=tts_…)` gives the audio link. To fix a few sentences later, voice the edited text with `based_on` = previous `tts_…` id: unchanged sentences reuse their audio and cost nothing.

## Rules

- `tts` spends credits: never call it without an `estimate_price` for the same text and the user's explicit consent in this conversation. Never set `user_confirmed` on your own.
- Up to 50 000 characters per call; split longer texts by chapters and price each.
- Not enough credits → https://pro.duabby.com/app/billing.
