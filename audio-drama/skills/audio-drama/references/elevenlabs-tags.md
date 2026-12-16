# ElevenLabs performance tags

Use inside `line.text` for expressive models (`eleven_v3` / current dialogue model).

Common tags (English tags are understood more reliably):

- `[laughs]`, `[laughs softly]`, `[chuckles]`
- `[sighs]`, `[gasps]`
- `[whispers]`, `[shouts]`
- `[pause]`, `[short pause]`, `[long pause]`
- Free direction: `[gently teasing]`, `[warmly]`, `[afraid]`, `[angry]`

Also set `emotion` on the line. If text has no leading `[...]` tag and emotion is not `neutral`/`calm`, the TTS stage prefixes `[emotion]`.

Narrator lines: prefer clean prose; light `[pause]` only when needed.
