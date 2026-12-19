# agent-dispatch

独立技能插件，包含 `agent-dispatch` 单个 skill，用于在用户**显式要求派单**时，通过统一脚本将任务分发给外部 CLI Agent（Codex / Cursor / DeepSeek / Gemini（Helium / Neon）/ Claude），并由主控独立验收与收口。

## Skill path

- `skills/agent-dispatch/SKILL.md`
- `skills/agent-dispatch/scripts/dispatch_agent.py`
- `skills/agent-dispatch/resources/dsh-*.patch.yml`

## Dependency requirements

- 需要本机 Python 3。
- 按需安装并完成登录的目标引擎 CLI（仅实际使用对应 `--tier` 时需要）：
  - `codex`（对应 `codex-sol` / `codex-astra` / `codex-astra-max`）
  - `cursor-agent` / `agent`（对应 `cursor`）
  - `dsh`（对应 `deepseek` / `deepseek-official-*`；其中 `deepseek` 默认走的 `opendesign` 路由需在环境中设置 `OPENDESIGN_API_KEY`）
  - `agy`（对应 `gemini`（Helium，别名 `helium`） / `gemini-neon` / `claude-opus` / `claude-sonnet`）
