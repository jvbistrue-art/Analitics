"""Build the mandatory pre-audio script artifacts.

Agents should refine character briefs, scene sound descriptions, and
line emotions. This stage produces a structured draft from chapter text
so the human-readable script.md always exists before cast/tts.
"""

from __future__ import annotations

import re
from pathlib import Path

from audio_drama.models import Character, ChapterScript, Line, Scene, SceneSound
from audio_drama.project import ensure_dirs
from audio_drama.script_format import load_script, save_script

DIALOGUE_RE = re.compile(r"^[—\-–]\s*(.+)$")
QUOTE_RE = re.compile(r"[«\"]([^»\"]+)[»\"]")


def _default_narrator() -> Character:
    return Character(
        id="narrator",
        name="Автор",
        role="narrator",
        voice_brief=(
            "Спокойный взрослый рассказчик, чистый русский, тёплый нейтральный тембр, "
            "ровная дикция, без театральной утрировки"
        ),
        personality="Наблюдательный, ясный",
        accent_or_speech="Литературный русский",
        notes="Голос автора всегда отдельный от персонажей",
    )


def _default_unknown() -> Character:
    return Character(
        id="speaker_unknown",
        name="Неизвестный",
        role="character",
        voice_brief="Уточнить по контексту главы: пол, возраст, тембр, характер",
        notes="Замените id/имя и voice_brief после разбора персонажей",
    )


def _guess_scene_sound(text: str) -> SceneSound:
    lower = text.lower()
    ambient = "тихое нейтральное помещение, лёгкий комнатный шум"
    music = "сдержанная нейтральная подложка, низкая громкость"
    ambient_tags = ["room_tone"]
    music_tags = ["neutral", "low"]

    rules = [
        (
            ("дожд", "ливень", "луж"),
            "дождливая улица: капли, далекий транспорт",
            "меланхоличная атмосферная подложка",
            ["rain", "street"],
            ["melancholy", "ambient"],
        ),
        (
            ("лес", "дерев", "ветк"),
            "лес: ветер в кронах, птицы далеко",
            "спокойная акустическая подложка",
            ["forest", "wind"],
            ["calm", "acoustic"],
        ),
        (
            ("ночь", "луна", "тёмн"),
            "ночь: тишина, редкие далекие звуки",
            "тёмная напряжённая дронь-подложка",
            ["night", "quiet"],
            ["dark", "tense"],
        ),
        (
            ("кафер", "кофейн", "ресторан", "трактир"),
            "кафе: приглушённый говор, звон посуды",
            "лёгкий джаз / акустика на фоне",
            ["cafe", "crowd_soft"],
            ["light", "jazz"],
        ),
        (
            ("море", "волн", "порт"),
            "берег: волны, чайки",
            "широкая воздушная подложка",
            ["sea", "waves"],
            ["open", "air"],
        ),
    ]
    for keys, amb, mus, at, mt in rules:
        if any(k in lower for k in keys):
            return SceneSound(ambient=amb, music=mus, ambient_tags=at, music_tags=mt)

    return SceneSound(
        ambient=ambient,
        music=music,
        ambient_tags=ambient_tags,
        music_tags=music_tags,
    )


def draft_from_chapter_text(
    chapter_text: str,
    *,
    chapter_id: str = "chapter-01",
    title: str | None = None,
) -> ChapterScript:
    raw_lines = [ln.rstrip() for ln in chapter_text.splitlines()]
    heading = title
    body_start = 0
    for i, ln in enumerate(raw_lines):
        if ln.strip():
            heading = heading or ln.strip().lstrip("#").strip()
            body_start = i + 1
            break
    body = "\n".join(raw_lines[body_start:]).strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]

    characters = [_default_narrator(), _default_unknown()]
    scene_sound = _guess_scene_sound(body)
    scene = Scene(
        id=f"{chapter_id}-sc01",
        title="Сцена 1",
        summary="Черновик: уточните границы сцен и описания звука",
        sound=scene_sound,
        lines=[],
    )

    line_i = 0
    for para in paragraphs:
        dialogue_lines = [m.group(1).strip() for m in DIALOGUE_RE.finditer(para)]
        if dialogue_lines:
            for spoken in dialogue_lines:
                line_i += 1
                scene.lines.append(
                    Line(
                        id=f"{chapter_id}_l{line_i:03d}",
                        speaker="speaker_unknown",
                        text=spoken,
                        emotion="neutral",
                        direction="Уточните говорящего и эмоцию",
                    )
                )
            continue

        # Mixed paragraph: narrative + quoted speech
        quotes = QUOTE_RE.findall(para)
        if quotes and len(quotes) == 1 and para.strip().startswith(("«", '"')):
            line_i += 1
            scene.lines.append(
                Line(
                    id=f"{chapter_id}_l{line_i:03d}",
                    speaker="speaker_unknown",
                    text=quotes[0],
                    emotion="neutral",
                    direction="Уточните говорящего",
                )
            )
            continue

        line_i += 1
        scene.lines.append(
            Line(
                id=f"{chapter_id}_l{line_i:03d}",
                speaker="narrator",
                text=para,
                emotion="calm",
            )
        )

    return ChapterScript(
        title=heading or chapter_id,
        chapter_id=chapter_id,
        language="ru",
        characters=characters,
        scenes=[scene],
        notes=(
            "Черновик авторазметки. Перед cast/tts агент должен: "
            "1) заменить speaker_unknown на реальных персонажей с voice_brief; "
            "2) разрезать на сцены с описаниями ambient/music; "
            "3) проставить emotion и sfx; "
            "4) оставить narrator отдельным голосом автора."
        ),
    )


def run_render_script(
    project: Path,
    *,
    chapter_id: str | None = None,
    force: bool = False,
) -> tuple[Path, Path]:
    ensure_dirs(project)
    md_path = project / "script.md"
    json_path = project / "script.json"
    # Prefer an existing crafted script (json and/or md) unless --force.
    if not force and (json_path.exists() or md_path.exists()):
        script = load_script(project)
        return save_script(project, script)

    source_dir = project / "source"
    chapter_files = sorted(source_dir.glob("chapter-*.txt"))
    if not chapter_files:
        raise FileNotFoundError(
            f"No chapter-*.txt in {source_dir}. Run ingest first."
        )
    if chapter_id:
        chosen = source_dir / f"{chapter_id}.txt"
        if not chosen.exists():
            raise FileNotFoundError(chosen)
    else:
        chosen = chapter_files[0]
        chapter_id = chosen.stem

    draft = draft_from_chapter_text(
        chosen.read_text(encoding="utf-8"),
        chapter_id=chapter_id,
    )
    return save_script(project, draft)
