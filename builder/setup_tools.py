"""Download portable tools into tools/ (Tectonic, optionally PyMuPDF for PNG previews)."""

from __future__ import annotations

import io
import json
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

from .paths import PYLIBS_DIR, TECTONIC_DIR, rel
from .tex import EXE

API = "https://api.github.com/repos/tectonic-typesetting/tectonic/releases"
HEADERS = {"User-Agent": "latex-resume-builder-setup", "Accept": "application/vnd.github+json"}


def _target() -> str:
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if sys.platform.startswith("win"):
        return "x86_64-pc-windows-msvc"
    if sys.platform == "darwin":
        return "aarch64-apple-darwin" if arm else "x86_64-apple-darwin"
    return "aarch64-unknown-linux-musl" if arm else "x86_64-unknown-linux-musl"


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        buf = io.BytesIO()
        while chunk := resp.read(1 << 16):
            buf.write(chunk)
            if total > 1 << 20:
                print(f"\r  {buf.tell() / 2**20:5.1f} / {total / 2**20:.1f} MB", end="", flush=True)
        if total > 1 << 20:
            print()
        return buf.getvalue()


def install_tectonic(version: str = "latest", force: bool = False) -> bool:
    dest = TECTONIC_DIR / f"tectonic{EXE}"
    if dest.exists() and not force:
        print(f"Tectonic already installed: {rel(dest)} (use --force to reinstall)")
        return True
    url = f"{API}/latest" if version == "latest" else f"{API}/tags/tectonic@{version}"
    release = json.loads(_get(url))
    target = _target()
    assets = [a for a in release.get("assets", []) if target in a["name"]]
    if not assets:
        print(f"No Tectonic build for {target} in release {release.get('tag_name')}.")
        return False
    asset = assets[0]
    print(f"Downloading {asset['name']} ({asset['size'] / 2**20:.1f} MB) from GitHub releases...")
    data = _get(asset["browser_download_url"])

    TECTONIC_DIR.mkdir(parents=True, exist_ok=True)
    name = f"tectonic{EXE}"
    if asset["name"].endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            member = next(m for m in zf.namelist() if m.rsplit("/", 1)[-1] == name)
            dest.write_bytes(zf.read(member))
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            member = next(m for m in tf.getmembers() if m.name.rsplit("/", 1)[-1] == name)
            dest.write_bytes(tf.extractfile(member).read())
        dest.chmod(0o755)
    ver = subprocess.run([str(dest), "--version"], capture_output=True, text=True).stdout.strip()
    print(f"Installed {ver or 'tectonic'} -> {rel(dest)}")
    return True


def install_previews() -> bool:
    """PyMuPDF into tools/pylibs so layout previews can be rendered as PNG."""
    print("Installing PyMuPDF into tools/pylibs (for PNG previews)...")
    PYLIBS_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                           "--no-deps", "--target", str(PYLIBS_DIR), "--upgrade", "pymupdf"])
    return proc.returncode == 0
