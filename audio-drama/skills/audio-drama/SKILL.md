---
name: audio-drama
description: >-
  Build Russian audio dramas from book text: annotated script with cast briefs,
  per-scene ambient/music descriptions, separate narrator voice, tagged dialogue
  (speaker, emotion, sfx), then ElevenLabs TTS and ffmpeg mix with chapter tags.
  Use when the user asks for аудиоспектакль, озвучку книги, cast voices, scene beds,
  or chaptered audiobook mix.
license: MIT
compatibility: Requires Python 3.11+, ffmpeg/ffprobe for mix; ELEVENLABS_API_KEY for cast/tts.
metadata:
  version: "0.1.0"
  pipeline: audio-drama
---

# Audio drama pipeline

## Hard gate

**Do not call `cast`, `tts`, `soundscape`, or `mix` until the project has both `script.md` and `script.json`.**

The script must contain:

1. **Персонажи** — each with `voice_brief` for voice selection. **`narrator` (Автор) is always a separate voice.**
2. **Сцены** — each with ambient + music descriptions (and tags) for bed picking.
3. **Реплики** — tagged who speaks, emotion, optional sfx / stage direction; spoken text may include ElevenLabs tags like `[laughs]`.

## Workflow

Working directory: the `audio-drama` package root (or any project path passed with `-p`).

1. Put book text in `PROJECT/source/` (or pass `--source`).
2. `audio-drama ingest -p PROJECT`
3. Draft or refine script:
   - `audio-drama render-script -p PROJECT` for a rough draft, **then edit**.
   - Prefer authoring/editing `script.json` and regenerating markdown via `render-script` without `--force` (rewrites md from json), or edit both consistently.
4. Show the user `script.md` and get confirmation on cast briefs + scene sound before audio.
5. `audio-drama cast -p PROJECT` → `cast.json` (ElevenLabs voice match by `voice_brief`).
6. `audio-drama tts -p PROJECT` → `lines/*.mp3`
7. `audio-drama soundscape -p PROJECT` → beds from `assets/manifest.yaml` using scene tags/briefs
8. `audio-drama mix -p PROJECT` → `output/*_chapters.m4a` + `chapters.json`

Check progress: `audio-drama status -p PROJECT`.

## Script rules for the agent

When turning chapter prose into a script:

- Split **author narration** → `speaker: narrator` only.
- Assign every dialogue line to a real character id (never leave `speaker_unknown` in a final script).
- Add new `Character` entries with concrete `voice_brief` (age, gender, timbre, manner).
- Split location/mood changes into new **scenes**; each scene needs ambient + music briefs in Russian plus tags.
- Put non-verbal acts in `sfx` / `direction`; put performable cues in spoken text as `[laughs]`, `[whispers]`, `[gently teasing]`, etc.
- Keep line ids stable (`chapter-01_l001`) so TTS cache/re-render works (`tts --line-id ...`).

See [references/schema.md](references/schema.md) and [references/elevenlabs-tags.md](references/elevenlabs-tags.md).

## Casting

- Narrator → prefer stable, clear library voice; dialogue model may differ (see env `ELEVENLABS_NARRATOR_MODEL`).
- Characters → match `voice_brief`; if weak match, note alternatives in `cast.json` rationale and ask the user.
- Details: [references/casting.md](references/casting.md).

## Quality checklist

- [ ] `narrator` present and not reused as a character voice
- [ ] Every scene has ambient + music briefs
- [ ] Every line has speaker + emotion
- [ ] Voices are distinguishable across cast
- [ ] Beds quieter than speech after mix
- [ ] Chapter markers written (`output/chapters.json`, ffmetadata)

## Rights

Only process texts the user has rights to use.
