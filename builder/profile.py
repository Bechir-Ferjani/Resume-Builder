"""Loading and validating personal_data/profile.toml."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import countries
from .paths import PERSONAL_DIR, PROFILE, PROFILE_EXAMPLE

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore
    except ModuleNotFoundError:
        raise SystemExit("Python 3.11+ is required (or `pip install tomli`).")

PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".pdf")
PHOTO_NAMES = ("photo", "picture", "profile", "avatar", "me")


def load() -> dict:
    with PROFILE.open("rb") as fh:
        return tomllib.load(fh)


def init(force: bool = False) -> bool:
    """Create profile.toml from the example. Returns True if created."""
    if PROFILE.exists() and not force:
        return False
    PERSONAL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PROFILE_EXAMPLE, PROFILE)
    return True


def find_photo(data: dict | None = None) -> Path | None:
    explicit = ((data or {}).get("identity", {}) or {}).get("photo", "")
    if explicit:
        p = (PERSONAL_DIR / explicit).resolve()
        return p if p.exists() else None
    if not PERSONAL_DIR.exists():
        return None
    files = [p for p in PERSONAL_DIR.iterdir() if p.is_file() and p.suffix.lower() in PHOTO_EXTS]
    for name in PHOTO_NAMES:
        for p in files:
            if p.stem.lower() == name:
                return p
    images = [p for p in files if p.suffix.lower() != ".pdf"]
    return images[0] if len(images) == 1 else None


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def validate(data: dict) -> tuple[list[str], list[str], dict]:
    """Return (missing_required, warnings, derived)."""
    missing: list[str] = []
    warnings: list[str] = []
    derived: dict = {}

    ident = data.get("identity", {}) or {}
    contact = data.get("contact", {}) or {}

    for key in ("first_name", "last_name"):
        if _blank(ident.get(key)):
            missing.append(f"identity.{key}")
    if _blank(contact.get("email")):
        missing.append("contact.email")
    elif "@" not in contact["email"]:
        warnings.append(f"contact.email looks invalid: {contact['email']!r}")
    if _blank(contact.get("phone")):
        missing.append("contact.phone")
    if _blank(contact.get("country")) and _blank(contact.get("address")):
        missing.append("contact.country (or contact.address)")

    if not _blank(contact.get("phone")):
        intl, note = countries.format_phone(
            contact.get("phone", ""), contact.get("country", ""), contact.get("phone_prefix", "")
        )
        if intl:
            derived["phone"] = intl
            derived["phone_note"] = note
        else:
            missing.append(f"contact.phone_prefix ({note})")

    edu = [e for e in (data.get("education") or []) if any(not _blank(v) for v in e.values() if isinstance(v, str))]
    if not edu:
        missing.append("education (at least one: institution, start, end)")
    for i, e in enumerate(edu, 1):
        for key in ("institution", "start", "end"):
            if _blank(e.get(key)):
                missing.append(f"education[{i}].{key}")
        if _blank(e.get("degree")):
            warnings.append(f"education[{i}].degree is empty")

    if not (data.get("experience") and any(not _blank(x.get("company")) for x in data["experience"])):
        warnings.append("no experience entries (fine for students)")
    if _blank(ident.get("summary")):
        warnings.append("identity.summary is empty (agent can draft one)")

    return missing, warnings, derived


def display_name(data: dict) -> str:
    ident = data.get("identity", {}) or {}
    return f"{ident.get('first_name', '').strip()} {ident.get('last_name', '').strip()}".strip()
