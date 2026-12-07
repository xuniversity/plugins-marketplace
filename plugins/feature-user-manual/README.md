# feature-user-manual

独立技能插件，包含 `feature-user-manual` 单个 skill 及可复用的 Word（`.docx`）渲染引擎，用于在完成功能开发或上线后，端到端产出图文并茂的用户操作手册与培训指南。

## Skill path

- `skills/feature-user-manual/SKILL.md`
- `skills/feature-user-manual/references/`（手册结构规范、实景截图与脱敏指南、Word JSON 规格说明）
- `skills/feature-user-manual/scripts/render_manual_docx.py`（配置驱动的出版级 `.docx` 生成脚本）
- `skills/feature-user-manual/scripts/sample-manual-spec.json`（脱敏可运行示例配置）

## Dependency requirements

- 仅生成 Markdown 图文预览稿时无额外 Python 依赖。
- 使用内置脚本导出出版级 `.docx` 需要本机 Python 3 及依赖库：
  ```bash
  pip install python-docx Pillow
  ```
- 交付前执行 PDF 转图视觉验收建议本机安装 LibreOffice（`soffice`）与 Poppler（`pdftoppm`）。
