"""Pure-stdlib unit tests for skills/video-to-text/scripts/transcribe.py."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlparse
import wave

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "skills" / "video-to-text" / "scripts" / "transcribe.py"
SPEC = importlib.util.spec_from_file_location("transcribe", SCRIPT_PATH)
transcribe = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(transcribe)


def make_wav_file(path: Path, seconds: float = 0.5, rate: int = 16000) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"\0\0" * int(seconds * rate))


class _MockServer:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _send(self, code: int, body: dict) -> None:
                raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                outer.calls.append({"method": "GET", "path": parsed.path, "auth": self.headers.get("Authorization")})
                if parsed.path == "/api/v1/quota":
                    self._send(
                        200,
                        {
                            "key_prefix": "TRIAL-ABCD...",
                            "tier": "skill_trial",
                            "is_trial": True,
                            "status": "active",
                            "total_seconds": 180.0,
                            "used_seconds": 12.0,
                            "remaining_seconds": 168.0,
                            "remaining_minutes": 2.8,
                        },
                    )
                    return
                self._send(404, {"detail": "not found"})

            def do_POST(self) -> None:
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length") or "0")
                raw = self.rfile.read(length)
                if parsed.path == "/api/v1/trial-key":
                    outer.calls.append({"method": "POST", "path": parsed.path, "body": json.loads(raw or b"{}")})
                    self._send(
                        200,
                        {
                            "api_key": "TRIAL-ABCD-1234-EF56",
                            "tier": "skill_trial",
                            "is_trial": True,
                            "total_seconds": 180.0,
                            "remaining_seconds": 180.0,
                            "remaining_minutes": 3.0,
                            "expires_days": 7,
                        },
                    )
                    return
                if parsed.path == "/api/v1/transcribe":
                    ctype = (self.headers.get("Content-Type") or "").lower()
                    if "application/json" in ctype:
                        payload = json.loads(raw.decode("utf-8"))
                        outer.calls.append({"method": "POST", "path": parsed.path, "auth": self.headers.get("Authorization"), "json": payload})
                        self._send(
                            200,
                            {
                                "success": True,
                                "request_id": "req-url-1",
                                "source_type": "douyin",
                                "video_id": "v1",
                                "title": "演示视频",
                                "author": "Tik2Text",
                                "duration": 15.0,
                                "original_duration": 15.0,
                                "word_count": 10,
                                "text": "这是测试提取出来的口播文案。",
                                "is_truncated": False,
                                "is_trial": True,
                                "remaining_seconds": 165.0,
                                "remaining_minutes": 2.8,
                                "total_seconds": 180.0,
                            },
                        )
                        return
                    qs = parse_qs(parsed.query)
                    filename = unquote(self.headers.get("X-Filename") or (qs.get("filename") or [""])[0])
                    outer.calls.append(
                        {
                            "method": "POST",
                            "path": parsed.path,
                            "auth": self.headers.get("Authorization"),
                            "filename": filename,
                            "bytes": len(raw),
                        }
                    )
                    self._send(
                        200,
                        {
                            "success": True,
                            "request_id": "req-file-1",
                            "source_type": "audio",
                            "video_id": "a1",
                            "title": filename,
                            "author": "",
                            "duration": 0.5,
                            "original_duration": 0.5,
                            "word_count": 16,
                            "text": "Local audio transcript text.",
                            "is_truncated": False,
                            "is_trial": False,
                            "remaining_seconds": 10799.5,
                            "remaining_minutes": 180.0,
                            "total_seconds": 10800.0,
                        },
                    )
                    return
                self._send(404, {"detail": "not found"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class TranscribeCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mock = _MockServer()
        self.tmp = tempfile.TemporaryDirectory()
        self.key_file = Path(self.tmp.name) / "api_key"

    def tearDown(self) -> None:
        self.mock.close()
        self.tmp.cleanup()

    def test_auto_trial_provisioning_caches_key_and_transcribes_url(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        env = {"TIK2TEXT_KEY_FILE": str(self.key_file)}
        with patch.dict(os.environ, env, clear=False), \
             patch.dict(os.environ, {"TIK2TEXT_API_KEY": ""}, clear=False), \
             patch("sys.stdout", out), patch("sys.stderr", err):
            rc = transcribe.main(["--api-base", self.mock.base_url, "https://v.douyin.com/abc123/"])

        self.assertEqual(rc, 0, err.getvalue())
        self.assertEqual(out.getvalue().strip(), "这是测试提取出来的口播文案。")
        self.assertEqual(self.key_file.read_text(encoding="utf-8").strip(), "TRIAL-ABCD-1234-EF56")
        self.assertEqual([c["path"] for c in self.mock.calls], ["/api/v1/trial-key", "/api/v1/transcribe"])

        # Second call reuses cached trial key without requesting a new one.
        out2 = io.StringIO()
        with patch.dict(os.environ, env, clear=False), \
             patch.dict(os.environ, {"TIK2TEXT_API_KEY": ""}, clear=False), \
             patch("sys.stdout", out2), patch("sys.stderr", io.StringIO()):
            rc2 = transcribe.main(["--api-base", self.mock.base_url, "--quota"])
        self.assertEqual(rc2, 0)
        self.assertIn("2.8 min", out2.getvalue())
        self.assertEqual(len([c for c in self.mock.calls if c["path"] == "/api/v1/trial-key"]), 1)

    def test_local_audio_upload_and_markdown_output(self) -> None:
        wav_path = Path(self.tmp.name) / "我的录音.wav"
        make_wav_file(wav_path)
        out_file = Path(self.tmp.name) / "result.md"
        with patch("sys.stderr", io.StringIO()):
            rc = transcribe.main(
                [
                    "--api-base",
                    self.mock.base_url,
                    "--api-key",
                    "TIK-1111-2222-3333",
                    "--format",
                    "markdown",
                    "-o",
                    str(out_file),
                    str(wav_path),
                ]
            )
        self.assertEqual(rc, 0)
        text = out_file.read_text(encoding="utf-8")
        self.assertIn("# 我的录音.wav", text)
        self.assertIn("Local audio transcript text.", text)
        self.assertEqual(self.mock.calls[-1]["filename"], "我的录音.wav")
        self.assertGreater(self.mock.calls[-1]["bytes"], 1000)

    def test_local_mp4_extracts_audio_via_ffmpeg_before_upload(self) -> None:
        if not transcribe.shutil.which("ffmpeg"):
            self.skipTest("ffmpeg not installed")
        mp4_path = Path(self.tmp.name) / "clip.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=64x64:d=0.5",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=0.5",
                "-shortest",
                str(mp4_path),
            ],
            check=True,
        )
        out = io.StringIO()
        with patch("sys.stdout", out), patch("sys.stderr", io.StringIO()):
            rc = transcribe.main(
                [
                    "--api-base",
                    self.mock.base_url,
                    "--api-key",
                    "TIK-1111-2222-3333",
                    "--format",
                    "json",
                    str(mp4_path),
                ]
            )
        self.assertEqual(rc, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(parsed["text"], "Local audio transcript text.")
        self.assertTrue(self.mock.calls[-1]["filename"].startswith("clip."))
        self.assertIn(Path(self.mock.calls[-1]["filename"]).suffix, {".mp3", ".m4a", ".wav"})

    def test_large_local_audio_auto_compresses_via_ffmpeg(self) -> None:
        if not transcribe.shutil.which("ffmpeg"):
            self.skipTest("ffmpeg not installed")
        wav_path = Path(self.tmp.name) / "huge_recording.wav"
        make_wav_file(wav_path, seconds=2.0)  # ~64 KB WAV
        raw_size = wav_path.stat().st_size
        out = io.StringIO()
        with patch.object(transcribe, "AUTO_COMPRESS_THRESHOLD_BYTES", 1024), \
             patch("sys.stdout", out), patch("sys.stderr", io.StringIO()):
            rc = transcribe.main(
                [
                    "--api-base",
                    self.mock.base_url,
                    "--api-key",
                    "TIK-1111-2222-3333",
                    str(wav_path),
                ]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue().strip(), "Local audio transcript text.")
        self.assertTrue(self.mock.calls[-1]["filename"].startswith("huge_recording."))
        self.assertLess(self.mock.calls[-1]["bytes"], raw_size)


if __name__ == "__main__":
    unittest.main()
