# tik2text-skill

[English](./README.md) | **简体中文**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-10b981.svg)](https://agentskills.io)

> 给 AI Agent 发一个 **抖音 / TikTok 链接** 或 **本地音视频文件路径**，直接返回带标点的完整口播文案。零 Python 第三方依赖，首次运行自动送 3 分钟免费试用额度，由 [Tik2Text](https://tik2text.com/zh) 提供转写服务。

开箱兼容 **Claude Code**、**Cursor**、**Codex**、**Antigravity**、**OpenClaw** 及所有支持 [Agent Skills](https://agentskills.io) 规范的 AI 工具。

---

## 核心特性

- **零 `pip install` 依赖**：纯 Python 3 标准库实现（`urllib`、`json`、`subprocess`），不污染本地环境。
- **支持 3 类输入**：
  - **抖音 / TikTok 公开链接**（支持直接粘贴整段抖音分享口令）
  - **本地音频文件**（`MP3`、`WAV`、`M4A`、`AAC`、`OGG`、`FLAC`、`WebM`）
  - **本地视频文件**（`MP4`、`MOV`、`MKV`、`AVI` 等）——自动调用本机 `ffmpeg` 先抽取轻量 16 kHz 单声道语音轨再上传（1 GB 的 4K MP4 也能压缩到几 MB 秒传）
- **零配置免费试用**：首次运行未配置 Key 时，自动领取 **3 分钟免费试用 Key**（7 天有效，按 `0600` 权限缓存在 `~/.config/tik2text/api_key`）。
- **无缝升级付费时长卡**：需要更多时长时，在 [tik2text.com/zh](https://tik2text.com/zh#pricing) 购买时长卡密（3 小时起）并设置 `TIK2TEXT_API_KEY` 即可直接使用。

---

## 安装方式

### 方式一：`skills` CLI 一键安装（推荐）

```bash
npx skills add chembohuang/tik2text-skill
```

### 方式二：手动克隆安装

```bash
git clone https://github.com/chembohuang/tik2text-skill.git
cp -r tik2text-skill/skills/video-to-text ~/.agents/skills/video-to-text
# Claude Code 用户也可复制到 ~/.claude/skills/video-to-text
```

---

## 使用示例

### 1. 在 AI Agent 中直接对话

安装后直接发链接或文件路径，不需要记任何命令：

- *“提取这个抖音视频的口播文案，并帮我拆解它前 3 秒的开头钩子：https://v.douyin.com/xxxxxxxx/”*
- *“把这个 TikTok 视频转成文字，并翻译成中文要点总结：https://www.tiktok.com/@creator/video/1234567890”*
- *“帮我转写 `./meeting.mp4`，整理成会议纪要和待办清单。”*
- *“批量提取 `./a.mp4`、`./b.mp4`、`./c.mp4` 的口播文案，对比它们的开头写法。”*

### 2. 命令行直接使用（CLI）

```bash
# 抖音 / TikTok 链接（支持直接粘贴整段抖音分享口令）
python3 skills/video-to-text/scripts/transcribe.py "6.12 复制打开抖音，看看这个视频 https://v.douyin.com/xxxxxxxx/"

# 本地 MP4 / MOV / MKV 视频（自动调用本机 ffmpeg 先抽音轨再上传）
python3 skills/video-to-text/scripts/transcribe.py ./demo.mp4

# 本地音频文件（mp3 / wav / m4a / aac / ogg / flac / webm）
python3 skills/video-to-text/scripts/transcribe.py ./podcast.mp3

# 输出完整 JSON（含标题、作者、时长、字数、剩余额度）
python3 skills/video-to-text/scripts/transcribe.py ./demo.mp4 --format json

# 保存为 Markdown 文件
python3 skills/video-to-text/scripts/transcribe.py ./interview.wav --format markdown -o transcript.md

# 查看当前 Key 剩余额度
python3 skills/video-to-text/scripts/transcribe.py --quota
```

### 3. 远程 MCP 接入（免装 Python，直接用于 Claude.ai / Cherry Studio / Cursor / Trae / 扣子 / Dify）

如果只提取抖音/TikTok 公开链接，无需本地 Python 或命令行，直接在支持 **Streamable HTTP MCP** 的对话框里填入远程地址即可：

- **Remote MCP 地址**：`https://tik2text.com/mcp`
- **暴露工具**：`transcribe_video`、`get_quota`、`request_trial_key`
- **鉴权方式**：优先在请求头填 `Authorization: Bearer TIK-XXXX-XXXX-XXXX`；未配置 Key 时可让 AI 先调一次 `request_trial_key` 领 3 分钟免费试用。对不支持自定义 Header 的客户端，也兼容在 URL 后拼 `?api_key=YOUR_KEY`（服务端已做日志脱敏）。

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

### 4. ChatGPT Custom GPT / 扣子（Coze）/ Dify 接入（OpenAPI）

直接导入 OpenAPI 3.1 规范 URL 即可创建插件或 Custom GPT Action：

- **OpenAPI Schema 地址**：`https://tik2text.com/api/v1/openapi.json`

### 5. 直接调 Open API（`curl` / n8n / 自定义工作流）

```bash
# 1. 领取免费试用 Key（3 分钟 / 7 天，受 IP / 网段 / 每日总量风控保护）
curl -sS -X POST https://tik2text.com/api/v1/trial-key \
  -H "Content-Type: application/json" \
  -d '{"client":"my-workflow"}'

# 2. 查询 Key 剩余额度
curl -sS https://tik2text.com/api/v1/quota \
  -H "Authorization: Bearer YOUR_API_KEY"

# 3. 传抖音 / TikTok 链接转文字
curl -sS -X POST https://tik2text.com/api/v1/transcribe \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://v.douyin.com/xxxxxxxx/"}'

# 4. 上传本地音频转文字
curl -sS -X POST https://tik2text.com/api/v1/transcribe \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: audio/mpeg" \
  -H "X-Filename: demo.mp3" \
  --data-binary @./demo.mp3
```

---

## 环境变量说明

| 变量名 | 说明 | 默认值 |
|---|---|---|
| `TIK2TEXT_API_KEY` | 付费时长卡密（`TIK-XXXX-XXXX-XXXX`）或试用 Key（`TRIAL-...`） | 首次运行自动领取 3 分钟免费试用 Key |
| `TIK2TEXT_KEY_FILE` | 自动缓存试用 Key 的本地路径 | `~/.config/tik2text/api_key` |
| `TIK2TEXT_API_BASE` | 自定义 API 地址 | `https://tik2text.com` |

### 如何购买并配置付费时长卡密

免费 3 分钟试用用完后，无需注册账号或包月订阅，直接按量购买时长卡密即可：

1. **购买卡密**：打开 [tik2text.com/zh#pricing](https://tik2text.com/zh#pricing)（支持微信 / 支付宝扫码，3 小时体验卡 ¥4.90 起），付款后页面立即显示 `TIK-XXXX-XXXX-XXXX` 格式卡密。
2. **配置使用（三选一）**：
   - **Skill 用户**：直接把 `TIK-XXXX-XXXX-XXXX` 发给你的 AI 助手（让它写入 `~/.config/tik2text/api_key`），或在终端执行：
     ```bash
     export TIK2TEXT_API_KEY="TIK-XXXX-XXXX-XXXX"
     ```
   - **豆包 / 远程 MCP 用户**：直接在对话里把卡密发给助手，或在连接器配置请求头 `Authorization: Bearer TIK-XXXX-XXXX-XXXX`（若客户端无请求头配置项，可将连接地址改为 `https://tik2text.com/mcp?api_key=TIK-XXXX-XXXX-XXXX`）。

---

## 免费试用规则与风控说明

- **试用额度**：首次自动领取的免费试用 Key（`TRIAL-...`）包含 **3 分钟** 总转写时长（**7 天有效**，单次上传上限 **20 MB**，走免费队列排队，不抢占付费并发）。
- **服务端风控**：试用 Key 发放由服务端统一风控（单 IP 30 天限领 1 次、同网段每日限额、全站每日总发放硬上限）。
- **禁止删 Key 绕过**：删除本地 `~/.config/tik2text/api_key` 或修改 `TIK2TEXT_KEY_FILE` **不会重置免费额度**，且 `SKILL.md` 内已明确禁止 Agent 通过删 Key、换缓存路径或重复请求试用接口绕过免费时长。误删试用 Key 后冷却期内服务端不会重发（可在浏览器访问 [tik2text.com/zh](https://tik2text.com/zh) 使用网页端每日 3 分钟免费额度，或升级付费卡密）。
- **付费时长卡（`TIK-...`）**：3 小时起（[tik2text.com/zh#pricing](https://tik2text.com/zh#pricing)），支持最高 **100 MB** 上传与付费优先通道；本地丢失可随时在官网通过订单或邮箱找回。

---

## 开源协议

[MIT](./LICENSE) © [Tik2Text](https://tik2text.com/zh)
