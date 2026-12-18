"""Finding a TeX engine and compiling documents with short, readable errors."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .paths import TECTONIC_CACHE, TECTONIC_DIR

EXE = ".exe" if os.name == "nt" else ""
LATEX_ENGINES = ("xelatex", "lualatex", "pdflatex")


@dataclass
class Engine:
    kind: str          # "tectonic" | "latexmk" | "raw"
    exe: str
    flavor: str        # xetex for tectonic, else xelatex/lualatex/pdflatex
    portable: bool = False

    def describe(self) -> str:
        where = "portable, tools/tectonic" if self.portable else self.exe
        if self.kind == "tectonic":
            return f"tectonic ({where})"
        if self.kind == "latexmk":
            return f"latexmk -{self.flavor} ({self.exe})"
        return f"{self.flavor} ({self.exe})"


def portable_tectonic() -> Path | None:
    p = TECTONIC_DIR / f"tectonic{EXE}"
    return p if p.exists() else None


def available() -> list[Engine]:
    found: list[Engine] = []
    pt = portable_tectonic()
    if pt:
        found.append(Engine("tectonic", str(pt), "xetex", portable=True))
    sys_tect = shutil.which("tectonic")
    if sys_tect:
        found.append(Engine("tectonic", sys_tect, "xetex"))
    latexmk = shutil.which("latexmk")
    for flavor in LATEX_ENGINES:
        exe = shutil.which(flavor)
        if exe and latexmk:
            found.append(Engine("latexmk", latexmk, flavor))
        elif exe:
            found.append(Engine("raw", exe, flavor))
    return found


def choose(preferred: str = "auto") -> Engine | None:
    """Pick an engine. `preferred` is auto|tectonic|xelatex|lualatex|pdflatex."""
    engines = available()
    if not engines:
        return None
    preferred = (preferred or "auto").lower()
    if preferred in LATEX_ENGINES:
        for e in engines:
            if e.flavor == preferred:
                return e
        # Tectonic is XeTeX based: fine for xelatex, usually fine for pdflatex layouts.
    if preferred in ("auto", "tectonic", "xelatex", "pdflatex"):
        for e in engines:
            if e.kind == "tectonic":
                return e
    return engines[0]


@dataclass
class Result:
    ok: bool
    pdf: Path | None
    excerpt: str
    hints: list[str]


def compile_tex(workdir: Path, main: str, outdir: Path, engine: Engine, offline: bool = False,
                verbose: bool = False) -> Result:
    outdir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    stem = Path(main).stem

    if engine.kind == "tectonic":
        if engine.portable:
            env["TECTONIC_CACHE_DIR"] = str(TECTONIC_CACHE)
        cmd = [engine.exe, "--outdir", str(outdir), "--keep-logs", "--chatter", "minimal", main]
        if offline:
            cmd.insert(1, "--only-cached")
        runs = [cmd]
    elif engine.kind == "latexmk":
        flag = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}[engine.flavor]
        runs = [[engine.exe, flag, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
                 f"-outdir={outdir}", main]]
    else:
        one = [engine.exe, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
               f"-output-directory={outdir}", main]
        runs = [one, one]  # second pass for references / page numbers

    output = ""
    code = 0
    for cmd in runs:
        try:
            proc = subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=900)
        except subprocess.TimeoutExpired:
            return Result(False, None, "compilation timed out after 15 minutes", [])
        output += proc.stdout + proc.stderr
        code = proc.returncode
        if verbose:
            sys.stdout.write(proc.stdout + proc.stderr)
        if code != 0:
            break

    pdf = outdir / f"{stem}.pdf"
    log = outdir / f"{stem}.log"
    log_text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    if code == 0 and pdf.exists():
        return Result(True, pdf, "", [])
    excerpt = error_excerpt(log_text, output)
    return Result(False, None, excerpt, hints_for(excerpt + "\n" + log_text[-4000:]))


def error_excerpt(log_text: str, output: str, max_lines: int = 25) -> str:
    lines: list[str] = []
    for line in output.splitlines():
        if re.match(r"\s*(error|fatal)\b", line, re.I) and line.strip() not in lines:
            lines.append(line.strip())
    log_lines = log_text.splitlines()
    for i, line in enumerate(log_lines):
        if line.startswith("!") or re.match(r"^[^\s:]+\.(tex|cls|sty):\d+:", line):
            block = [line]
            for nxt in log_lines[i + 1:i + 6]:
                block.append(nxt)
                if nxt.startswith("l."):
                    break
            for b in block:
                if b.strip() and b not in lines:
                    lines.append(b)
        if len(lines) >= max_lines:
            break
    if not lines:
        tail = [l for l in output.splitlines() if l.strip()][-max_lines:]
        lines = tail or ["(no error output captured)"]
    return "\n".join(lines[:max_lines])


_HINTS = [
    (r"pdfgentounicode|glyphtounicode",
     "pdfTeX-only commands under XeTeX/Tectonic: wrap them as "
     "`\\usepackage{iftex}` + `\\ifPDFTeX \\input{glyphtounicode}\\pdfgentounicode=1 \\fi`."),
    (r"fontspec.*(requires|cannot be used)|Fatal Package fontspec",
     "Layout uses fontspec: it needs XeLaTeX/LuaLaTeX/Tectonic, not pdfLaTeX (set engine in resume.toml)."),
    (r"Misplaced alignment tab character &", "Unescaped `&` in text: write `\\&`."),
    (r"Missing \$ inserted", "Unescaped `_`, `^` or `$` in text: write `\\_`, `\\^{}`, `\\$`."),
    (r"You can't use `macro parameter character #'", "Unescaped `#` in text: write `\\#`."),
    (r"File `?([^'`]+)'? not found|cannot be found|not found in bundle",
     "A file/package is missing. Check the file name (case-sensitive), that it is in the resume "
     "folder, or drop --offline so Tectonic can download packages."),
    (r"The font .* cannot be found|Font .* not (found|loadable)",
     "A font is not installed. Put the .ttf/.otf files in the resume folder and use "
     "`\\setmainfont{Name}[Path=./]`, or switch to a TeX-bundled font."),
    (r"Undefined control sequence", "A command is not defined: typo, or a package/class is missing."),
    (r"Runaway argument|File ended while scanning", "An unclosed `{` brace — check the lines you last edited."),
]


def hints_for(text: str) -> list[str]:
    out = []
    for pattern, hint in _HINTS:
        if re.search(pattern, text, re.I) and hint not in out:
            out.append(hint)
    return out[:3]
