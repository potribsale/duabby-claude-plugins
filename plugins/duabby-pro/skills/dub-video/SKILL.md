---
name: dub-video
description: Translate and dub a video into Ukrainian with dUAbby Pro (Chinese, English, Japanese, French or Spanish source). Use when the user asks to dub, voice over, translate or make a Ukrainian version of a video, film, episode or clip, or asks how much dubbing a video would cost.
---

# Ukrainian dubbing of a video with dUAbby Pro

All actions go through the `duabby-pro` MCP server tools. The first call opens a dUAbby Pro sign-in in the browser (OAuth); the user signs in once and approves access.

## Flow

1. **Get the video in.**
   - Direct file link (the URL returns the file itself, not a YouTube / Google Drive viewer page): call `import_video` with `url`, then poll `job_status(id=import_id)` until `status` is `ready`. Wait between polls (30–60 s); do not poll in a tight loop.
   - A local file or a share-page link: tell the user to upload it at https://pro.duabby.com/app/new and start the dubbing there (or give a direct link instead). The MCP server cannot read the user's disk.
2. **Ask what you need, once.** Source language (`zh`, `en`, `ja`, `fr`, `es`) if you can't tell. Offer the options only if relevant:
   - `act: true` — dUAbby Act, every character dubbed with their actor's own voice (costs more).
   - `mute_original: true` — remove the original voices completely (+15 %).
   - `official_url` — TMDB or IMDb page of the film/series: gives real names, genders and cast. Recommend it for films and series.
   - `fragment: {start, duration}` — translate only part of the video (seconds, duration ≥ 5); priced by the fragment.
3. **Price first.** Call `estimate_price(kind="video", import_id=…)` with exactly the options you will use. Show the user the `credits` (and `promo`, if present) and the balance from `balance` if useful. Ask for explicit consent to that price.
4. **Start only after a clear yes.** Call `create_job` with the same options, `expected_credits` = the price the user agreed to, and `user_confirmed: true`. Never set `user_confirmed` on your own judgment. If the server answers `quote_stale`, show the new price and ask again.
5. **Follow up.** Dubbing takes from minutes to hours depending on length and queue. Check `job_status(id=j_…)` occasionally or when the user asks. The user also gets an email when it's done.
6. **Results.** `get_results(id=j_…)` returns the dubbed video and subtitles (Ukrainian and source). Give the user the links. Corrections are made in the editor at https://pro.duabby.com/app.

## Rules

- `create_job` and `tts` spend credits. Never call them without an `estimate_price` for the same input and the user's explicit consent in this conversation.
- Not enough credits → tell the user and point to https://pro.duabby.com/app/billing. Do not try to work around it.
- Errors come with `reason` and `hint` — follow the hint, and quote it to the user if it needs their action.
