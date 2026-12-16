# audio-drama

Пайплайн и портативный [Agent Skill](https://agentskills.io) для сборки русскоязычных аудиоспектаклей по тексту книги.

Перед любой генерацией звука пайплайн обязан получить **сценарий**: список персонажей (для выбора голосов), сцены с описанием ambient/музыки, отдельный голос автора и размеченные реплики (кто говорит, эмоции, звуки).

## Быстрый старт

```bash
cd audio-drama
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # впишите ELEVENLABS_API_KEY
```

Демо без API (только сценарий из текста):

```bash
audio-drama ingest --project examples/demo-chapter
audio-drama render-script --project examples/demo-chapter
# смотрите projects не нужны — demo лежит в examples/demo-chapter/
# артефакты: script.md + script.json
```

Полный прогон (нужен ключ ElevenLabs и `ffmpeg`):

```bash
audio-drama cast --project examples/demo-chapter
audio-drama tts --project examples/demo-chapter
audio-drama soundscape --project examples/demo-chapter
audio-drama mix --project examples/demo-chapter
```

## Skill для агента

Каталог [`skills/audio-drama`](skills/audio-drama) — формат Agent Skills (Cursor, Claude Code и др.). Скопируйте или сделайте symlink в `.agents/skills/audio-drama`.

Агент читает `SKILL.md`, заполняет/правит `script.md` + `script.json`, затем вызывает CLI-стадии.

## Стадии

| Команда | Результат |
| --- | --- |
| `ingest` | главы из txt/md/epub |
| `render-script` | `script.md` + `script.json` (обязательный текст до озвучки) |
| `cast` | `cast.json` — voice_id под описания персонажей (ElevenLabs) |
| `tts` | аудио реплик |
| `soundscape` | подбор ambient/музыки по описаниям сцен |
| `mix` | финальный файл + теги глав |

## TTS

ElevenLabs: русский, эмо-теги (`[laughs]`, `[whispers]`, …), Voice Library / Voice Design под описание персонажа. Голос автора (`narrator`) всегда отдельный.

## Права

Используйте только тексты, на которые у вас есть права.
