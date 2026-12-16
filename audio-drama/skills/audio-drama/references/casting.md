# Casting

## Fish Speech (default, `TTS_BACKEND=fish`)

1. Read each character `voice_brief`.
2. `audio-drama cast -p PROJECT` scores [`assets/voices/manifest.yaml`](../../assets/voices/manifest.yaml) tags/description and assigns unique `voice_id`s when possible.
3. Review `cast.json`. Swap `voice_id` manually if needed.
4. Put better reference WAVs in `assets/voices/` (10–30 seconds of clean Russian speech) and keep `transcript` exact.
5. Fish clones that sample on each `tts` call (inline `references`).

## ElevenLabs (`TTS_BACKEND=elevenlabs`)

Requires `ELEVENLABS_API_KEY`. Matches Voice Library by `voice_brief` text overlap.
