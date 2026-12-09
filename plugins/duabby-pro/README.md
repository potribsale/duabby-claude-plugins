# dUAbby Pro for Claude Code

AI dubbing and text-to-speech from [dUAbby Pro](https://pro.duabby.com) in six languages — Ukrainian, English, Spanish, French, Chinese and Japanese — right in Claude Code.

- **Dub a video** into Ukrainian, English, Spanish, French, Chinese or Japanese (best from Chinese, English, Japanese, French or Spanish sources) — translation with plot context, emotional voices, optionally every character in their actor's own voice (dUAbby Act).
- **Voice text** in any of the six languages — narration, ads, podcasts, lessons — with emotions; text in another language is translated first. Ukrainian gets stress marks and a stress check.
- **Pronunciation dictionary per series** — names, places, terms and Ukrainian stress kept in one file and sent with every video and text, so episode 12 reads names the same way as episode 1.
- **Prices first.** Every paid action shows its price in credits and runs only after you confirm it.

## Install

```
/plugin marketplace add potribsale/duabby-claude-plugins
/plugin install duabby-pro@duabby
```

On first use Claude Code opens a dUAbby Pro sign-in in your browser. Sign in, approve access — done. You can revoke access any time in **Settings → AI assistants (MCP connector)** on pro.duabby.com.

Without the browser sign-in (CI, servers): create an API key in Settings and add the server yourself:

```
claude mcp add --transport http duabby-pro https://pro.duabby.com/mcp --header "Authorization: Bearer dpro_…"
```

## What it adds

| | |
|---|---|
| MCP server `duabby-pro` | `https://pro.duabby.com/mcp` — tools `balance`, `list_voices`, `estimate_price`, `import_video`, `create_job`, `tts`, `job_status`, `get_results` |
| Skill `dub-video` | import by link → target language → price → your yes → dubbing → results |
| Skill `voice-text` | voice language (+ translation if needed), pronunciation rules per language, series dictionary, voice choice → price → your yes → audio |
| Skill `check-stress` | stress report → verdict per word → `+` fixes → price → your yes → only changed sentences re-voiced |
| Skill `pronunciation-dictionary` | create / update / check `duabby-dictionaries/<series>.md`; script `scripts/duabby_dict.py` checks it, turns it into rows for the server and previews it locally (Python 3, no dependencies) |

## Pronunciation dictionary

For Ukrainian voice-overs, keep one file per series in `duabby-dictionaries/` in your working folder (or next to the episodes), plus an optional `_common.md` for every project:

```markdown
| Написання | Вимова | Оригінал | Примітка |
|---|---|---|---|
| Лі Вей | Лі Ве+й | 李伟 | головний герой |
| замок | ? | | омограф: за+мок — палац, замо+к — на дверях |
```

`+` goes right after the stressed vowel; empty **Вимова** keeps only the spelling; `?` marks a homograph that is resolved by context. The dictionary is sent to dUAbby Pro with every job. Text voicing applies it before the voice reads, including case forms (Ве+я, Се+ула), and returns a report of what changed. Video dubbing takes the names (rows with **Оригінал**) into the translation and the `+` stresses into a Ukrainian dub; homographs and respellings are not applied to a video, so Claude lists those lines with the exact fixes for the editor. The dictionary is not stored in your account; its usable rows also feed dUAbby's shared pronunciation dictionary (proper names at once, other words after a review) and may be applied to other customers' videos, so keep private terms out of it.

Try: *"Dub this into Ukrainian: https://example.com/episode1.mp4 — it's Chinese, here's the TMDB page …"* or *"Read this paragraph aloud with a calm female voice, mp3"* or *"Make a Japanese voice-over of this Ukrainian text"* or *"Make a pronunciation dictionary for this series from its TMDB page"*.

## Links

- Pricing: https://pro.duabby.com/pricing
- API docs: https://pro.duabby.com/docs/api
- Support: https://pro.duabby.com/faq

- Privacy: https://pro.duabby.com/privacy
- Terms: https://pro.duabby.com/terms
