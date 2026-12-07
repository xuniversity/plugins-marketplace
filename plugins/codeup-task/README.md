# codeup-task

独立技能插件，包含 `codeup-task` 单个 skill，用于将产品需求整理为简短的 Codeup / 云效需求任务，并支持在明确授权后写入云效 Projex。

## Skill path

- `skills/codeup-task/SKILL.md`

## Dependency requirements

- 仅整理需求任务草稿时无任何外部依赖。
- 若需要直接创建或更新云效工作项：
  1. 本机需已安装并认证 `aliyun devops` CLI 或可用的云效连接器；
  2. 目标项目链接/ID、视图 ID 及默认负责人需在对话中指定，或在本地未入库规则（如 `AGENTS.local.md`）/ 个人配置中维护。
