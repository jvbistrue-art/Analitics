"""Human-readable script.md <-> ChapterScript.

The markdown script is the gate before any TTS / mix:
characters (for voice pick), scenes (ambient + music briefs),
narrator as a separate voice, tagged dialogue lines.
"""

from __future__ import annotations

import re
from pathlib import Path

from audio_drama.models import Character, ChapterScript, Line, Scene, SceneSound

LINE_HEADER_RE = re.compile(
    r"^###\s+\[(?P<speaker>[^\|\]]+?)"
    r"(?:\s*\|\s*(?P<emotion>[^\|\]]+?))?"
    r"(?:\s*\|\s*(?P<rest>[^\]]+))?\]\s*$"
)


def script_to_markdown(script: ChapterScript) -> str:
    lines: list[str] = [
        f"# {script.title}",
        "",
        f"> chapter_id: `{script.chapter_id}` · language: `{script.language}`",
        "",
        "## Персонажи (для выбора голоса)",
        "",
        "Голос **автора** всегда отдельный (`narrator`). Остальные — по `voice_brief`.",
        "",
    ]

    for ch in script.characters:
        role = "Автор / нарратор" if ch.role == "narrator" or ch.id == "narrator" else "Персонаж"
        lines.extend(
            [
                f"### `{ch.id}` — {ch.name} ({role})",
                f"- **Описание голоса:** {ch.voice_brief}",
            ]
        )
        if ch.personality:
            lines.append(f"- **Характер:** {ch.personality}")
        if ch.accent_or_speech:
            lines.append(f"- **Речь:** {ch.accent_or_speech}")
        if ch.notes:
            lines.append(f"- **Заметки:** {ch.notes}")
        lines.append("")

    if script.notes:
        lines.extend(["## Заметки к главе", "", script.notes, ""])

    lines.append("## Сцены и реплики")
    lines.append("")

    for scene in script.scenes:
        lines.extend(
            [
                f"## Сцена `{scene.id}`: {scene.title}",
                "",
            ]
        )
        if scene.summary:
            lines.extend([f"*{scene.summary}*", ""])
        lines.extend(
            [
                "### Звук сцены (до генерации)",
                f"- **Окружение / ambient:** {scene.sound.ambient}",
                f"- **Музыка:** {scene.sound.music}",
            ]
        )
        if scene.sound.ambient_tags:
            lines.append(f"- **ambient tags:** {', '.join(scene.sound.ambient_tags)}")
        if scene.sound.music_tags:
            lines.append(f"- **music tags:** {', '.join(scene.sound.music_tags)}")
        lines.append("")
        lines.append("### Реплики")
        lines.append("")

        for line in scene.lines:
            header_parts = [line.speaker, line.emotion or "neutral"]
            if line.sfx:
                header_parts.append("sfx:" + ",".join(line.sfx))
            if line.direction:
                header_parts.append("dir:" + line.direction.replace("|", "/"))
            header = " | ".join(header_parts)
            lines.append(f"### [{header}]")
            lines.append(f"<!-- line_id: {line.id} -->")
            lines.append(line.text.strip())
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(
        "Этот файл — обязательный артефакт перед `cast` / `tts` / `soundscape` / `mix`. "
        "Правите персонажей, описания сцен и теги реплик здесь или в `script.json`."
    )
    lines.append("")
    return "\n".join(lines)


def _parse_characters(block: str) -> list[Character]:
    characters: list[Character] = []
    parts = re.split(r"^###\s+`", block, flags=re.M)
    for part in parts[1:]:
        header, _, body = part.partition("\n")
        m = re.match(r"([^`]+)`\s*—\s*(.+?)\s*\(([^)]+)\)\s*$", header.strip())
        if not m:
            continue
        cid, name, role_label = m.group(1), m.group(2), m.group(3)
        role = "narrator" if "автор" in role_label.lower() or cid == "narrator" else "character"
        fields: dict[str, str] = {}
        for line in body.splitlines():
            line = line.strip()
            if line.startswith("- **Описание голоса:**"):
                fields["voice_brief"] = line.split(":", 1)[1].strip()
            elif line.startswith("- **Характер:**"):
                fields["personality"] = line.split(":", 1)[1].strip()
            elif line.startswith("- **Речь:**"):
                fields["accent_or_speech"] = line.split(":", 1)[1].strip()
            elif line.startswith("- **Заметки:**"):
                fields["notes"] = line.split(":", 1)[1].strip()
        characters.append(
            Character(
                id=cid,
                name=name.strip(),
                role=role,  # type: ignore[arg-type]
                voice_brief=fields.get("voice_brief", ""),
                personality=fields.get("personality", ""),
                accent_or_speech=fields.get("accent_or_speech", ""),
                notes=fields.get("notes", ""),
            )
        )
    return characters


def _parse_line_meta(rest: str | None) -> tuple[list[str], str]:
    sfx: list[str] = []
    direction = ""
    if not rest:
        return sfx, direction
    for chunk in rest.split("|"):
        chunk = chunk.strip()
        if chunk.startswith("sfx:"):
            sfx = [x.strip() for x in chunk[4:].split(",") if x.strip()]
        elif chunk.startswith("dir:"):
            direction = chunk[4:].strip()
    return sfx, direction


def markdown_to_script(text: str) -> ChapterScript:
    text = text.strip()
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else "Untitled"

    meta_m = re.search(r"chapter_id:\s*`([^`]+)`\s*·\s*language:\s*`([^`]+)`", text)
    chapter_id = meta_m.group(1) if meta_m else "chapter-01"
    language = meta_m.group(2) if meta_m else "ru"

    char_m = re.search(
        r"## Персонажи.*?\n(.*?)(?=\n## Заметки|\n## Сцены|\Z)",
        text,
        re.S,
    )
    characters = _parse_characters(char_m.group(1) if char_m else "")

    notes = ""
    notes_m = re.search(r"## Заметки к главе\n+(.*?)(?=\n## Сцены|\Z)", text, re.S)
    if notes_m:
        notes = notes_m.group(1).strip()

    scenes: list[Scene] = []
    scene_blocks = re.split(r"^## Сцена\s+`", text, flags=re.M)
    for block in scene_blocks[1:]:
        header, _, body = block.partition("\n")
        sm = re.match(r"([^`]+)`:\s*(.+)$", header.strip())
        if not sm:
            continue
        scene_id, scene_title = sm.group(1), sm.group(2).strip()
        summary = ""
        sum_m = re.search(r"^\*(.+)\*\s*$", body, re.M)
        if sum_m:
            summary = sum_m.group(1).strip()

        ambient = music = ""
        ambient_tags: list[str] = []
        music_tags: list[str] = []
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("- **Окружение / ambient:**"):
                ambient = s.split(":", 1)[1].strip()
            elif s.startswith("- **Музыка:**"):
                music = s.split(":", 1)[1].strip()
            elif s.startswith("- **ambient tags:**"):
                ambient_tags = [t.strip() for t in s.split(":", 1)[1].split(",") if t.strip()]
            elif s.startswith("- **music tags:**"):
                music_tags = [t.strip() for t in s.split(":", 1)[1].split(",") if t.strip()]

        lines: list[Line] = []
        # Split on line headers
        chunks = re.split(r"(?=^###\s+\[)", body, flags=re.M)
        for chunk in chunks:
            hm = LINE_HEADER_RE.match(chunk.strip().splitlines()[0]) if chunk.strip() else None
            if not hm:
                continue
            speaker = hm.group("speaker").strip()
            emotion = (hm.group("emotion") or "neutral").strip()
            sfx, direction = _parse_line_meta(hm.group("rest"))
            id_m = re.search(r"<!--\s*line_id:\s*([^\s]+)\s*-->", chunk)
            line_id = id_m.group(1) if id_m else f"{scene_id}_l{len(lines)+1:03d}"
            # spoken text: after optional comment, until blank double or next header
            body_lines = chunk.splitlines()[1:]
            spoken: list[str] = []
            for bl in body_lines:
                if bl.strip().startswith("<!--"):
                    continue
                if bl.startswith("### ["):
                    break
                spoken.append(bl)
            spoken_text = "\n".join(spoken).strip()
            lines.append(
                Line(
                    id=line_id,
                    speaker=speaker,
                    text=spoken_text,
                    emotion=emotion,
                    direction=direction,
                    sfx=sfx,
                )
            )

        scenes.append(
            Scene(
                id=scene_id,
                title=scene_title,
                summary=summary,
                sound=SceneSound(
                    ambient=ambient,
                    music=music,
                    ambient_tags=ambient_tags,
                    music_tags=music_tags,
                ),
                lines=lines,
            )
        )

    script = ChapterScript(
        title=title,
        chapter_id=chapter_id,
        language=language,
        characters=characters,
        scenes=scenes,
        notes=notes,
    )
    script.narrator()  # validate
    return script


def load_script(project_dir: Path) -> ChapterScript:
    json_path = project_dir / "script.json"
    md_path = project_dir / "script.md"
    if json_path.exists():
        return ChapterScript.model_validate_json(json_path.read_text(encoding="utf-8"))
    if md_path.exists():
        return markdown_to_script(md_path.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"No script.json or script.md in {project_dir}")


def save_script(project_dir: Path, script: ChapterScript) -> tuple[Path, Path]:
    project_dir.mkdir(parents=True, exist_ok=True)
    json_path = project_dir / "script.json"
    md_path = project_dir / "script.md"
    json_path.write_text(
        script.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(script_to_markdown(script), encoding="utf-8")
    return md_path, json_path
