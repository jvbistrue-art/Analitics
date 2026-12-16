# Casting with ElevenLabs

1. Read each character `voice_brief`.
2. Run `audio-drama cast -p PROJECT` to write `cast.json`.
3. Review matches: distinct timbres for roles that share scenes; narrator must differ from all dialogue voices.
4. Override manually by editing `cast.json` (`voice_id`, `voice_name`, `status: manual`).
5. Re-run only changed speakers via `audio-drama tts -p PROJECT --line-id ...` after voice changes as needed.

`voice_brief` should mention: gender presentation, age band, pitch/timbre, energy, accent/manner.
