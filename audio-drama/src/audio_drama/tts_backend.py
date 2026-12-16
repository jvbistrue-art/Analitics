from __future__ import annotations

import os
from typing import Literal

Backend = Literal["fish", "elevenlabs"]


def get_backend() -> Backend:
    value = os.getenv("TTS_BACKEND", "fish").strip().lower()
    if value not in {"fish", "elevenlabs"}:
        raise ValueError(f"Unknown TTS_BACKEND={value!r}; use fish or elevenlabs")
    return value  # type: ignore[return-value]
