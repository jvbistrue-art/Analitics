from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import typer
from rich import print

from audio_drama.project import resolve_project
from audio_drama.stages.cast import run_cast
from audio_drama.stages.ingest import run_ingest
from audio_drama.stages.mix import run_mix
from audio_drama.stages.render_script import run_render_script
from audio_drama.stages.soundscape import run_soundscape
from audio_drama.stages.tts import run_tts

app = typer.Typer(
    name="audio-drama",
    help="Book text → annotated script → cast → TTS → soundscape → mix",
    no_args_is_help=True,
)


def _load_dotenv(project: Path | None = None) -> None:
    candidates = [Path.cwd() / ".env"]
    if project is not None:
        candidates.insert(0, project / ".env")
        candidates.append(project.parent / ".env")
    # package root
    candidates.append(Path(__file__).resolve().parents[2] / ".env")
    for path in candidates:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)
        break


@app.command()
def ingest(
    project: Path = typer.Option(..., "--project", "-p", help="Project directory"),
    source: Optional[Path] = typer.Option(None, "--source", "-s", help="Book file"),
) -> None:
    """Split book text into chapter-*.txt under source/."""
    proj = resolve_project(project)
    files = run_ingest(proj, source=source)
    print(f"[green]ingest[/green]: {len(files)} chapter file(s) in {proj / 'source'}")


@app.command("render-script")
def render_script(
    project: Path = typer.Option(..., "--project", "-p"),
    chapter_id: Optional[str] = typer.Option(None, "--chapter-id"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing script"),
) -> None:
    """Create script.md + script.json (required before any audio generation)."""
    proj = resolve_project(project)
    md, js = run_render_script(proj, chapter_id=chapter_id, force=force)
    print(f"[green]render-script[/green]: {md}")
    print(f"  also wrote {js}")
    print(
        "[yellow]Перед cast/tts доработайте персонажей, сцены (ambient/music) "
        "и теги реплик.[/yellow]"
    )


@app.command()
def cast(
    project: Path = typer.Option(..., "--project", "-p"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Match voices to character voice_brief (Fish voice bank or ElevenLabs)."""
    proj = resolve_project(project)
    _load_dotenv(proj)
    from audio_drama.tts_backend import get_backend

    sheet = run_cast(proj, dry_run=dry_run)
    print(
        f"[green]cast[/green]: {proj / 'cast.json'} "
        f"({len(sheet.entries)} voices, backend={get_backend()})"
    )


@app.command()
def tts(
    project: Path = typer.Option(..., "--project", "-p"),
    line_id: Optional[str] = typer.Option(None, "--line-id"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Synthesize line audio (Fish Speech local server by default)."""
    proj = resolve_project(project)
    _load_dotenv(proj)
    from audio_drama.tts_backend import get_backend

    files = run_tts(proj, line_id=line_id, dry_run=dry_run)
    print(f"[green]tts[/green]: {len(files)} file(s), backend={get_backend()}")


@app.command()
def soundscape(
    project: Path = typer.Option(..., "--project", "-p"),
) -> None:
    """Pick ambient/music beds from scene descriptions."""
    proj = resolve_project(project)
    plan = run_soundscape(proj)
    print(f"[green]soundscape[/green]: {len(plan.picks)} scene pick(s) → soundscape.json")


@app.command()
def mix(
    project: Path = typer.Option(..., "--project", "-p"),
) -> None:
    """Mix speech + beds and write chapter markers."""
    proj = resolve_project(project)
    manifest = run_mix(proj)
    print(f"[green]mix[/green]: {proj / 'output' / manifest.output_file}")
    print(f"  chapters: {proj / 'output' / 'chapters.json'}")


@app.command()
def status(
    project: Path = typer.Option(..., "--project", "-p"),
) -> None:
    """Show which pipeline artifacts exist."""
    proj = resolve_project(project)
    _load_dotenv(proj)
    from audio_drama.fish_client import healthcheck
    from audio_drama.tts_backend import get_backend

    backend = get_backend()
    print(f"TTS_BACKEND={backend}")
    if backend == "fish":
        ok = healthcheck()
        mark = "[green]OK[/green]" if ok else "[red]DOWN[/red]"
        print(f"{mark}  fish server ({os.getenv('FISH_SPEECH_URL', 'http://127.0.0.1:8080')})")
    checks = [
        "source",
        "script.md",
        "script.json",
        "cast.json",
        "lines/manifest.json",
        "soundscape.json",
        "output/chapters.json",
    ]
    for rel in checks:
        path = proj / rel
        mark = "[green]OK[/green]" if path.exists() else "[red]MISSING[/red]"
        print(f"{mark}  {rel}")


if __name__ == "__main__":
    app()
