from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERSONAL_DIR = ROOT / "personal_data"
PROFILE = PERSONAL_DIR / "profile.toml"
PROFILE_EXAMPLE = PERSONAL_DIR / "profile.example.toml"
LAYOUTS_DIR = ROOT / "layouts"
RESUMES_DIR = ROOT / "resumes"
TOOLS_DIR = ROOT / "tools"
TECTONIC_DIR = TOOLS_DIR / "tectonic"
TECTONIC_CACHE = TOOLS_DIR / "tectonic-cache"
PYLIBS_DIR = TOOLS_DIR / "pylibs"
GALLERY = LAYOUTS_DIR / "gallery.html"


def rel(p: Path) -> str:
    """Path relative to the project root, with forward slashes."""
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)
