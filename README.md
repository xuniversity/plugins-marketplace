# Kepler Plugins Marketplace

这是团队内部的插件市场仓库，用于分发可在 **Claude Code**、**Codex** 和 **Antigravity** 中安装的插件。

## 仓库说明

本仓库采用“通用规范 + 工作流打包”的形式：

- `kepler-rules`：独立的项目编码规范插件
- `riper-workflow`：整套 RIPER 工作流插件（包含 5 个 skills）
- `agent-team-vben-rules`：团队协作与 Vben 前端规范插件（根目录插件，包含 2 个 skills）

当前插件：

- `kepler-rules`
- `riper-workflow`
- `agent-team-vben-rules`
- `yunxiao-bug-export`
- `frontend-project-starter`
- `image2design`（Codex-only）
- `delegate-to-claude`（Codex-only）
- `university-formal-doc`
- `ui-in-place-mockup`
- `agent-dispatch`
- `codeup-task`
- `feature-user-manual`

当前 CLI 工具：

- `kuse`
- `codex-config`

关键目录结构：

```text
.
├── .claude-plugin/marketplace.json          # Claude Code 市场清单
├── .agents/plugins/marketplace.json         # Codex 市场清单
├── .claude-plugin/plugin.json               # 根目录插件 manifest（Claude）
├── .codex-plugin/plugin.json                # 根目录插件 manifest（Codex）
├── cli/                                     # 可手动安装的小型 CLI 工具
├── skills/                                  # 仓库根目录技能源文件
└── plugins/
    ├── kepler-rules/
    ├── riper-workflow/
    ├── frontend-project-starter/
    ├── image2design/
    ├── delegate-to-claude/
    ├── yunxiao-bug-export/
    ├── university-formal-doc/
    ├── ui-in-place-mockup/
    ├── agent-dispatch/
    ├── codeup-task/
    └── feature-user-manual/
```

`riper-workflow` 内包含以下 skills：

- `riper-research`
- `riper-plan`
- `riper-execute`
- `riper-review`
- `riper-innovate`

仓库根目录 `skills/` 维护可复用的独立 skill 源文件，目前包括：

- `agent-team`
- `frontend-design-system`
- `frontend-workflow-standards`
- `iconify-governance`
- `vben-component-rules`
- `yunxiao-bug-export`

其技能源文件直接维护在仓库根目录 `skills/` 下：

- `skills/agent-team/`
- `skills/frontend-design-system/`
- `skills/frontend-workflow-standards/`
- `skills/iconify-governance/`
- `skills/vben-component-rules/`
- `skills/yunxiao-bug-export/`

`frontend-design-system`、`frontend-workflow-standards`、`iconify-governance` 和 `vben-component-rules` 是从项目实践中抽象出的公共前端规范 skill，已去除具体项目名称和业务描述。`frontend-project-starter` 会把这些规范初始化到目标项目的 `.agents/` 通用层，并生成 `AGENTS.md`、`CLAUDE.md` 和 `.codex/skills` 兼容入口。

---

## 在 Claude Code 中安装

Claude Code 支持直接从 GitHub 仓库添加 marketplace。

### 方式一：直接使用 GitHub 仓库（推荐）

```bash
claude plugin marketplace add <owner>/<repo>
```

示例：

```bash
claude plugin marketplace add xuniversity/plugins-marketplace
```

### 方式二：使用本地路径

```bash
claude plugin marketplace add /绝对路径/plugins-marketplace
```

添加成功后，在 Claude Code 插件界面中找到本市场并安装：

- 需要 Kepler 编码规范时：`kepler-rules`
- 需要完整 RIPER 工作流时：`riper-workflow`（一次安装含 5 个 skills）
- 需要 Agent Team 协作和 Vben 规则时：安装根目录插件 `agent-team-vben-rules`（一次安装含 2 个 skills）
- 需要导出 Yunxiao 缺陷并生成本地制品时：安装 `yunxiao-bug-export`
- 需要初始化前端设计系统、共享组件和 Iconify 规范时：安装 `frontend-project-starter`
- 需要编写、改写或核验高校对外正式文书（情况说明、方案、报价、测试/复测报告等）时：安装 `university-formal-doc`
- 需要基于系统截图按前端设计 Token 做高保真局部 UI 改图时：安装 `ui-in-place-mockup`
- 需要按显式指令将任务分发给 Codex / Cursor / DeepSeek / Gemini（Helium / Neon）/ Claude 并跟进验收时：安装 `agent-dispatch`
- 需要按产品规范整理简短的 Codeup/云效需求任务时：安装 `codeup-task`
- 需要为已开发或已上线功能生成图文并茂的操作手册与培训指南（Markdown 预览 + 一键导出 Word `.docx`）时：安装 `feature-user-manual`

---

## 在 Codex 中安装

Codex 目前采用仓库内本地市场文件模式（`$REPO_ROOT/.agents/plugins/marketplace.json`）。

### 安装步骤

1. 克隆仓库到本地：

```bash
git clone https://github.com/xuniversity/plugins-marketplace.git
```

2. 在 Codex 中打开该仓库目录（作为当前工作目录）。
3. 确保存在市场文件：`.agents/plugins/marketplace.json`。
4. 重启 Codex（修改 marketplace 或 plugin 后也建议重启）。
5. 在 Codex 中打开 `/plugins`，选择 `Kepler Skills Marketplace`，安装所需插件。
6. 推荐安装 `riper-workflow` 以获得完整 RIPER 工作流能力。
7. 如果希望一次安装 `agent-team` 与 `vben-component-rules`，安装根目录插件 `agent-team-vben-rules`。
8. 如果需要导出 Yunxiao 缺陷列表、详情截图和 Markdown/JSON 制品，安装 `yunxiao-bug-export`。
9. 如果需要初始化一个带设计系统、前端规范和可选组件实现的项目，安装 `frontend-project-starter`。
10. 如果需要把截图或设计稿复刻为高保真响应式设计实现，并使用 Image Gen 生成复杂位图资产、用截图 diff 校准，安装 `image2design`。
11. 如果需要把明确任务委托给本机 Claude Code headless 执行，并由 Codex 回收状态和最终验收，安装 `delegate-to-claude`。
12. 如果需要编制、审校或排版面向高校客户的正式对外文书（情况说明、立项方案、报价、验收/复测报告、师生指南、招采参数等），安装 `university-formal-doc`。
13. 如果需要基于已有页面截图（可选参考图）按前端设计 Token 快速生成局部 UI 微调设计稿，安装 `ui-in-place-mockup`。
14. 如果需要按显式指令把子任务分发给 Codex / Cursor / DeepSeek / Gemini（Helium / Neon）/ Claude 并保留会话 ID 跟进验收，安装 `agent-dispatch`。
15. 如果需要把产品需求整理为简短规范的 Codeup / 云效任务（或按授权写入云效），安装 `codeup-task`。
16. 如果需要为已开发或即将上线的功能生成图文并茂的用户操作手册与培训指南（支持源码核对、PC/H5 脱敏截图、Markdown 预览与内置脚本一键导出出版级 Word `.docx`），安装 `feature-user-manual`。

如果只是浏览或维护技能源文件，请直接查看仓库根目录 `skills/`。

`image2design` 和 `delegate-to-claude` 当前只加入 Codex marketplace；前者依赖 Codex 的 `$imagegen`、浏览器截图和本地 diff 校准流程，后者依赖 Codex 侧的委托编排与最终验收流程，暂不加入 Claude Code marketplace。

CLI 工具不作为 marketplace plugin 安装；请查看 `cli/README.md` 并手动安装需要的脚本。仓库只提交脚本源码和 `.example` 模板，不提交真实本机配置或凭据。

---

## 在 Antigravity 中安装与使用

先将本仓库克隆到本地（例如 `~/Code/skills/plugins-marketplace`）：

```bash
git clone https://github.com/xuniversity/plugins-marketplace.git
```

以下三种方式可按需选用（推荐方式一或方式二）：

### 方式一：使用 `agy plugin install` 安装单个插件（推荐）

新上架的 `university-formal-doc`、`ui-in-place-mockup`、`agent-dispatch`、`codeup-task`、`feature-user-manual` 均已内置 Antigravity 原生 `plugin.json`，可直接通过 `agy` CLI 安装；仅包含 `.claude-plugin/plugin.json` 的既有插件（如 `kepler-rules`、`riper-workflow`、`yunxiao-bug-export` 等）也会在安装时由 `agy plugin install` 自动转换为 Antigravity 插件格式：

```bash
cd plugins-marketplace

# 安装指定插件
agy plugin install ./plugins/university-formal-doc
agy plugin install ./plugins/ui-in-place-mockup
agy plugin install ./plugins/agent-dispatch
agy plugin install ./plugins/codeup-task
agy plugin install ./plugins/feature-user-manual
```

常用插件管理命令（也可以在 Antigravity 侧栏 Customizations 页面直接开关和卸载）：

```bash
agy plugin list [--json]     # 查看已安装插件
agy plugin enable <name>     # 启用插件
agy plugin disable <name>    # 停用插件
agy plugin uninstall <name>  # 卸载插件
```

### 方式二：通过 `plugins.json` / `skills.json` 声明式挂载（随 `git pull` 自动同步）

如果不希望每次更新都重新执行 `agy plugin install`，可在 Antigravity 全局配置目录 `~/.gemini/config/`（或具体项目的 `.agents/` 目录）通过 JSON 清单直接引用本仓库路径，之后只需 `git pull` 即可同步更新：

1. **挂载原生插件（`~/.gemini/config/plugins.json`）**  
   注意：`plugins.json` 的 `entries` 只会扫描包含原生 `plugin.json` 的插件目录（如 `university-formal-doc`、`ui-in-place-mockup`、`agent-dispatch`、`codeup-task`、`feature-user-manual`）。

   ```json
   {
     "entries": [
       {
         "path": "/绝对路径/plugins-marketplace/plugins",
         "include_only": [
           "university-formal-doc",
           "ui-in-place-mockup",
           "agent-dispatch",
           "codeup-task",
           "feature-user-manual"
         ]
       }
     ]
   }
   ```

2. **挂载独立技能目录（`~/.gemini/config/skills.json` 或项目级 `.agents/skills.json`）**  
   每个插件的 `skills/` 目录或仓库根目录 `skills/` 均可按需局部引入，支持用 `include_only` / `exclude` 精确筛选：

   ```json
   {
     "entries": [
       {
         "path": "/绝对路径/plugins-marketplace/skills",
         "include_only": ["vben-component-rules", "frontend-design-system"]
       },
       {
         "path": "/绝对路径/plugins-marketplace/plugins/university-formal-doc/skills"
       }
     ]
   }
   ```

### 方式三：软链单个技能到全局目录

如果只想启用某一个技能，也可以直接软链到 Antigravity 全局技能目录 `~/.gemini/config/skills/`：

```bash
ln -s /绝对路径/plugins-marketplace/plugins/university-formal-doc/skills/university-formal-doc ~/.gemini/config/skills/university-formal-doc
```

> 说明：部分插件依赖外部工具或本地环境（如 `ui-in-place-mockup` 依赖图像生成工具、`agent-dispatch` 依赖目标 CLI 与 API Key、`codeup-task` 写入云效需本机配置 `aliyun devops` CLI 与默认项目元数据），使用前请先阅读对应插件目录下的 `README.md`。

---

## 更新与维护

- 拉取最新插件与市场配置：

```bash
git pull
```

- 新增或调整 root `skills/` 下的 skill 时，请同时更新根目录 plugin manifest 和两份 marketplace：
  - `.claude-plugin/plugin.json`
  - `.codex-plugin/plugin.json`
  - `.claude-plugin/marketplace.json`
  - `.agents/plugins/marketplace.json`
