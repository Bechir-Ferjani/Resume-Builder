# Agent instructions — LaTeX resume builder

You build resumes by **editing `.tex` files**. Compiling, validating, copying and
previewing are done by the CLI (`python resume.py <command>`, stdlib-only Python 3.11+).
Never compile by hand, never read PDFs, never re-derive what the CLI already prints.

```
personal_data/profile.toml   user's data (TOML) — single source of truth, reused every time
personal_data/photo.jpg      user's photo (jpg/jpeg/png)
layouts/<id>/                templates: main.tex (+ .cls/.sty/fonts), layout.toml, preview.pdf/png
resumes/<name>/              one folder per generated resume: main.tex, resume.toml, photo, PDF
tools/                       portable Tectonic + its package cache (created by `setup`)
```

## Workflow

1. **Engine** — `python resume.py doctor`. If it says `Engine NONE`, run
   `python resume.py setup` (downloads portable Tectonic into `tools/`; ask the user first if
   your environment requires approval for downloads).

2. **Data** — `python resume.py check`.
   - `Profile MISSING` → run `python resume.py init`, then continue below.
   - Every line under `Missing` is a required field. Ask the user for **all missing fields in
     one message** (first/last name, email, phone, country or address, and for each school:
     institution, degree, start year, end year). Also offer to collect optional data
     (experience, projects, skills, languages) in the same message.
   - **Write the answers into `personal_data/profile.toml` immediately**, then re-run `check`
     until `Status OK`. Never ask for something already in the profile.
   - Use the phone exactly as `check` prints it (international prefix already derived from the
     country). If `check` can't derive it, ask for the country or set `contact.phone_prefix`.
   - If the user gives new facts while tailoring (a new job, a skill), save them to the profile too.

3. **Target** — ask what the resume is for (job title / pasted job description / company) and
   the language of the resume, unless already given. Pick a short folder name, e.g. `acme-backend`.

4. **Layout** — `python resume.py layouts -l`.
   - If you can show a browser/HTML view: run `python resume.py gallery --open` (builds missing
     previews and opens a card grid with previews) and ask the user to pick a card.
   - Otherwise present the layouts as choices (id + one-line description). Use a multiple-choice
     question tool if you have one.
   - Skip the question if the user already named a layout or there is only one.

5. **Scaffold** — `python resume.py new <name> --layout <id>`.
   This copies the layout (+ class files, fonts) into `resumes/<name>/`, copies the photo,
   and writes `resume.toml`. Do not copy files yourself.

6. **Write the content** — edit only `resumes/<name>/<main>.tex` (path printed by `new`):
   - Replace the sample content between `CONTENT START` and `CONTENT END` (or, for layouts
     without markers, everything after `\begin{document}`) using the profile data.
     Reuse the layout's own macros (`\entry`, `\skill`, ...); don't change the preamble unless
     the user asks for a design change.
   - Tailor to the target: reorder and select experience/projects/skills by relevance, rewrite
     the headline and summary, mirror the job's keywords **truthfully**. Never invent
     employers, dates, degrees, numbers or skills. If a metric would help, ask.
   - Bullets: action verb + what + measurable result; 1–2 lines each; 3–5 per recent role.
   - Escape LaTeX specials in text: `\& \% \$ \# \_ \{ \} \textasciitilde{} \textasciicircum{}`.
     Use `--` for date ranges. Accented/Unicode characters can be typed directly.
   - Remove sections that would be empty. Remove the photo block if the user has no photo
     and the layout looks wrong without it (layouts with initials fallback are fine).

7. **Build** — `python resume.py build <name>`.
   - On failure the CLI prints only the relevant error lines + hints. Fix the `.tex` and rebuild.
     Read the full log (`resumes/<name>/_build/*.log`) only if the excerpt is not enough.
   - The output line shows the page count. Target **1 page** (2 for 10+ years of experience):
     if over, tighten wording / drop the least relevant items, then rebuild.

8. **Report** — give the PDF path (`resumes/<name>/<Output>.pdf`) and a 2–3 line summary of
   what you tailored. Done.

## Later changes
- "Change X in my resume" → edit `resumes/<name>/main.tex` and `build`. Don't re-scaffold.
- Data correction (new phone, new job) → update `profile.toml` **and** the affected resumes.
- New resume for another job → steps 3–8 (data is already there).
- `--force` on `new` deletes the resume folder; only use it if the user wants to start over.

## Adding a layout (template found online)
1. Put the template folder in `layouts/<id>/` (lowercase id, no spaces). Keep its `.cls`,
   `.sty`, fonts and images inside it. Optional `layout.toml`: `name`, `description`, `main`,
   `engine`, `photo`, `tags`, `source` (see `layouts/classic/layout.toml`).
2. `python resume.py previews <id>`. If it fails under Tectonic (XeTeX), common fixes:
   - `\input{glyphtounicode}` / `\pdfgentounicode=1` → wrap in `\usepackage{iftex}` +
     `\ifPDFTeX ... \fi`.
   - System fonts (`\setmainfont{Lato}`) → ship the font files and use `[Path=./fonts/]`,
     or switch to a TeX font package.
   - Needs pdfLaTeX-only features → set `engine = "pdflatex"` (requires a TeX Live/MiKTeX install).
3. Optionally add `CONTENT START` / `CONTENT END` comment markers around the sample content.

## Token rules
- Don't read `layouts/` other than the chosen layout's main file; don't read `tools/`,
  `_build/`, PDFs, PNGs or `gallery.html`.
- Read `profile.toml` once per session; prefer `check` output for status.
- Use edits (search/replace), not whole-file rewrites, for small changes.

## CLI reference
| Command | Purpose |
|---|---|
| `doctor` | engine / cache / layouts / resumes / profile status |
| `setup [--previews]` | download portable Tectonic (+ PyMuPDF for PNG thumbnails), warm cache |
| `init` | create `profile.toml` from the example |
| `check [-q]` | validate profile; prints missing required fields and the international phone |
| `layouts [-l]` | list layouts |
| `previews [ids] [--force]` | compile layout previews |
| `gallery [--open]` | write `layouts/gallery.html` (card grid with previews) |
| `new <name> -l <id> [--force]` | scaffold `resumes/<name>/` from a layout |
| `build [names] [--all] [--open] [--offline] [--engine E] [-v]` | compile to PDF |
| `list` | list resumes |
