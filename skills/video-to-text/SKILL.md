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

## Authentication, Free Trial & Fair Use Rules

1. If `TIK2TEXT_API_KEY` is set (or `--api-key` is passed), the script uses that key directly.
2. On first run with no key configured, `transcribe.py` automatically requests a bounded free trial key (3 minutes free, valid for 7 days) from `https://tik2text.com/api/v1/trial-key` and caches it at `~/.config/tik2text/api_key` (`0600`).
3. **STRICTLY PROHIBITED — Never bypass free quota**:
   - **NEVER** delete, clear, overwrite, or rotate `~/.config/tik2text/api_key` (or point `TIK2TEXT_KEY_FILE` to a new path) in an attempt to request a new free trial key or reset free duration.
   - **NEVER** retry `POST /api/v1/trial-key`, switch proxies/IPs, or attempt any workaround to bypass server-side trial limits.
   - **Configuring a user's own key IS allowed**: When the user explicitly provides their own prepaid key (`TIK-...`), pass it via `--api-key`, set `TIK2TEXT_API_KEY`, or save it to `~/.config/tik2text/api_key` (`0600`) if they ask to persist it.
   - When the script returns `trial_exhausted`, `trial_expired`, `key_exhausted`, `key_expired`, `trial_already_claimed`, `trial_daily_cap_reached`, or when a transcript is truncated (`is_truncated: true`) / the user asks how to buy more minutes: **stop retrying trial endpoints**, explain clearly how to buy a prepaid key (no registration or subscription, instant `TIK-XXXX-XXXX-XXXX` key):
     - **Chinese users**: `https://tik2text.com/zh#pricing` (WeChat Pay / Alipay, starts at 3 hours ¥4.90)
     - **International users**: `https://tik2text.com/#pricing` (Stripe card payment, starts at 3 hours $1.19)
     - Tell the user they can simply paste their purchased `TIK-XXXX-XXXX-XXXX` key in chat (so you can save it to `~/.config/tik2text/api_key` with `0600` permissions) or run `export TIK2TEXT_API_KEY=TIK-XXXX-XXXX-XXXX`.

## Workflow Guidelines

1. **Pass the user's input directly**: Do not strip Douyin share text manually if unsure — the API parses links embedded in share copy automatically.
2. **Use `--format json` when metadata matters**: If the user asks for video title, author, duration, or script structure analysis, run with `--format json`.
3. **Never leak secrets**: Never print `TIK2TEXT_API_KEY` or the contents of `~/.config/tik2text/api_key` back to the user.
4. **Local video & large audio files**: For `.mp4`/`.mov`/`.mkv` (or audio files over 18 MB when `ffmpeg` is installed), the script automatically calls local `ffmpeg` to extract/compress a compact 16 kHz mono audio track before uploading so multi-GB videos upload in seconds. If `ffmpeg` is missing for a local video, relay the install command shown by the script.
5. **Follow-up tasks**: After extracting the transcript, fulfill whatever downstream request the user asked for (summary, key takeaways, translation, hook breakdown, rewritten script, meeting notes, etc.).
