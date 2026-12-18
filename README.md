# LaTeX Resume Builder

An agent-driven resume builder that writes **LaTeX**, not HTML.

- **You own the output.** Every resume is a plain `.tex` file in `resumes/<name>/`. Change
  any text, color or spacing yourself and rebuild, no AI needed.
- **The AI only writes text.** An agent (Claude Code, Codex, Cursor, …) reads
  [`AGENTS.md`](AGENTS.md), fills a layout with your data and tailors it to a job. Compiling,
  validating, copying and previews are handled by a small CLI, so the agent uses fewer tokens.
- **Your data is entered once.** `personal_data/profile.toml` stores your details. The agent only
  asks for what's missing and saves your answers for next time.
- **Portable.** `python resume.py setup` downloads [Tectonic](https://tectonic-typesetting.github.io)
  (a single-file LaTeX engine) into `tools/` and caches the LaTeX packages there too. You don't
  need to install TeX Live or MiKTeX, and once the cache is filled you can build offline.

## Quick start

```bash
python resume.py setup          # one time: portable LaTeX engine (~100 MB with its package cache)
python resume.py init           # creates personal_data/profile.toml — fill it in (optional)
```

Put your picture in `personal_data/` as `photo.jpg` (or `.jpeg` / `.png`).

Then open the repo with your agent and say, for example:

> Build me a resume for this job: <paste the job description>

The agent checks your profile, asks for anything missing, lets you choose a layout from a card
gallery, writes `resumes/<name>/main.tex` and compiles it.

### Doing it by hand

```bash
python resume.py check                         # what's missing in my profile?
python resume.py gallery --open                # browse layouts with previews
python resume.py new acme-backend -l sidebar   # copy a layout into resumes/acme-backend/
# edit resumes/acme-backend/main.tex
python resume.py build acme-backend --open     # -> resumes/acme-backend/First_Last_Resume.pdf
```

On Windows you can type `resume <command>` (via `resume.cmd`) instead of `python resume.py <command>`.

## Folder layout

| Path | What it holds |
|---|---|
| `personal_data/profile.toml` | your data (see `profile.example.toml` for every field) |
| `personal_data/photo.*` | your photo |
| `layouts/<id>/` | templates: `main.tex` + any `.cls`/`.sty`/fonts, optional `layout.toml`, generated `preview.pdf/png` |
| `resumes/<name>/` | generated resumes: `main.tex` (yours to edit), `resume.toml` (build settings), the PDF |
| `tools/` | portable Tectonic + its package cache (not committed) |
| `builder/` | the CLI source (Python standard library only) |

## Adding layouts you find online

Download a template (from Overleaf, GitHub, etc.), unzip it into `layouts/<some-id>/` and run
`python resume.py previews <some-id>`. See [`layouts/README.md`](layouts/README.md).

## Commands

`python resume.py -h` lists them: `doctor`, `setup`, `init`, `check`, `layouts`, `previews`,
`gallery`, `new`, `build`, `list`. Useful flags: `build --offline` (cached packages only),
`build --engine xelatex` (use an installed TeX distribution), `setup --previews` (installs PyMuPDF, ~100 MB,
into `tools/pylibs` so the gallery shows PNG thumbnails instead of embedded PDFs).

## Privacy

`personal_data/` holds your phone number, address and photo. If you push this repo to GitHub so a
cloud agent can use it, make the repo **private**. If you'd rather not commit that data at all,
uncomment the lines in `.gitignore`.

## Requirements

Python 3.11+ (standard library only). Downloading Tectonic and the first build need internet access.

## License

Created by [Bechir Ferjani](https://github.com/bechir-ferjani). Licensed under the
[Apache License 2.0](LICENSE).

You can use, modify, and sell this project or products built on it. If you redistribute it or
ship something based on it, include the [`NOTICE`](NOTICE) file, which credits the author, and
mark the files you changed.

**Your resumes are yours.** The `.tex` files and PDFs this tool generates for you don't need to
credit this project.

**Third-party parts** (not included in this repository; downloaded by `setup` into `tools/`):

- [Tectonic](https://github.com/tectonic-typesetting/tectonic): MIT license.
- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) (only with `setup --previews`): AGPL-3.0. If you
  redistribute a bundle that includes `tools/pylibs`, the AGPL applies to that bundle.
- Layouts you add from the internet keep their own licenses. Check them before you redistribute
  them.
