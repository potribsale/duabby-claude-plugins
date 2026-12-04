---
name: dub-video
description: Translate and dub a video with dUAbby Pro into Ukrainian, English, Spanish, French, Chinese or Japanese. Use when the user asks to dub, voice over or translate a video, film, episode or clip into one of these languages (e.g. "make a Ukrainian / English / Japanese version"), or asks how much dubbing a video would cost.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/duabby_dict.py" *)
---

# Dubbing a video with dUAbby Pro

All actions go through the `duabby-pro` MCP server tools. The first call opens a dUAbby Pro sign-in in the browser (OAuth); the user signs in once and approves access.

## Languages

- **Target** (`target_language`, the language of the translation and the new voices): `uk` Ukrainian (default), `en` English, `es` Spanish, `fr` French, `zh` Chinese, `ja` Japanese. Same voices and same price in every target language.
- **Source** (`source_language`, the language spoken in the video): required. `zh`, `en`, `ja`, `fr`, `es` give the best quality; many other Whisper codes are accepted too (`ko`, `de`, `pt`, `uk`, …).
- Target must differ from source. A Ukrainian video can be dubbed into any of the other five.

## Flow

1. **Get the video in.**
   - Direct file link (the URL returns the file itself, not a YouTube / Google Drive viewer page): call `import_video` with `url`, then poll `job_status(id=import_id)` until `status` is `ready`. Wait between polls (30–60 s); do not poll in a tight loop.
   - A local file or a share-page link: tell the user to upload it at https://pro.duabby.com/app/new and start the dubbing there (or give a direct link instead). The MCP server cannot read the user's disk.
2. **Ask what you need, once.**
   - **Target language.** Take it from the request ("English version", "дубляж японською"). If the user named none, use Ukrainian (`uk`) and say so; ask only if the context points to another language (e.g. the user writes in English about an English audience).
   - **Source language** if you can't tell from the request or the title.
   - Offer the options only if relevant:
     - `act: true` — dUAbby Act, every character dubbed with their actor's own voice (costs more).
     - `mute_original: true` — remove the original voices completely (+15 %).
     - `official_url` — TMDB or IMDb page of the film/series: gives real names, genders and cast. Recommend it for films and series.
     - `fragment: {start, duration}` — translate only part of the video (seconds, duration ≥ 5); priced by the fragment.
     - `asr_engine: "anime"` — for Japanese anime (Japanese source only).
3. **Series dictionary (Ukrainian dub).** Look for `duabby-dictionaries/<series>.md` in the working folder or next to the episodes (see the `pronunciation-dictionary` skill). If there is one:
   - take `official_url` from its front matter unless the user gave another one;
   - run `duabby_dict.py check` on it and fix problems before the job starts;
   - the dubbing job does not take a dictionary yet, so it is used after the job (step 7). Say so in one line if the user expects otherwise.
   No dictionary and this is a series → offer once to start one from the TMDB/IMDb page; don't block the job on it.
4. **Price first.** Call `estimate_price(kind="video", import_id=…)` with exactly the options you will use. The price does not depend on the target language. Show the user the `credits` (and `promo`, if present), the target language you will dub into, and the balance from `balance` if useful. Ask for explicit consent to that price.
5. **Start only after a clear yes.** Call `create_job` with the same options plus `source_language` and `target_language`, `expected_credits` = the price the user agreed to, and `user_confirmed: true`. Never set `user_confirmed` on your own judgment. If the server answers `quote_stale`, show the new price and ask again.
6. **Follow up.** Dubbing takes from minutes to hours depending on length and queue. Check `job_status(id=j_…)` occasionally or when the user asks. The user also gets an email when it's done.
7. **Results.** `get_results(id=j_…)` returns the dubbed video and subtitles (in the target and the source language). Give the user the links. For a Ukrainian dub, its `stress` report lists lines with doubtful stress — review them with the `check-stress` skill. Corrections are made in the editor at https://pro.duabby.com/app.
   - With a series dictionary: compare the `stress` report and, if you can read the Ukrainian subtitles, the names in them with the dictionary. List for the user, by timecode where you have it, each line where a dictionary name is spelled differently or a flagged word has a dictionary stress, with the exact fix to type in the editor (word with `+`).
   - Offer to add new recurring names and the user's corrections to the dictionary, so the next episode starts with them.

## Rules

- `create_job` and `tts` spend credits. Never call them without an `estimate_price` for the same input and the user's explicit consent in this conversation.
- Say the target language out loud before asking for consent, so the user can't approve a dub into the wrong language.
- One job = one target language. For several languages, start one job per language, each with its own price and consent.
- One upload = one job. `create_job` again for the same upload with the same options returns that existing job (no second charge); with any other option, including another `target_language`, it is refused with `upload_used` and the existing `job_id`. For a second language, import the video again (`import_video` with the same link) and price and start a job on the new `import_id`. After every `create_job`, check that the returned job's `target_language` and options are the ones the user agreed to.
- Not enough credits → tell the user and point to https://pro.duabby.com/app/billing. Do not try to work around it.
- Errors come with `reason` and `hint` — follow the hint, and quote it to the user if it needs their action.
