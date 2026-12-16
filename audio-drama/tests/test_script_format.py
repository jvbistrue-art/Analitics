from pathlib import Path

from audio_drama.models import ChapterScript
from audio_drama.script_format import markdown_to_script, save_script, script_to_markdown
from audio_drama.stages.render_script import draft_from_chapter_text


def test_demo_script_roundtrip(tmp_path: Path) -> None:
    demo = Path(__file__).resolve().parents[1] / "examples" / "demo-chapter" / "script.json"
    script = ChapterScript.model_validate_json(demo.read_text(encoding="utf-8"))
    assert script.narrator().id == "narrator"
    assert all(scene.sound.ambient and scene.sound.music for scene in script.scenes)
    md = script_to_markdown(script)
    assert "Персонажи" in md
    assert "Окружение / ambient" in md
    assert "[laughs]" in md
    parsed = markdown_to_script(md)
    assert parsed.chapter_id == script.chapter_id
    assert len(parsed.characters) == len(script.characters)
    assert len(parsed.scenes[0].lines) == len(script.scenes[0].lines)
    save_script(tmp_path, script)
    assert (tmp_path / "script.md").exists()
    assert (tmp_path / "script.json").exists()


def test_draft_marks_narrator_separate() -> None:
    text = "Глава 1\n\nБыл вечер.\n\n— Привет!\n"
    script = draft_from_chapter_text(text, chapter_id="chapter-01")
    assert script.narrator().role == "narrator"
    speakers = {line.speaker for scene in script.scenes for line in scene.lines}
    assert "narrator" in speakers
