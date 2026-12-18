"""Discovering layouts (templates) in layouts/<id>/."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .paths import LAYOUTS_DIR
from .profile import tomllib

SKIP_DIRS = {"__pycache__", ".git", "_build", ".preview-build"}


@dataclass
class Layout:
    id: str
    dir: Path
    main: str
    name: str
    description: str = ""
    engine: str = "auto"
    photo: bool = False
    tags: list[str] = field(default_factory=list)
    source: str = ""
    problems: list[str] = field(default_factory=list)

    @property
    def preview_png(self) -> Path:
        return self.dir / "preview.png"

    @property
    def preview_pdf(self) -> Path:
        return self.dir / "preview.pdf"


def _detect_main(d: Path) -> str | None:
    candidates = sorted(d.rglob("*.tex"), key=lambda p: (len(p.relative_to(d).parts), p.name))
    preferred = ("main.tex", "resume.tex", "cv.tex", "template.tex")
    roots = [p for p in candidates if re.search(r"^\s*\\documentclass", p.read_text("utf-8", "replace"), re.M)]
    for name in preferred:
        for p in roots:
            if p.name.lower() == name:
                return p.relative_to(d).as_posix()
    return roots[0].relative_to(d).as_posix() if roots else None


def _guess_engine(text: str) -> str:
    if re.search(r"\\usepackage(\[[^\]]*\])?\{fontspec\}|\\setmainfont|\\usepackage\{polyglossia\}", text):
        return "xelatex"
    return "auto"


def load(d: Path) -> Layout:
    meta: dict = {}
    meta_file = d / "layout.toml"
    problems: list[str] = []
    if meta_file.exists():
        try:
            meta = tomllib.loads(meta_file.read_text("utf-8"))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"layout.toml unreadable: {exc}")
    main = meta.get("main") or _detect_main(d)
    if not main:
        problems.append("no .tex file with \\documentclass found")
        main = ""
    elif not (d / main).exists():
        problems.append(f"main file '{main}' does not exist")
    text = (d / main).read_text("utf-8", "replace") if main and (d / main).exists() else ""
    return Layout(
        id=d.name,
        dir=d,
        main=main,
        name=meta.get("name") or d.name.replace("-", " ").replace("_", " ").title(),
        description=meta.get("description", ""),
        engine=meta.get("engine") or _guess_engine(text),
        photo=bool(meta.get("photo", "includegraphics" in text and "photo" in text.lower())),
        tags=list(meta.get("tags", [])),
        source=meta.get("source", ""),
        problems=problems,
    )


def all_layouts() -> list[Layout]:
    if not LAYOUTS_DIR.exists():
        return []
    return [load(d) for d in sorted(LAYOUTS_DIR.iterdir())
            if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith((".", "_"))]


def get(layout_id: str) -> Layout | None:
    d = LAYOUTS_DIR / layout_id
    return load(d) if d.is_dir() else None
