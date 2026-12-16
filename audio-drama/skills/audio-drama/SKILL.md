---
name: audio-drama
description: >-
  Build Russian audio dramas from book text: annotated script with cast briefs,
  per-scene ambient/music descriptions, separate narrator voice, tagged dialogue
  (speaker, emotion, sfx), then local Fish Speech TTS (or ElevenLabs) and ffmpeg
  mix with chapter tags. Use when the user asks for аудиоспектакль, озвучку книги,
  cast voices, scene beds, or chaptered audiobook mix.
license: MIT
compatibility: >-
  Python 3.11+, ffmpeg/ffprobe for mix; local Fish Speech server on FISH_SPEECH_URL
  (default) or ELEVENLABS_API_KEY when TTS_BACKEND=elevenlabs.
metadata:
  version: "0.2.0"
  pipeline: audio-drama
  tts_default: fish
---

# Audio drama pipeline

## Hard gate

**Do not call `cast`, `tts`, `soundscape`, or `mix` until the project has both `script.md` and `script.json`.**

The script must contain:

1. **Персонажи** — each with `voice_brief` for voice selection. **`narrator` (Автор) is always a separate voice.**
2. **Сцены** — each with ambient + music descriptions (and tags) for bed picking.
3. **Реплики** — tagged who speaks, emotion, optional sfx / stage direction; spoken text may include Fish tags like `[laughing]`.

## Workflow

Working directory: the `audio-drama` package root (or any project path passed with `-p`).

1. Put book text in `PROJECT/source/` (or pass `--source`).
2. `audio-drama ingest -p PROJECT`
3. Draft or refine script (`render-script`, then edit). Show `script.md` to the user before audio.
4. Ensure Fish Speech is up: `curl $FISH_SPEECH_URL/v1/health` (see `docker-compose.fish.yml`).
5. `audio-drama cast -p PROJECT` → matches `voice_brief` to `assets/voices/` bank (unique voices preferred).
6. `audio-drama tts -p PROJECT` → clones each bank sample via Fish `/v1/tts` (msgpack).
7. `audio-drama soundscape -p PROJECT`
8. `audio-drama mix -p PROJECT`

Check: `audio-drama status -p PROJECT`.

## Script rules

- Author narration → `speaker: narrator` only.
- No `speaker_unknown` in a final script.
- Concrete `voice_brief` (age, gender, timbre, manner).
- Scene breaks with ambient + music briefs + tags.
- Performance cues in text: `[laughing]`, `[whisper]`, `[angry]`, … — see [references/fish-tags.md](references/fish-tags.md).
- Stable line ids for re-render (`tts --line-id ...`).

## Casting (Fish)

- Bank: [`assets/voices/manifest.yaml`](../../assets/voices/manifest.yaml).
- Replace espeak placeholders with 10–30s real Russian speech + accurate `transcript`.
- Narrator must get a distinct sample from dialogue roles.
- Manual override: edit `cast.json` `voice_id` to another bank id.

## Quality checklist

- [ ] `narrator` separate
- [ ] Every scene has ambient + music
- [ ] Fish health OK before `tts`
- [ ] Voices distinguishable
- [ ] Beds quieter than speech
- [ ] Chapter markers written

## Rights

Only process texts the user has rights to use.
