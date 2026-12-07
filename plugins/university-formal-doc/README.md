# university-formal-doc

独立技能插件，包含 `university-formal-doc` 单个 skill，用于高校对外正式文书的起草、改写、审校与交付前核验。

## Skill path

- `skills/university-formal-doc/SKILL.md`
- `skills/university-formal-doc/references/`（措辞雷区对照、版式规范与 Word 交付流、分文书实战手册、交付前 12 项红线检查清单）

## Dependency requirements

- 纯文本起草、改写与审校无额外依赖。
- 若涉及 `.docx` 模板克隆、OOXML 结构校验（`validate.py`）与 PDF/图片视觉抽查，建议环境同时启用 `docx` 技能及 LibreOffice / `pdftoppm`。
