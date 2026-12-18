"""Command line interface: python resume.py <command> [options]."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

from . import gallery, layouts, profile, tex
from .paths import LAYOUTS_DIR, PROFILE, PYLIBS_DIR, RESUMES_DIR, TECTONIC_CACHE, rel

RESUME_TOML = "resume.toml"
COPY_IGNORE = shutil.ignore_patterns("preview.pdf", "preview.png", "layout.toml", ".preview-build",
                                     "_build", "*.aux", "*.log", "*.out", "*.synctex.gz", "*.fdb_latexmk",
                                     "*.fls", "*.xdv")


def _out(msg: str = "") -> None:
    print(msg)


def _fail(msg: str, code: int = 1) -> int:
    print(f"error: {msg}", file=sys.stderr)
    return code


def _open(path: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)])
    else:
        subprocess.run(["xdg-open", str(path)])


def _no_engine() -> int:
    return _fail("no TeX engine found. Run `python resume.py setup` to download portable Tectonic "
                 "into tools/ (or install TeX Live / MiKTeX).")


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text.strip()).strip("-") or "resume"


# ── profile ────────────────────────────────────────────────────────────────────

def cmd_init(args) -> int:
    if profile.init(force=args.force):
        _out(f"Created {rel(PROFILE)} from the example. Fill it in (or let the agent ask you).")
    else:
        _out(f"{rel(PROFILE)} already exists (use --force to reset it).")
    return 0


def cmd_check(args) -> int:
    if not PROFILE.exists():
        _out(f"Profile  MISSING ({rel(PROFILE)})")
        _out("Next     run `python resume.py init`, then ask the user for the required fields.")
        return 1
    try:
        data = profile.load()
    except Exception as exc:  # noqa: BLE001
        return _fail(f"{rel(PROFILE)} is not valid TOML: {exc}")
    missing, warnings, derived = profile.validate(data)
    photo = profile.find_photo(data)
    _out(f"Profile  {rel(PROFILE)}")
    _out(f"Name     {profile.display_name(data) or '-'}")
    if derived.get("phone"):
        _out(f"Phone    {derived['phone']}   ({derived['phone_note']})")
    _out(f"Photo    {rel(photo) if photo else 'none (put photo.jpg/png in personal_data/)'}")
    if missing:
        _out("Missing  (ask the user, then save the answers into profile.toml):")
        for m in missing:
            _out(f"  - {m}")
    if warnings and not args.quiet:
        _out("Notes")
        for w in warnings:
            _out(f"  - {w}")
    _out("Status   " + ("INCOMPLETE" if missing else "OK - all required fields present"))
    return 2 if missing else 0


# ── engine / setup ─────────────────────────────────────────────────────────────

def _dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.exists() else 0


def cmd_doctor(args) -> int:
    _out(f"Python   {sys.version.split()[0]} ({sys.executable})")
    engines = tex.available()
    chosen = tex.choose()
    if engines:
        for e in engines:
            mark = "*" if chosen and e == chosen else " "
            _out(f"Engine {mark} {e.describe()}")
    else:
        _out("Engine   NONE - run `python resume.py setup`")
    if TECTONIC_CACHE.exists():
        _out(f"Cache    {rel(TECTONIC_CACHE)} ({_dir_size(TECTONIC_CACHE) / 2**20:.0f} MB, enables --offline)")
    png = (PYLIBS_DIR / "pymupdf").exists() or any(shutil.which(t) for t in ("pdftoppm", "mutool", "magick"))
    _out(f"Previews {'PNG thumbnails' if png else 'embedded PDF (run `setup --previews` for PNG thumbnails)'}")
    lays = layouts.all_layouts()
    _out(f"Layouts  {len(lays)}: {', '.join(l.id for l in lays) or '-'}")
    resumes = _resume_dirs()
    _out(f"Resumes  {len(resumes)}: {', '.join(d.name for d in resumes) or '-'}")
    if PROFILE.exists():
        missing, _, _ = profile.validate(profile.load())
        _out(f"Profile  {'OK' if not missing else f'{len(missing)} required field(s) missing - run check'}")
    else:
        _out("Profile  missing - run `python resume.py init`")
    return 0 if engines else 1


def cmd_setup(args) -> int:
    from . import setup_tools

    ok = True
    if not args.previews_only:
        try:
            ok = setup_tools.install_tectonic(args.version, force=args.force)
        except Exception as exc:  # noqa: BLE001
            return _fail(f"download failed: {exc}")
    if ok and args.previews:
        ok = setup_tools.install_previews()
    if ok and not args.no_warm and not args.previews_only:
        _out("Warming the LaTeX package cache by building every layout preview "
             "(first run downloads packages; afterwards --offline works)...")
        args.ids, args.force, args.offline = [], True, False
        cmd_previews(args)
    return 0 if ok else 1


# ── layouts ────────────────────────────────────────────────────────────────────

def cmd_layouts(args) -> int:
    lays = layouts.all_layouts()
    if not lays:
        _out(f"No layouts in {rel(LAYOUTS_DIR)}/. Add a folder per template (see layouts/README.md).")
        return 0
    w = max(len(l.id) for l in lays)
    for l in lays:
        prev = "png" if l.preview_png.exists() else "pdf" if l.preview_pdf.exists() else "-"
        flags = f"engine={l.engine} photo={'yes' if l.photo else 'no'} preview={prev}"
        _out(f"{l.id:<{w}}  {l.name} | {flags}")
        if args.long and l.description:
            _out(f"{'':<{w}}  {l.description}")
        for p in l.problems:
            _out(f"{'':<{w}}  ! {p}")
    return 0


def cmd_previews(args) -> int:
    lays = layouts.all_layouts()
    if args.ids:
        lays = [l for l in lays if l.id in args.ids]
    todo = [l for l in lays if not l.problems and (args.force or not l.preview_pdf.exists())]
    if not todo:
        _out("All previews are up to date (use --force to rebuild).")
        return 0
    failures = 0
    for l in todo:
        engine = tex.choose(l.engine)
        if not engine:
            return _no_engine()
        print(f"Preview  {l.id} ... ", end="", flush=True)
        res = gallery.build_preview(l, engine, offline=getattr(args, "offline", False))
        if res.ok:
            _out("ok" + ("" if l.preview_png.exists() else " (pdf only)"))
        else:
            failures += 1
            _out("FAILED")
            _out(_indent(res.excerpt))
            for h in res.hints:
                _out(f"  hint: {h}")
    return 1 if failures else 0


def cmd_gallery(args) -> int:
    lays = layouts.all_layouts()
    if not args.no_build and tex.choose() and any(not l.preview_pdf.exists() for l in lays if not l.problems):
        ns = argparse.Namespace(ids=[], force=False, offline=args.offline)
        cmd_previews(ns)
        lays = layouts.all_layouts()
    path = gallery.write_gallery(lays)
    _out(f"Gallery  {rel(path)}  ({len(lays)} layouts: {', '.join(l.id for l in lays)})")
    if args.open:
        webbrowser.open(path.as_uri())
    return 0


# ── resumes ────────────────────────────────────────────────────────────────────

def _resume_dirs() -> list[Path]:
    if not RESUMES_DIR.exists():
        return []
    return [d for d in sorted(RESUMES_DIR.iterdir()) if d.is_dir() and not d.name.startswith((".", "_"))]


def _read_resume_cfg(d: Path) -> dict:
    f = d / RESUME_TOML
    return profile.tomllib.loads(f.read_text("utf-8")) if f.exists() else {}


def cmd_new(args) -> int:
    lay = layouts.get(args.layout)
    if not lay:
        avail = ", ".join(l.id for l in layouts.all_layouts())
        return _fail(f"unknown layout '{args.layout}'. Available: {avail}")
    if lay.problems:
        return _fail(f"layout '{lay.id}' has problems: {'; '.join(lay.problems)}")
    name = _slug(args.name)
    dest = RESUMES_DIR / name
    if dest.exists():
        if not args.force:
            return _fail(f"{rel(dest)} already exists. Edit it and `build {name}`, or pass --force to recreate it.")
        shutil.rmtree(dest)
    shutil.copytree(lay.dir, dest, ignore=COPY_IGNORE)

    data = profile.load() if PROFILE.exists() else {}
    photo = profile.find_photo(data)
    photo_note = "none"
    if photo:
        for old in dest.glob("photo.*"):
            old.unlink()
        ext = ".jpg" if photo.suffix.lower() == ".jpeg" else photo.suffix.lower()
        shutil.copyfile(photo, dest / f"photo{ext}")
        photo_note = f"photo{ext} (copied from {rel(photo)})"

    who = profile.display_name(data)
    output = f"{_slug(who).replace('-', '_')}_Resume.pdf" if who else f"{name}.pdf"
    (dest / RESUME_TOML).write_text(
        "# Build settings for this resume (used by `python resume.py build`).\n"
        f'layout = "{lay.id}"        # layout it was created from (informational)\n'
        f'main = "{lay.main}"         # file that gets compiled\n'
        f'output = "{output}"   # name of the generated PDF\n'
        f'engine = "{lay.engine}"         # auto | tectonic | xelatex | lualatex | pdflatex\n',
        encoding="utf-8")
    _out(f"Created  {rel(dest)}/ from layout '{lay.id}'")
    _out(f"Edit     {rel(dest / lay.main)}  (replace the sample content)")
    _out(f"Photo    {photo_note}")
    _out(f"Build    python resume.py build {name}")
    return 0


def _resolve_targets(args) -> list[Path] | None:
    if args.all:
        return _resume_dirs()
    if not args.names:
        dirs = _resume_dirs()
        if len(dirs) == 1:
            return dirs
        _fail("name the resume to build: " + (", ".join(d.name for d in dirs) or "(none yet - use `new`)"))
        return None
    out = []
    for n in args.names:
        p = RESUMES_DIR / n
        if not p.is_dir():
            p = Path(n).resolve()
        if not p.is_dir():
            _fail(f"no resume folder '{n}'")
            return None
        out.append(p)
    return out


def _pages(log: Path) -> str:
    if log.exists():
        m = re.search(r"Output written on .*?\((\d+) pages?", log.read_text("utf-8", "replace"))
        if m:
            return m.group(1)
    return "?"


def cmd_build(args) -> int:
    targets = _resolve_targets(args)
    if targets is None:
        return 1
    failures = 0
    for d in targets:
        cfg = _read_resume_cfg(d)
        main = cfg.get("main") or layouts._detect_main(d)
        if not main or not (d / main).exists():
            failures += 1
            _fail(f"{rel(d)}: main file not found (set `main` in {RESUME_TOML})")
            continue
        engine = tex.choose(args.engine or cfg.get("engine", "auto"))
        if not engine:
            return _no_engine()
        first_run = engine.portable and not TECTONIC_CACHE.exists() and not args.offline
        note = " (first run: downloading LaTeX packages...)" if first_run else ""
        print(f"Build    {rel(d)}/{main} with {engine.describe()}{note} ... ", end="", flush=True)
        build_dir = d / "_build"
        res = tex.compile_tex(d, main, build_dir, engine, offline=args.offline, verbose=args.verbose)
        if not res.ok:
            failures += 1
            _out("FAILED")
            _out(_indent(res.excerpt))
            for h in res.hints:
                _out(f"  hint: {h}")
            _out(f"  full log: {rel(build_dir / (Path(main).stem + '.log'))}")
            continue
        output = d / (cfg.get("output") or f"{d.name}.pdf")
        try:
            shutil.copyfile(res.pdf, output)
        except PermissionError:
            failures += 1
            _out("FAILED")
            _out(f"  cannot write {rel(output)} - is it open in a PDF viewer? Close it and rebuild.")
            continue
        pages = _pages(build_dir / (Path(main).stem + ".log"))
        _out(f"ok\nPDF      {rel(output)}  ({pages} page{'s' if pages != '1' else ''})")
        if args.open:
            _open(output)
    return 1 if failures else 0


def cmd_list(args) -> int:
    dirs = _resume_dirs()
    if not dirs:
        _out("No resumes yet. Create one with `python resume.py new <name> --layout <id>`.")
    for d in dirs:
        cfg = _read_resume_cfg(d)
        out = d / (cfg.get("output") or f"{d.name}.pdf")
        built = "built" if out.exists() else "not built"
        _out(f"{d.name:<24} layout={cfg.get('layout', '?'):<16} {built}")
    return 0


def _indent(text: str) -> str:
    return "\n".join("  | " + line for line in text.splitlines())


# ── argument parsing ───────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass

    p = argparse.ArgumentParser(prog="resume", description="LaTeX resume builder. Agents edit .tex; this compiles it.")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="<command>")

    s = sub.add_parser("init", help="create personal_data/profile.toml from the example")
    s.add_argument("--force", action="store_true", help="overwrite an existing profile")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("check", help="validate the profile; lists missing required fields")
    s.add_argument("-q", "--quiet", action="store_true", help="hide non-blocking notes")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("doctor", help="show engine, cache, layouts, resumes and profile status")
    s.set_defaults(func=cmd_doctor)

    s = sub.add_parser("setup", help="download portable Tectonic into tools/ and warm its cache")
    s.add_argument("--version", default="latest", help="Tectonic version, e.g. 0.17.0 (default: latest)")
    s.add_argument("--force", action="store_true", help="reinstall even if present")
    s.add_argument("--previews", action="store_true", help="also install PyMuPDF for PNG thumbnails")
    s.add_argument("--previews-only", action="store_true", help=argparse.SUPPRESS)
    s.add_argument("--no-warm", action="store_true", help="skip building layout previews afterwards")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("layouts", help="list available layouts")
    s.add_argument("-l", "--long", action="store_true", help="include descriptions")
    s.set_defaults(func=cmd_layouts)

    s = sub.add_parser("previews", help="compile layout previews (preview.pdf / preview.png)")
    s.add_argument("ids", nargs="*", help="layout ids (default: all missing)")
    s.add_argument("--force", action="store_true", help="rebuild existing previews")
    s.add_argument("--offline", action="store_true", help="use only cached LaTeX packages")
    s.set_defaults(func=cmd_previews)

    s = sub.add_parser("gallery", help="write layouts/gallery.html: a card grid to pick a layout")
    s.add_argument("--open", action="store_true", help="open it in the browser")
    s.add_argument("--no-build", action="store_true", help="don't compile missing previews")
    s.add_argument("--offline", action="store_true", help="use only cached LaTeX packages")
    s.set_defaults(func=cmd_gallery)

    s = sub.add_parser("new", help="create resumes/<name>/ from a layout (copies files + photo)")
    s.add_argument("name", help="resume name, e.g. acme-backend-dev")
    s.add_argument("-l", "--layout", required=True, help="layout id (see `layouts`)")
    s.add_argument("--force", action="store_true", help="delete and recreate an existing resume folder")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("build", help="compile resumes/<name>/ to PDF")
    s.add_argument("names", nargs="*", help="resume name(s) or folder path(s)")
    s.add_argument("--all", action="store_true", help="build every resume")
    s.add_argument("--engine", help="override: tectonic | xelatex | lualatex | pdflatex")
    s.add_argument("--offline", action="store_true", help="use only cached LaTeX packages")
    s.add_argument("--open", action="store_true", help="open the PDF afterwards")
    s.add_argument("-v", "--verbose", action="store_true", help="print full engine output")
    s.set_defaults(func=cmd_build)

    s = sub.add_parser("list", help="list resumes")
    s.set_defaults(func=cmd_list)

    args = p.parse_args(argv)
    return args.func(args)
