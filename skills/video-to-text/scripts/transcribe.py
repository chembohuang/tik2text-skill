#!/usr/bin/env python3
"""Tik2Text video-to-text CLI (zero third-party Python dependencies).

Turns a TikTok/Douyin URL (or share text) or a local audio/video file into clean
transcript text via the Tik2Text Open API (https://tik2text.com).

Key resolution order:
  1. --api-key flag
  2. TIK2TEXT_API_KEY environment variable
  3. Cached key at ~/.config/tik2text/api_key (override with TIK2TEXT_KEY_FILE)
  4. Automatic one-time free trial key via POST /api/v1/trial-key (3 min, 7 days)
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_API_BASE = "https://tik2text.com"
USER_AGENT = "tik2text-skill/1.0"
UPGRADE_URL = "https://tik2text.com/#pricing"
UPGRADE_URL_ZH = "https://tik2text.com/zh#pricing"

DIRECT_AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".webm"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".flv", ".ts", ".m4v", ".wmv", ".mpg", ".mpeg", ".3gp"}
AUTO_COMPRESS_THRESHOLD_BYTES = 18 * 1024 * 1024  # Compress large audio (>18 MB) locally via ffmpeg if installed.


def _key_cache_path() -> Path:
    override = os.environ.get("TIK2TEXT_KEY_FILE", "").strip()
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "tik2text" / "api_key"


def _load_cached_key() -> str:
    path = _key_cache_path()
    try:
        if path.is_file():
            return path.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return ""


def _save_cached_key(api_key: str) -> Path:
    path = _key_cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(api_key.strip() + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def _parse_error_body(raw: bytes) -> Tuple[str, str, str]:
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        text = raw.decode("utf-8", errors="replace").strip()
        return ("http_error", text or "Request failed", UPGRADE_URL)

    detail = parsed.get("detail", parsed) if isinstance(parsed, dict) else parsed
    if isinstance(detail, dict):
        code = str(detail.get("code") or "http_error")
        msg = str(detail.get("message") or detail.get("detail") or json.dumps(detail, ensure_ascii=False))
        upgrade = str(detail.get("upgrade_url") or UPGRADE_URL)
        return (code, msg, upgrade)
    return ("http_error", str(detail), UPGRADE_URL)


def _http_json(
    url: str,
    *,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 300,
) -> Dict[str, Any]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    req = Request(url, data=data, headers=req_headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        code, msg, upgrade = _parse_error_body(exc.read())
        raise ApiError(exc.code, code, msg, upgrade) from None
    except URLError as exc:
        raise ApiError(0, "network_error", f"Network error calling {url}: {exc.reason}", UPGRADE_URL) from None


def _http_upload_file(
    url: str,
    file_path: Path,
    filename: str,
    *,
    api_key: str,
    timeout: int = 600,
) -> Dict[str, Any]:
    encoded_name = quote(filename, safe="")
    sep = "&" if "?" in url else "?"
    full_url = f"{url}{sep}filename={encoded_name}"
    file_bytes = file_path.read_bytes()
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/octet-stream",
        "Content-Length": str(len(file_bytes)),
        "X-Filename": encoded_name,
    }
    req = Request(full_url, data=file_bytes, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        code, msg, upgrade = _parse_error_body(exc.read())
        raise ApiError(exc.code, code, msg, upgrade) from None
    except URLError as exc:
        raise ApiError(0, "network_error", f"Network error uploading to {url}: {exc.reason}", UPGRADE_URL) from None


class ApiError(RuntimeError):
    def __init__(self, status: int, code: str, message: str, upgrade_url: str = UPGRADE_URL) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.upgrade_url = upgrade_url


def request_trial_key(api_base: str) -> Dict[str, Any]:
    return _http_json(
        f"{api_base.rstrip('/')}/api/v1/trial-key",
        method="POST",
        payload={"client": USER_AGENT},
        timeout=30,
    )


def resolve_api_key(
    api_base: str,
    *,
    explicit_key: str = "",
    allow_auto_trial: bool = True,
    quiet: bool = False,
) -> str:
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()
    env_key = os.environ.get("TIK2TEXT_API_KEY", "").strip()
    if env_key:
        return env_key
    cached = _load_cached_key()
    if cached:
        return cached
    if not allow_auto_trial:
        raise ApiError(
            401,
            "api_key_required",
            f"No TIK2TEXT_API_KEY configured. Set TIK2TEXT_API_KEY or get a key at {UPGRADE_URL}",
            UPGRADE_URL,
        )
    if not quiet:
        print("No TIK2TEXT_API_KEY found; requesting a free 3-minute trial key from tik2text.com...", file=sys.stderr)
    trial = request_trial_key(api_base)
    key = str(trial["api_key"]).strip()
    saved_path = _save_cached_key(key)
    if not quiet:
        mins = trial.get("remaining_minutes", 3.0)
        days = trial.get("expires_days", 7)
        print(
            f"Free trial key saved to {saved_path} ({mins} min free, valid {days} days).",
            file=sys.stderr,
        )
    return key


def fetch_quota(api_base: str, api_key: str) -> Dict[str, Any]:
    return _http_json(
        f"{api_base.rstrip('/')}/api/v1/quota",
        method="GET",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=30,
    )


def extract_audio_from_video(video_path: Path, out_dir: Path) -> Tuple[Path, str]:
    """Strip a compact 16 kHz mono speech track from a local video using ffmpeg."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError(
            "Local video files require ffmpeg to extract the speech audio track before uploading.\n"
            "Install ffmpeg first:\n"
            "  macOS:   brew install ffmpeg\n"
            "  Ubuntu:  sudo apt-get install -y ffmpeg\n"
            "  Windows: winget install Gyan.FFmpeg"
        )

    # Prefer compact 48 kbps mono 16 kHz MP3 (~360 KB/min), falling back to AAC/WAV if encoder unavailable.
    attempts = [
        (out_dir / "extracted.mp3", f"{video_path.stem}.mp3", ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "libmp3lame", "-b:a", "48k"]),
        (out_dir / "extracted.m4a", f"{video_path.stem}.m4a", ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "aac", "-b:a", "48k"]),
        (out_dir / "extracted.wav", f"{video_path.stem}.wav", ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le"]),
    ]
    last_err = ""
    for target, upload_name, codec_args in attempts:
        cmd = [ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path), *codec_args, str(target)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0 and target.is_file() and target.stat().st_size > 0:
            return target, upload_name
        last_err = (proc.stderr or "").strip()

    raise RuntimeError(f"ffmpeg failed to extract audio from {video_path.name}: {last_err or 'no audio stream found'}")


def _file_has_video_stream(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTS:
        return True
    if ext == ".webm":
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            return False
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
            capture_output=True,
            text=True,
        )
        return proc.returncode == 0 and "video" in proc.stdout
    return False


def transcribe_source(
    source: str,
    *,
    api_base: str,
    api_key: str,
    require_full: bool = False,
    quiet: bool = False,
) -> Dict[str, Any]:
    endpoint = f"{api_base.rstrip('/')}/api/v1/transcribe"
    candidate = Path(source).expanduser()

    if candidate.is_file():
        ext = candidate.suffix.lower()
        if _file_has_video_stream(candidate):
            with tempfile.TemporaryDirectory(prefix="tik2text-skill-") as tmpdir:
                if not quiet:
                    print(f"Extracting speech track from {candidate.name} via local ffmpeg...", file=sys.stderr)
                audio_path, upload_name = extract_audio_from_video(candidate, Path(tmpdir))
                return _http_upload_file(endpoint, audio_path, upload_name, api_key=api_key)
        if ext in DIRECT_AUDIO_EXTS:
            if candidate.stat().st_size > AUTO_COMPRESS_THRESHOLD_BYTES and shutil.which("ffmpeg"):
                with tempfile.TemporaryDirectory(prefix="tik2text-skill-") as tmpdir:
                    if not quiet:
                        size_mb = candidate.stat().st_size / (1024 * 1024)
                        print(
                            f"Compressing large audio {candidate.name} ({size_mb:.1f} MB) via local ffmpeg before uploading...",
                            file=sys.stderr,
                        )
                    audio_path, upload_name = extract_audio_from_video(candidate, Path(tmpdir))
                    return _http_upload_file(endpoint, audio_path, upload_name, api_key=api_key)
            return _http_upload_file(endpoint, candidate, candidate.name, api_key=api_key)
        raise RuntimeError(
            f"Unsupported local file extension '{ext or 'none'}'. "
            f"Supported audio: {', '.join(sorted(DIRECT_AUDIO_EXTS))}; "
            f"supported video (via ffmpeg): {', '.join(sorted(VIDEO_EXTS))}."
        )

    # Otherwise treat as a public TikTok / Douyin link or share text.
    return _http_json(
        endpoint,
        method="POST",
        headers={"Authorization": f"Bearer {api_key}"},
        payload={"url": source.strip(), "require_full": require_full},
        timeout=600,
    )


def format_output(result: Dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)
    if fmt == "markdown":
        title = result.get("title") or "Video Transcript"
        lines = [f"# {title}", ""]
        meta = []
        if result.get("source_type"):
            meta.append(f"- **Source**: {result['source_type']}")
        if result.get("author"):
            meta.append(f"- **Author**: {result['author']}")
        if result.get("duration") is not None:
            meta.append(f"- **Duration**: {result['duration']:.1f}s")
        if result.get("word_count") is not None:
            meta.append(f"- **Words/Chars**: {result['word_count']}")
        if result.get("is_truncated"):
            meta.append("- **Note**: Transcript was truncated due to remaining quota.")
        if meta:
            lines.extend(meta)
            lines.append("")
        lines.append(result.get("text", ""))
        return "\n".join(lines)
    return str(result.get("text", ""))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="transcribe.py",
        description="Transcribe a TikTok/Douyin URL or local video/audio file to text using Tik2Text.",
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="Public TikTok/Douyin URL (or share text) or path to a local video/audio file.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "markdown"),
        default="text",
        help="Output format written to stdout (default: text).",
    )
    parser.add_argument("-o", "--output", help="Write transcript output to this file instead of stdout.")
    parser.add_argument("--api-key", default="", help="Tik2Text API key (or set TIK2TEXT_API_KEY env var).")
    parser.add_argument(
        "--api-base",
        default=os.environ.get("TIK2TEXT_API_BASE", DEFAULT_API_BASE),
        help=f"Tik2Text API base URL (default: {DEFAULT_API_BASE}).",
    )
    parser.add_argument(
        "--require-full",
        action="store_true",
        help="Fail without charging if remaining quota cannot cover the full video.",
    )
    parser.add_argument(
        "--no-auto-trial",
        action="store_true",
        help="Do not automatically request a free trial key when no API key is configured.",
    )
    parser.add_argument("--quota", action="store_true", help="Show remaining API key quota and exit.")
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress status lines on stderr.")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.quota and not args.source:
        parser.print_help(sys.stderr)
        return 2

    try:
        api_key = resolve_api_key(
            args.api_base,
            explicit_key=args.api_key,
            allow_auto_trial=not args.no_auto_trial,
            quiet=args.quiet,
        )

        if args.quota:
            quota = fetch_quota(args.api_base, api_key)
            if args.format == "json":
                print(json.dumps(quota, ensure_ascii=False, indent=2))
            else:
                kind = "Free Trial" if quota.get("is_trial") else "Prepaid"
                print(
                    f"Key: {quota.get('key_prefix')} ({kind}) | "
                    f"Status: {quota.get('status')} | "
                    f"Remaining: {quota.get('remaining_minutes', 0):.1f} min "
                    f"({quota.get('remaining_seconds', 0):.1f}s / {quota.get('total_seconds', 0):.0f}s)"
                )
            return 0

        result = transcribe_source(
            args.source,
            api_base=args.api_base,
            api_key=api_key,
            require_full=args.require_full,
            quiet=args.quiet,
        )
        rendered = format_output(result, args.format)

        if args.output:
            out_path = Path(args.output).expanduser()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(rendered + "\n", encoding="utf-8")
            if not args.quiet:
                print(f"Saved transcript to {out_path}", file=sys.stderr)
        else:
            print(rendered)

        if not args.quiet:
            rem_min = result.get("remaining_minutes", 0.0)
            dur = result.get("duration", 0.0)
            note = " [TRUNCATED]" if result.get("is_truncated") else ""
            print(
                f"Done ({dur:.1f}s transcribed{note} | remaining: {rem_min:.1f} min).",
                file=sys.stderr,
            )
            if result.get("is_truncated") or (result.get("is_trial") and float(result.get("remaining_seconds", 0)) < 60):
                print(
                    f"Need more time? Buy a prepaid key (no subscription, instant TIK-XXXX key):\n"
                    f"  - 中文（微信/支付宝，3小时 ¥4.90 起）: {UPGRADE_URL_ZH}\n"
                    f"  - International (Stripe, from $1.19 / 3h): {UPGRADE_URL}",
                    file=sys.stderr,
                )
        return 0
    except ApiError as exc:
        print(f"Error [{exc.code}]: {exc.message}", file=sys.stderr)
        if exc.code in {
            "trial_exhausted",
            "trial_expired",
            "key_exhausted",
            "key_expired",
            "trial_already_claimed",
            "trial_subnet_cap_reached",
            "trial_daily_cap_reached",
            "trial_disabled",
        }:
            print(
                f"Buy a prepaid key (no subscription, instant TIK-XXXX key):\n"
                f"  - 中文（微信/支付宝，3小时 ¥4.90 起）: {UPGRADE_URL_ZH}\n"
                f"  - International (Stripe, from $1.19 / 3h): {exc.upgrade_url}\n"
                f"Then paste your TIK-XXXX key to your AI assistant, save it to ~/.config/tik2text/api_key, "
                f"or run: export TIK2TEXT_API_KEY=TIK-XXXX-XXXX-XXXX",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
