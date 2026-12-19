---
name: agent-dispatch
description: >-
  仅在用户显式要求将任务分发、派单或转交给 Codex（Sol / Astra，即 GPT-6.2 Sol / GPT-6.3 Astra）、Cursor、DeepSeek、Gemini（Helium / Neon）
  或 Claude（Antigravity Opus / Sonnet）执行并由主控跟进验收时使用。默认常规开发、排查或问答任务严禁自动触发分发。
---

# 多引擎任务分发与跟进（Agent Dispatch）

由 Antigravity 主会话担任 Tech Lead（拆解需求、设定边界、派单、检查 `git diff` 与验证结果、打回返工、最终收口），通过统一脚本把执行任务分发给外部 CLI Agent，并保留 `session_id` 支持原上下文续聊跟进。

## 触发红线

- **默认不分发**：用户没有明确要求分发给 Codex / GPT / Sol / Astra / Cursor / DeepSeek / Gemini / Claude 时，由主控直接完成任务，**严禁擅自把任务转包给外部 Agent**。
- 只有当用户显式指令（例如：“派给 sol”、“用 gpt 改”、“派给 codex sol”、“用 astra 改一下”、“派给 astra max”、“用 cursor 改”、“让 deepseek 跑一下”、“用 gemini 改一下”、“派给 helium”、“派给 neon”、“派给 claude opus”、“用 claude sonnet 改一下”、“并行分发给 astra 和 gemini，你来跟进”）时，才激活本 Skill。
- 用户说“gpt / sol / codex sol”时，派发 Codex 的 `codex-sol`；说“astra / codex astra”时，默认派发 `codex-astra`（`high`），重型攻坚或明确要更高深度时派 `codex-astra-max`（`max`）。Cursor 版 GPT（`cursor-sol` / `cursor-sol-high`）当前已停用。

## 预设级别与默认模型

| 级别（`--tier`） | 底层 CLI | 默认模型 | 思考深度 / 模式 | 典型定位 |
|---|---|---|---|---|
| `codex-sol`（别名 `sol` / `gpt` / `gpt-max` / `sol-max`） | `codex exec` | `gpt-6.2-sol` | `max` | 编码主力、功能改造、深度排查与高质量评审（需更快时可传 `--effort high`） |
| `codex-astra`（别名 `astra` / `astra-high`） | `codex exec` | `gpt-6.3-astra` | `high` | 高质量主力开发、复杂功能实现、跨模块改动与评审 |
| `codex-astra-max`（别名 `astra-max`） | `codex exec` | `gpt-6.3-astra` | `max` | 旗舰深度攻坚、复杂架构改造、疑难排查与交叉复核 |
| `cursor` | `cursor-agent` | `grok-4.7-xhigh-fast`（Grok 4.7 EH fast） | `--mode ask` / `--force` | 中快节奏开发、敏捷迭代、常规页面/接口改动 |
| `deepseek` | `dsh --profile headless` | `deepseek-v4.1-flash-1214`（`opendesign` 路由） | `reasoningEffort: max` | 轻量/高性价比/铺量任务（文档、脚本、单测、检索） |
| `gemini`（别名 `helium` / `helium-high` / `gemini-helium`） | `agy --print=...` | `gemini-helium-high` | `--mode plan` / `--mode auto --dangerously-skip-permissions` | 日常前后端主力（常规开发、测试补齐、快速修改与并行子任务） |
| `gemini-neon`（别名 `neon` / `neon-high`） | `agy --print=...` | `gemini-4-neon-high` | `--mode plan` / `--mode auto --dangerously-skip-permissions` | 重型多文件重构、跨前后端复杂联调、深度排查与交叉评审 |
| `claude-opus` | `agy --print=...` | `claude-opus-5-5-high` | `--mode plan` / `--mode auto --dangerously-skip-permissions` | 复杂架构、疑难排查与高难度代码改造 |
| `claude-sonnet` | `agy --print=...` | `claude-sonnet-5-5-high` | `--mode plan` / `--mode auto --dangerously-skip-permissions` | 中高配主力开发、常规功能实现与代码评审 |

> 注：Codex 档位说明——`codex-sol` 精简为单档默认 `max`，如需更快可临时传 `--effort high`；`codex-astra` 与 `codex-astra-max` 按 `high` / `max` 两档分流，如需极深度思考可临时传 `--effort ultra`（`gpt-6.3-astra` 支持 `low` / `medium` / `high` / `xhigh` / `max` / `ultra` / `persistent`）。
>
> 已停用：Cursor 版 GPT（`cursor-sol` / `cursor-sol-high`，配置保留在脚本中，将 `CURSOR_GPT_ENABLED` 置为 `True` 即可恢复）；`cursor`（Grok 4.7）保持可用。
>
> 注：Gemini 两档分流——常规前后端任务用 `gemini`（Helium High，`gemini-helium-high`，已替代原 Hydrogen），复杂/多文件/深度排查与交叉评审用 `gemini-neon`（Neon High，`gemini-4-neon-high`）；Helium 的 CLI 模型 ID 不含 `-4-`，临时切档可传 `--model gemini-helium-xhigh` / `gemini-helium-medium` / `gemini-helium-low` 或 `--model gemini-4-neon-medium`。
>
> 注：`claude-opus` 与 `claude-sonnet` 默认均走 `high` 档；若需临时切换同系列的 `medium` / `low` 档位，可额外传 `--model claude-opus-5-5-medium` / `--model claude-sonnet-5-5-low` 等。

备用 DeepSeek 官方路由档位（**仅用户明确指定时使用，遇到配额/余额错误绝不静默降级**）：
- `deepseek-official-flash`：`deepseek-official` + `deepseek-flash` + `max`
- `deepseek-official-pro`：`deepseek-official` + `deepseek-v4-pro` + `max`

## 工作区与并行隔离规则

1. **单任务写代码**：默认直接在当前工作区修改（`--cwd <目标仓库>`），**不要**擅自新建 worktree，除非用户明确指定需要 worktree。
2. **多任务并行写代码**：**必须**为每个并发写任务创建独立 `git worktree` 隔离（主控先执行 `git worktree add` 建好工作树并记录路径，再把各自路径传给 `--cwd`），验收合回后再清理临时 worktree。
3. **只读调研 / 评审**：可任意并发执行，统一使用 `--mode readonly`。

## 标准派发与跟进闭环（SOP）

统一入口脚本：[dispatch_agent.py](./scripts/dispatch_agent.py)（运行记录写入 `/tmp/agy-agent-dispatch/runs/`，原始日志写入 `/tmp/agy-agent-dispatch/logs/`）。命令中的 `<skill-dir>` 请替换为本技能实际安装目录。

### 1. 整理任务简报并派发
给外部 Agent 的 prompt 必须自包含：
- **目标**：要完成什么事；
- **范围**：目标仓库、目录/文件及禁止触碰的范围；
- **约束**：项目关键规范、构建/测试命令；
- **完成定义**：明确要求其在结尾汇报改动文件、自测命令与结果。

派发命令示例：

```bash
# 只读调研/评审
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier deepseek \
  --mode readonly \
  --cwd /path/to/repo \
  --prompt "任务描述..."

# 单任务写代码（当前工作区直接改）
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier cursor \
  --mode write \
  --cwd /path/to/repo \
  --prompt "任务描述..."

# 日常主力 / 轻量高速修改（Gemini Helium）
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier gemini \
  --mode write \
  --cwd /path/to/repo \
  --prompt "任务描述..."

# 中高配主力开发（Antigravity Claude Sonnet / Opus）
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier claude-sonnet \
  --mode write \
  --cwd /path/to/repo \
  --prompt "任务描述..."

# 多任务并行写代码（先各自建好 git worktree，再分别传入 --cwd）
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier codex-astra \
  --mode write \
  --cwd /path/to/worktree-a \
  --prompt "子任务 A..."

# Codex Sol / Astra Max 深度攻坚
python3 <skill-dir>/scripts/dispatch_agent.py run \
  --tier codex-astra-max \
  --mode write \
  --cwd /path/to/repo \
  --prompt "复杂改造任务..."
```

长任务（尤其 `codex-astra-max` / `codex-sol` 的 `max` 模式）在后台异步运行时，结束当前回合等待系统回调即可，不要轮询 `manage_task`。

### 2. 主控独立验收
外部 Agent 返回 JSON 摘要后，主控**不得只凭对方口头汇报下结论**，必须核对：
- 写任务：检查 `git -C <workdir> status -sb` 与 `git -C <workdir> diff`，确认无越界改动和残留调试代码；
- 按需运行对应构建、类型检查或单测验证；
- 如果对方未完成或结果有偏差，查看 `log_path` 并进入第 3 步。

### 3. 沿原上下文打回返工（Resume）
使用脚本记录的 `run_id` 直接续聊，无需重复铺垫完整上下文：

```bash
python3 <skill-dir>/scripts/dispatch_agent.py resume \
  --run-id <上一步返回的 run_id> \
  --prompt "核对到以下问题，请修复并重跑验证：1) ... 2) ..."
```

查询历史与详情：

```bash
python3 <skill-dir>/scripts/dispatch_agent.py list
python3 <skill-dir>/scripts/dispatch_agent.py show --run-id <run_id>
```

### 4. 合流收口
验收全部通过后（若有多任务 worktree 则合回目标分支并清理 worktree），向用户汇报：使用的引擎与级别、`run_id`/`session_id`、实际改动、主控复核过的验证结果及剩余风险。

## 已知坑点与排障

- **Cursor**：非交互脚本使用 `--output-format stream-json` 并关闭 stdin（脚本已内置），避免 `json` 模式在工具调用后卡住；若报未登录，提示用户终端执行 `cursor-agent login`。
- **DeepSeek (`dsh`)**：`deepseek` 默认走 `opendesign` 的 `deepseek-v4.1-flash-1214` (`max`)；若返回 `QUOTA` / `402 insufficient_balance`，立即停止并如实告知用户充值或询问是否改用 `deepseek-official-flash` / `deepseek-official-pro`，严禁擅自降级模型。`stderr` 中出现的 `all_proxy names a SOCKS proxy` 为无害直连提示，可忽略。
- **Codex**：不可传 `--ephemeral`，否则会话不会落盘导致无法 `resume`（脚本已禁止）；脚本会自动在 `PATH`、pnpm 全局目录及 ChatGPT.app 内置目录中优先选用版本最新的 `codex` 可执行文件（`gpt-6.3-astra` 需要较新版 CLI，如 `>= 0.177.3`；也可通过环境变量 `AGY_CODEX_BIN` 显式指定）。
- **Cursor 版 GPT（已停用）**：`cursor-sol` / `cursor-sol-high` 已通过 `CURSOR_GPT_ENABLED = False` 停用，避免消耗 Cursor GPT 额度；需要切回时在脚本中改为 `True` 即可。`cursor`（Grok 4.7）不受影响。
- **Antigravity (`agy`：Gemini Helium / Neon / Claude Opus / Sonnet)**：均通过本机 `agy` CLI 调度（`--print=...` 传入任务、`--output-format json` 返回 `conversation_id` 并支持 `--resume` 原会话跟进）。
