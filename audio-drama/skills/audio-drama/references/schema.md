# Script schema

Artifacts (both required before audio):

- `script.json` — source of truth for tools
- `script.md` — human-readable gate for review

## Character

| Field | Meaning |
| --- | --- |
| `id` | Stable id (`narrator`, `anna`, …) |
| `name` | Display name |
| `role` | `narrator` or `character` |
| `voice_brief` | Description used to pick/design a voice |
| `personality` | Optional |
| `accent_or_speech` | Optional |
| `notes` | Optional |

`narrator` must exist and is the author voice only.

## Scene

| Field | Meaning |
| --- | --- |
| `id` | e.g. `chapter-01-sc01` |
| `title` | Short scene title |
| `summary` | Optional |
| `sound.ambient` | Environment SFX brief (Russian prose) |
| `sound.music` | Music mood brief |
| `sound.ambient_tags` | Tokens matched to `assets/manifest.yaml` |
| `sound.music_tags` | Tokens matched to music beds |
| `lines` | Ordered dialogue/narration |

## Line

| Field | Meaning |
| --- | --- |
| `id` | Stable line id |
| `speaker` | Character id |
| `text` | Spoken words; may include `[laughs]`-style tags |
| `emotion` | Acting label (`calm`, `amused`, `warm`, …) |
| `direction` | Unspoken stage direction |
| `sfx` | One-shot sound ids tied to the line |

## Markdown header form

```markdown
### [ivan | warm | sfx:glass_rattle | dir:улыбается]
<!-- line_id: chapter-01_l004 -->
[laughs] Зато атмосфера.
```
