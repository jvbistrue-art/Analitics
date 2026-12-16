from __future__ import annotations

from pathlib import Path


REQUIRED_BEFORE_AUDIO = ("script.md", "script.json")


def resolve_project(path: str | Path) -> Path:
    project = Path(path).expanduser().resolve()
    if not project.exists():
        raise FileNotFoundError(f"Project path does not exist: {project}")
    return project


def ensure_dirs(project: Path) -> None:
    for name in ("source", "lines", "beds", "output"):
        (project / name).mkdir(parents=True, exist_ok=True)


def require_script(project: Path) -> None:
    missing = [name for name in REQUIRED_BEFORE_AUDIO if not (project / name).exists()]
    if missing:
        raise FileNotFoundError(
            "Перед генерацией аудио нужен сценарий "
            f"({', '.join(REQUIRED_BEFORE_AUDIO)}). Отсутствует: {', '.join(missing)}. "
            "Сначала заполните сценарий (агент по skill) или `audio-drama render-script`."
        )
