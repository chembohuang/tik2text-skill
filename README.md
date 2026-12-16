# tik2text-skill

> Turn any **TikTok / Douyin link** or **local video/audio file** into clean transcript text directly inside your AI coding agent — zero Python dependencies, instant 3-minute free trial, powered by [Tik2Text](https://tik2text.com).

> 给 AI Agent 发一个 **抖音 / TikTok 链接** 或 **本地音视频文件路径**，直接返回带标点的完整口播文案。零 Python 第三方依赖，开箱即送 3 分钟免费试用额度，由 [Tik2Text](https://tik2text.com) 提供转写服务。

Works with **Claude Code**, **Cursor**, **Codex**, **Antigravity**, **OpenClaw**, and any agent supporting the [Agent Skills](https://agentskills.io) standard.

---

## Features / 核心特性

- **1-Line Install, Zero `pip install`**: Pure Python 3 standard library (`urllib`, `json`, `subprocess`).
- **3 Input Types**:
  - Public **TikTok** & **Douyin** URLs (including full Chinese share copy)
  - Local **audio files** (`MP3`, `WAV`, `M4A`, `AAC`, `OGG`, `FLAC`, `WebM`)
  - Local **video files** (`MP4`, `MOV`, `MKV`, `AVI`, etc.) — automatically strips a lightweight 16 kHz mono speech track locally via `ffmpeg` before uploading (a 1 GB 4K MP4 shrinks to a few MB)
- **Zero-Config Free Trial**: First run automatically provisions a **3-minute free trial key** (valid 7 days, cached locally at `~/.config/tik2text/api_key`).
- **Seamless Prepaid Upgrade**: Buy a prepaid key at [tik2text.com](https://tik2text.com/#pricing) (starts from 3 hours) and export `TIK2TEXT_API_KEY=TIK-XXXX-XXXX-XXXX`.

---

## Installation / 一键安装

### Option 1: `skills` CLI (Recommended)

```bash
npx skills add chembohuang/tik2text-skill
```

### Option 2: Manual Install

Clone or copy `skills/video-to-text` into your agent's skills directory:

```bash
git clone https://github.com/chembohuang/tik2text-skill.git
cp -r tik2text-skill/skills/video-to-text ~/.agents/skills/video-to-text
# Claude Code users can also copy to ~/.claude/skills/video-to-text
```

---

## Usage / 使用方式

### In Your AI Agent (Claude Code / Cursor / Codex / Antigravity)

Just ask naturally:

- *"Extract the transcript from this TikTok video and summarize the 3 main points: https://www.tiktok.com/@.../video/..."*
- *"提取这个抖音视频的口播文案，并帮我拆解前 5 秒的开头钩子：https://v.douyin.com/..."*
- *"Transcribe `./meeting.mp4` and turn it into action items."*

### Direct CLI Usage

```bash
# Public TikTok or Douyin URL
python3 skills/video-to-text/scripts/transcribe.py "https://v.douyin.com/xxxxxxxx/"

# Local MP4 video (extracts compact audio via local ffmpeg first)
python3 skills/video-to-text/scripts/transcribe.py ./demo.mp4

# Structured JSON output (title, author, duration, word_count, text, remaining_seconds)
python3 skills/video-to-text/scripts/transcribe.py ./podcast.mp3 --format json

# Save Markdown transcript to file
python3 skills/video-to-text/scripts/transcribe.py ./interview.wav --format markdown -o transcript.md

# Check remaining quota
python3 skills/video-to-text/scripts/transcribe.py --quota
```

---

## Configuration / 配置说明

| Variable | Description | Default |
|---|---|---|
| `TIK2TEXT_API_KEY` | Your Tik2Text prepaid key (`TIK-XXXX-XXXX-XXXX`) or trial key | Auto-provisions 3-min free trial on first run |
| `TIK2TEXT_KEY_FILE` | Custom path for caching the auto-provisioned trial key | `~/.config/tik2text/api_key` |
| `TIK2TEXT_API_BASE` | Override API base URL | `https://tik2text.com` |

> **Need more hours?** Grab a prepaid duration key at [https://tik2text.com/#pricing](https://tik2text.com/#pricing) and set:
> ```bash
> export TIK2TEXT_API_KEY="TIK-XXXX-XXXX-XXXX"
> ```

---

## Open API Reference / 开放接口说明

Want to call the API directly from your own scripts, n8n, or workflow?

- `POST https://tik2text.com/api/v1/trial-key` — Request a bounded free trial key (3 min, 7 days; IP/subnet/daily anti-abuse limits apply)
- `GET https://tik2text.com/api/v1/quota` — Query remaining balance (`Authorization: Bearer <KEY>`)
- `POST https://tik2text.com/api/v1/transcribe` — Transcribe either:
  - JSON body: `{"url": "https://www.tiktok.com/..."}`
  - Raw audio body: `Content-Type: audio/wav` + `X-Filename: audio.wav`

---

## License

[MIT](./LICENSE) © Tik2Text
