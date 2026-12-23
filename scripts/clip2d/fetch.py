"""Download a clip with yt-dlp. Cookies only from a file the user passes."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FetchError(Exception):
    kind: str  # needs_cookies | no_video | private | other
    message: str

    def __str__(self) -> str:
        return self.message


def explain(msg: str, cookies_given: bool) -> FetchError:
    low = msg.lower()
    if "no video formats found" in low:
        return FetchError("no_video", f"the post has no video (a photo or slideshow post?): {msg}")
    if "private" in low:
        return FetchError("private", f"the video is private: {msg}")
    if any(k in low for k in ("sign in", "log in", "login required", "cookies", "age")):
        if cookies_given:
            return FetchError("needs_cookies", f"the cookies passed were not accepted: {msg}")
        return FetchError("needs_cookies", f"this post needs a logged-in session: pass --cookies FILE ({msg})")
    return FetchError("other", f"{msg} (if the link opens in a browser, the site has probably changed: run install.sh again, it takes the newest yt-dlp)")


def download(url: str, dest_dir: Path, cookies: Path | None = None, cafile: str | None = None) -> Path:
    import yt_dlp

    dest_dir.mkdir(parents=True, exist_ok=True)
    if cafile:
        os.environ.setdefault("SSL_CERT_FILE", cafile)
    opts = {"format": "bv*+ba/b/bv*", "outtmpl": str(dest_dir / "orig.%(ext)s"), "quiet": True, "no_warnings": True, "noprogress": True,
            "noplaylist": True, "compat_opts": {"no-certifi"}}
    if cookies:
        opts["cookiefile"] = str(cookies)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return Path(info["requested_downloads"][0]["filepath"])  # after merging, the extension can change
    except yt_dlp.utils.DownloadError as exc:
        raise explain(str(exc), cookies is not None) from exc
