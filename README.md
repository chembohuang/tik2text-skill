# tik2text-skill

**English** | [简体中文](./README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-10b981.svg)](https://agentskills.io)
[![Tik2Text MCP connector](https://glama.ai/mcp/connectors/io.github.chembohuang/tik2text/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.chembohuang/tik2text)
[![mcptry](https://mcptry.com/badge/io.github.chembohuang/tik2text)](https://mcptry.com/servers/io.github.chembohuang/tik2text)

> Turn any **TikTok / Douyin link** or **local video/audio file** into clean, punctuated transcript text directly inside your AI coding agent — zero Python dependencies, instant 3-minute free trial, powered by [Tik2Text](https://tik2text.com).

Works out of the box with **Claude Code**, **Cursor**, **Codex**, **Antigravity**, **OpenClaw**, and any agent supporting the [Agent Skills](https://agentskills.io) specification.

---

## Highlights

- **Zero `pip install`**: Pure Python 3 standard library (`urllib`, `json`, `subprocess`).
- **3 Input Types**:
  - Public **TikTok** & **Douyin** URLs (including full Chinese share copy)
  - Local **audio files** (`MP3`, `WAV`, `M4A`, `AAC`, `OGG`, `FLAC`, `WebM`)
  - Local **video files** (`MP4`, `MOV`, `MKV`, `AVI`, etc.) — automatically extracts a lightweight 16 kHz mono speech track locally via `ffmpeg` before uploading (a 1 GB 4K MP4 shrinks to a few MB)
- **Zero-Config Free Trial**: On first run without a key, automatically provisions a **3-minute free trial key** (valid 7 days, cached locally at `~/.config/tik2text/api_key` with `0600` permissions).
- **Simple Prepaid Upgrade**: Need more hours? Grab a prepaid duration key at [tik2text.com/#pricing](https://tik2text.com/#pricing) (starts from 3 hours) and export `TIK2TEXT_API_KEY`.

---

## Installation

### Option 1: `skills` CLI (Recommended)

```bash
npx skills add chembohuang/tik2text-skill
```

### Option 2: Manual Install

```bash
git clone https://github.com/chembohuang/tik2text-skill.git
cp -r tik2text-skill/skills/video-to-text ~/.agents/skills/video-to-text
# Claude Code users can also copy to ~/.claude/skills/video-to-text
```

---

## Usage

### 1. Ask Your AI Agent Directly

Once installed, just paste a link or file path in natural language:

- *"Extract the transcript from this TikTok video and summarize the 3 main points: https://www.tiktok.com/@creator/video/1234567890"*
- *"Transcribe `./meeting.mp4` and turn it into meeting notes and action items."*
- *"Compare the opening 5-second hooks across `./a.mp4`, `./b.mp4`, and `./c.mp4`."*

### 2. Direct CLI Usage

```bash
# Public TikTok or Douyin URL (also accepts full Douyin share copy)
python3 skills/video-to-text/scripts/transcribe.py "https://www.tiktok.com/@creator/video/1234567890"

# Local MP4 / MOV / MKV video (extracts compact audio locally via ffmpeg first)
python3 skills/video-to-text/scripts/transcribe.py ./demo.mp4

# Local audio file (mp3 / wav / m4a / aac / ogg / flac / webm)
python3 skills/video-to-text/scripts/transcribe.py ./podcast.mp3

# Structured JSON output (title, author, duration, word_count, text, remaining_seconds)
python3 skills/video-to-text/scripts/transcribe.py ./demo.mp4 --format json

# Save Markdown transcript to a file
python3 skills/video-to-text/scripts/transcribe.py ./interview.wav --format markdown -o transcript.md

# Check remaining balance
python3 skills/video-to-text/scripts/transcribe.py --quota
```

### 3. Remote MCP Server (Zero Python / Works in Claude.ai, Cherry Studio, Cursor, Trae, Dify, Coze)

No local Python or CLI needed for public TikTok/Douyin URLs — connect directly to the stateless Streamable HTTP MCP endpoint:

- **MCP Endpoint**: `https://tik2text.com/mcp`
- **Tools**: `transcribe_video`, `get_quota`, `request_trial_key`
- **Auth**: Pass `Authorization: Bearer TIK-XXXX-XXXX-XXXX` header (recommended), or let the assistant call `request_trial_key` once for a free 3-minute trial. For clients without custom header fields, `?api_key=YOUR_KEY` is also supported (redacted from server logs).

```json
{
  "mcpServers": {
    "tik2text": {
      "url": "https://tik2text.com/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_TIK2TEXT_API_KEY"
      }
    }
  }
}
```

### 4. ChatGPT Custom GPT / Coze / Dify OpenAPI Schema

Import the OpenAPI 3.1.0 schema URL directly into **ChatGPT Custom GPT Actions**, **Coze**, **Dify**, or **FastGPT**:

- **OpenAPI Schema URL**: `https://tik2text.com/api/v1/openapi.json`

### 5. Direct Open API (`curl` / n8n / Custom Workflows)

```bash
# 1. Request a bounded free trial key (3 min / 7 days; IP/subnet/daily limits apply)
curl -sS -X POST https://tik2text.com/api/v1/trial-key \
  -H "Content-Type: application/json" \
  -d '{"client":"my-workflow"}'

# 2. Check remaining quota
curl -sS https://tik2text.com/api/v1/quota \
  -H "Authorization: Bearer YOUR_API_KEY"

# 3. Transcribe a TikTok or Douyin URL
curl -sS -X POST https://tik2text.com/api/v1/transcribe \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.tiktok.com/@creator/video/1234567890"}'

# 4. Upload a local audio file
curl -sS -X POST https://tik2text.com/api/v1/transcribe \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: audio/mpeg" \
  -H "X-Filename: demo.mp3" \
  --data-binary @./demo.mp3
```

---

## Configuration

| Variable | Description | Default |
|---|---|---|
| `TIK2TEXT_API_KEY` | Prepaid key (`TIK-XXXX-XXXX-XXXX`) or trial key (`TRIAL-...`) | Auto-provisions 3-min free trial on first run |
| `TIK2TEXT_KEY_FILE` | Custom path for caching the auto-provisioned trial key | `~/.config/tik2text/api_key` |
| `TIK2TEXT_API_BASE` | Override API base URL | `https://tik2text.com` |

### How to Buy & Configure a Prepaid Key

No account registration or recurring subscription required — pay only for the hours you need:

1. **Get a prepaid key**: Purchase a duration pack at [tik2text.com/#pricing](https://tik2text.com/#pricing) (Stripe card payment, from **$1.19 / 3 hours**) or [tik2text.com/zh#pricing](https://tik2text.com/zh#pricing) (WeChat Pay / Alipay, from **¥4.90 / 3 hours**). You receive a `TIK-XXXX-XXXX-XXXX` key immediately after checkout.
2. **Apply your key**:
   - **Agent Skill**: Paste your `TIK-XXXX-XXXX-XXXX` key to your assistant to save in `~/.config/tik2text/api_key`, or set:
     ```bash
     export TIK2TEXT_API_KEY="TIK-XXXX-XXXX-XXXX"
     ```
   - **Remote MCP**: Pass the key in chat (`api_key` argument), set the client header `Authorization: Bearer TIK-XXXX-XXXX-XXXX`, or append `?api_key=TIK-XXXX-XXXX-XXXX` to the MCP URL for clients without custom headers.

---

## Free Trial Policy & Fair Use

- **Allowance**: Each auto-provisioned trial key (`TRIAL-...`) includes **3 minutes** of total transcription (valid for **7 days**, up to **20 MB** per audio upload, queued behind prepaid traffic).
- **Server-Side Limits**: Trial issuance is enforced server-side (1 trial key per IP per 30 days, per-subnet daily cap, and a global daily cap).
- **No Bypass / No Key Deletion**: Deleting `~/.config/tik2text/api_key` or changing `TIK2TEXT_KEY_FILE` **will not reset** your free quota and is explicitly prohibited in `SKILL.md`. If you delete a trial key by mistake, the server will not re-issue it for the same IP during the cooldown window (you can still use the 3 free daily minutes on [tik2text.com](https://tik2text.com) in a browser, or upgrade to a prepaid key).
- **Prepaid Keys (`TIK-...`)**: Start from 3 hours at [tik2text.com/#pricing](https://tik2text.com/#pricing), support up to **100 MB** uploads with priority processing, and can always be recovered by order ID or email if misplaced.

---

## License

[MIT](./LICENSE) © [Tik2Text](https://tik2text.com)
