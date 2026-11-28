"""Auto-update from GitHub Releases.

A release is a git tag vX.Y.Z whose assets include np-ap-setup-X.Y.Z.exe (built by CI).
Updating = download that installer, run it silently, quit; the installer closes/replaces
the app and starts it again. User data lives in %LOCALAPPDATA%\\np-ap, so it survives."""
import json
import logging
import os
import re
import subprocess
import tempfile
import urllib.request

from . import __version__, paths

REPO = "DanielKoh2004/np-ap"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
log = logging.getLogger("ap")


def parse(v):
    """'v1.2.10' -> (1, 2, 10); anything unparsable -> (0,)"""
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) or (0,)


def check(timeout=8):
    """Return None if up to date, else dict(version, notes, url, size, page)."""
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": f"np-ap/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        rel = json.load(r)
    latest = rel.get("tag_name", "")
    if parse(latest) <= parse(__version__):
        return None
    asset = next((a for a in rel.get("assets", [])
                  if re.match(r"np-ap-setup-.*\.exe$", a.get("name", ""))), None)
    return {"version": latest.lstrip("v"), "notes": (rel.get("body") or "").strip(),
            "url": asset["browser_download_url"] if asset else None,
            "size": asset.get("size", 0) if asset else 0, "page": rel.get("html_url", RELEASES_PAGE)}


def download(info, progress=None):
    """Download the installer to %TEMP%; progress(done_bytes, total_bytes)."""
    dst = os.path.join(tempfile.gettempdir(), f"np-ap-setup-{info['version']}.exe")
    req = urllib.request.Request(info["url"], headers={"User-Agent": f"np-ap/{__version__}"})
    with urllib.request.urlopen(req, timeout=30) as r, open(dst + ".part", "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("size") or 0)
        done = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if total and done != total:
        raise IOError(f"download incomplete ({done}/{total} bytes)")
    os.replace(dst + ".part", dst)
    return dst


def install(setup_path):
    """Start the installer silently; the caller must quit right after.
    /CLOSEAPPLICATIONS lets the installer close this app if it's still running."""
    log.info("starting installer %s", setup_path)
    subprocess.Popen([setup_path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
                     close_fds=True)


def can_self_update():
    return paths.FROZEN
