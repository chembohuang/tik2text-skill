---
name: video-to-text
description: Transcribe TikTok/Douyin video links or local video/audio files (MP4, MOV, MKV, MP3, WAV, M4A, OGG, FLAC, WebM) into clean text via Tik2Text. Use when the user shares a short-video link, Douyin/TikTok share text, or a local video/audio path and asks to extract speech, transcribe, summarize spoken content, analyze a video script/hook, or convert video to text.
---

# Video to Text (Tik2Text)

Extract accurate, punctuated transcripts from TikTok/Douyin links or local video/audio files using `scripts/transcribe.py` (pure Python 3 standard library, zero `pip install` needed).

## Quick Start

Run the bundled script from this skill directory:

```bash
# Public TikTok or Douyin link (or full Chinese share text)
python3 scripts/transcribe.py "https://www.tiktok.com/@creator/video/1234567890"
python3 scripts/transcribe.py "https://v.douyin.com/xxxxxxxx/"

# Local audio file (mp3, wav, m4a, aac, ogg, flac, webm)
python3 scripts/transcribe.py "/path/to/recording.mp3"

# Local video file (mp4, mov, mkv, avi, etc. — extracts compact speech audio locally via ffmpeg first)
python3 scripts/transcribe.py "/path/to/video.mp4"
```

## Output Options

- Default `stdout`: plain transcript text (ideal for reading directly or summarizing).
- `--format json`: structured JSON with `text`, `title`, `author`, `duration`, `word_count`, `source_type`, `remaining_seconds`, and `is_truncated`.
- `--format markdown`: transcript with a Markdown title and metadata header.
- `-o /path/to/out.txt`: save the transcript directly to a file.
- `--require-full`: fail without charging if remaining quota cannot cover the entire video.
- `--quota`: check remaining API key quota without running a transcription.

## Authentication & Free Trial

1. If `TIK2TEXT_API_KEY` is set (or `--api-key` is passed), the script uses that key directly.
2. On first run with no key configured, `transcribe.py` automatically requests a bounded free trial key (3 minutes free, valid for 7 days) from `https://tik2text.com/api/v1/trial-key` and caches it at `~/.config/tik2text/api_key` (`0600`).
3. When the free trial is used up, tell the user their remaining balance is exhausted and share the upgrade link (`https://tik2text.com/#pricing`) so they can set `export TIK2TEXT_API_KEY=TIK-XXXX-XXXX-XXXX`.

## Workflow Guidelines

1. **Pass the user's input directly**: Do not strip Douyin share text manually if unsure — the API parses links embedded in share copy automatically.
2. **Use `--format json` when metadata matters**: If the user asks for video title, author, duration, or script structure analysis, run with `--format json`.
3. **Never leak secrets**: Never print `TIK2TEXT_API_KEY` or the contents of `~/.config/tik2text/api_key` back to the user.
4. **Local video files**: For `.mp4`/`.mov`/`.mkv`, the script automatically calls local `ffmpeg` to extract a compact 16 kHz mono audio track before uploading so multi-GB videos upload in seconds. If `ffmpeg` is missing, relay the install command shown by the script.
5. **Follow-up tasks**: After extracting the transcript, fulfill whatever downstream request the user asked for (summary, key takeaways, translation, hook breakdown, rewritten script, meeting notes, etc.).
