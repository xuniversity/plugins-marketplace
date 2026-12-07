# ui-in-place-mockup

独立技能插件，包含 `ui-in-place-mockup` 单个 skill，用于在高度保留原系统界面结构的前提下，按前端设计 Token 快速生成局部 UI 微调设计稿。

## Skill path

- `skills/ui-in-place-mockup/SKILL.md`
- `skills/ui-in-place-mockup/references/frontend-design-spec.md`
- `skills/ui-in-place-mockup/references/prompt-template.md`

## Dependency requirements

- 需要在支持图像生成/编辑能力的环境中使用（如 Antigravity 内置 `image-generator` 子代理，或其他支持参考图局部编辑的图像生成工具）。
- 若截图顶部包含浏览器外壳且需自动裁剪，本机需可用 Python 3 与 `Pillow`（PIL）。
