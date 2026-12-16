# audio-drama

Пайплайн и портативный [Agent Skill](https://agentskills.io) для сборки русскоязычных аудиоспектаклей по тексту книги.

Перед любой генерацией звука пайплайн обязан получить **сценарий**: список персонажей (для выбора голосов), сцены с описанием ambient/музыки, отдельный голос автора и размеченные реплики (кто говорит, эмоции, звуки).

## Быстрый старт

```bash
cd audio-drama
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

### TTS: Fish Speech (по умолчанию, локально)

1. Скачайте веса S2-Pro (~24 GB VRAM рекомендуется; есть CPU-режим, но медленный):

```bash
pip install -U "huggingface_hub[cli]"
hf download fishaudio/s2-pro --local-dir ./fish-checkpoints/s2-pro
```

2. Поднимите API:

```bash
docker compose -f docker-compose.fish.yml up
# curl http://127.0.0.1:8080/v1/health  → {"status":"ok"}
```

3. Прогон проекта (пример — Куприн «Яма»):

```bash
audio-drama cast -p projects/kuprin-yama
audio-drama tts -p projects/kuprin-yama
audio-drama soundscape -p projects/kuprin-yama
audio-drama mix -p projects/kuprin-yama
```

Кастинг берёт референсы из [`assets/voices/`](assets/voices/) (сейчас espeak-заглушки — замените на 10–30 с живой русской речи). Эмоции в тексте: `[laughing]`, `[whisper]`, … (см. skill references).

Для более «сценичных» эмоций можно грузить **Drama 3** (см. комментарии в `docker-compose.fish.yml`, нужно много VRAM).

Smoke-тест без GPU (робот-голос, но весь пайплайн): `TTS_BACKEND=espeak`.

Опциональный облачный бэкенд: `TTS_BACKEND=elevenlabs` + `ELEVENLABS_API_KEY`.

### Только сценарий (без GPU)

```bash
audio-drama render-script -p projects/kuprin-yama
# правите script.md / script.json
```

## Skill для агента

[`skills/audio-drama`](skills/audio-drama) — формат Agent Skills (не только Cursor). Symlink: `.agents/skills/audio-drama`.

## Стадии

| Команда | Результат |
| --- | --- |
| `ingest` | главы из txt/md/epub |
| `render-script` | `script.md` + `script.json` |
| `cast` | `cast.json` — голоса из voice bank (Fish) или ElevenLabs |
| `tts` | аудио реплик |
| `soundscape` | ambient/музыка по сценам |
| `mix` | финал + теги глав |

## Права

Используйте только тексты, на которые у вас есть права. Веса Fish Speech — под FISH AUDIO COMMUNITY / Research License (см. upstream).
