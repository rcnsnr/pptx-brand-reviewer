from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

WORKDIR_ENV = "BRAND_REVIEWER_API_WORKDIR_ROOT"
WORKDIR_PREFIX = "pptx-brand-reviewer-"


def workdir_root() -> Path:
    configured = os.environ.get(WORKDIR_ENV)
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(tempfile.gettempdir()) / "pptx-brand-reviewer"


@contextmanager
def deck_workdir(deck_id: str) -> Iterator[Path]:
    root = workdir_root()
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{WORKDIR_PREFIX}{deck_id}-", dir=root) as tmp:
        yield Path(tmp)
