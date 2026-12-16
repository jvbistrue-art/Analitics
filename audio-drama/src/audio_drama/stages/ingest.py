from __future__ import annotations

import re
from pathlib import Path

from audio_drama.project import ensure_dirs

CHAPTER_SPLIT_RE = re.compile(
    r"(?m)^(#{1,3}\s+.+|Глава\s+\d+[^\n]*|CHAPTER\s+\d+[^\n]*)$"
)


def _read_source(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".markdown"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".epub":
        try:
            import ebooklib
            from bs4 import BeautifulSoup
            from ebooklib import epub
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install ebooklib and beautifulsoup4 for epub support") from exc
        book = epub.read_epub(str(path))
        parts: list[str] = []
        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            parts.append(soup.get_text("\n", strip=True))
        return "\n\n".join(parts)
    raise ValueError(f"Unsupported source type: {path.suffix}")


def split_chapters(text: str) -> list[tuple[str, str]]:
    matches = list(CHAPTER_SPLIT_RE.finditer(text))
    if not matches:
        body = text.strip()
        return [("chapter-01", body)] if body else []

    chapters: list[tuple[str, str]] = []
    for i, match in enumerate(matches):
        title = match.group(1).lstrip("#").strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        cid = f"chapter-{i + 1:02d}"
        chapters.append((cid, f"{title}\n\n{body}".strip()))
    return chapters


def run_ingest(project: Path, source: Path | None = None) -> list[Path]:
    ensure_dirs(project)
    source_dir = project / "source"
    if source is not None:
        text = _read_source(source)
        (source_dir / "book_raw.txt").write_text(text, encoding="utf-8")
    else:
        candidates = sorted(source_dir.glob("*"))
        text_files = [p for p in candidates if p.suffix.lower() in {".txt", ".md", ".markdown", ".epub"}]
        if not text_files:
            raise FileNotFoundError(f"No source text in {source_dir}")
        # Prefer an already-split chapter file named chapter-*.txt
        chapter_files = sorted(source_dir.glob("chapter-*.txt"))
        if chapter_files:
            return chapter_files
        text = _read_source(text_files[0])

    written: list[Path] = []
    for cid, body in split_chapters(text):
        out = source_dir / f"{cid}.txt"
        out.write_text(body + "\n", encoding="utf-8")
        written.append(out)
    return written
