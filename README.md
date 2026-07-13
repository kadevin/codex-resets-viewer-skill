# Codex Resets Viewer Skill

中文 | [English](#english)

一个 Codex 技能，用于从 `https://chatgpt.com/backend-api/wham/rate-limit-reset-credits` 获取 Codex 重置积分，并以安全的 Markdown 表格显示：

- 状态
- 发放日期
- 到期日期
- 兑换状态

## 安装

把仓库克隆到 Codex 技能目录，目录名必须是 `codex-resets-viewer`：

```bash
git clone https://github.com/kadevin/codex-resets-viewer-skill.git ~/.codex/skills/codex-resets-viewer
```

## 使用

在 Codex 中使用：

```text
Use $codex-resets-viewer to show my Codex reset credits as a Markdown chart.
```

也可以直接运行脚本：

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py
```

示例输出：

```markdown
| Status | Issue date | Expiration date | Redemption status |
| --- | --- | --- | --- |
| available | 2026-06-13 16:57:56 UTC+08:00 | 2026-07-13 16:57:56 UTC+08:00 | Not redeemed |
```

## 认证

脚本会在运行时读取本机的 `~/.codex/auth.json`，使用其中的 `tokens.access_token` 请求接口。

仓库不包含、不会保存、也不需要提交任何个人账号信息，包括：

- access token
- refresh token
- ID token
- account ID
- cookie
- 原始接口响应

## 安全设计

- 只输出 Markdown 表格。
- 不打印请求头、token 或 `auth.json` 内容。
- 不保存接口结果。
- 日期会转成本机时区，并显示为明确的 `UTC±HH:MM` 偏移格式。
- 表格单元格会转义 Markdown 管道符并移除换行，避免破坏 Markdown 表格结构。

## 调试

查看安全归一化后的 JSON 行：

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py --json
```

注意：`--json` 仍然不会输出原始认证信息或原始接口响应。

## 许可证

本项目使用 [The Unlicense](LICENSE)。你可以不受限制地复制、修改、发布、使用、编译、销售或分发本项目。

---

## English

A Codex skill that fetches Codex reset credits from `https://chatgpt.com/backend-api/wham/rate-limit-reset-credits` and renders a safe Markdown table with:

- status
- issue date
- expiration date
- redemption status

## Installation

Clone this repository into the Codex skills directory. The directory name must be `codex-resets-viewer`:

```bash
git clone https://github.com/kadevin/codex-resets-viewer-skill.git ~/.codex/skills/codex-resets-viewer
```

## Usage

Use it in Codex:

```text
Use $codex-resets-viewer to show my Codex reset credits as a Markdown chart.
```

Or run the bundled script directly:

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py
```

Example output:

```markdown
| Status | Issue date | Expiration date | Redemption status |
| --- | --- | --- | --- |
| available | 2026-06-13 16:57:56 UTC+08:00 | 2026-07-13 16:57:56 UTC+08:00 | Not redeemed |
```

## Authentication

The script reads the local `~/.codex/auth.json` file at runtime and uses `tokens.access_token` to call the endpoint.

This repository does not contain, store, or require committing any personal account data, including:

- access tokens
- refresh tokens
- ID tokens
- account IDs
- cookies
- raw endpoint responses

## Safety Design

- Emits a Markdown table only.
- Does not print request headers, tokens, or `auth.json` contents.
- Does not persist endpoint results.
- Converts dates to the local machine timezone and prints an explicit `UTC±HH:MM` offset.
- Escapes Markdown pipe characters and strips line breaks from table cells.

## Debugging

Print sanitized normalized rows as JSON:

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py --json
```

Note: `--json` still does not print raw credentials or the raw endpoint response.

## License

This project is released under [The Unlicense](LICENSE). You may copy, modify, publish, use, compile, sell, or distribute this project without restriction.
