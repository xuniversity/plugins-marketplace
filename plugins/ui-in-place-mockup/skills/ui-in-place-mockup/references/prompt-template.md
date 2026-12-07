# 原图高还原 UI 微调 4 段式提示词模板

给 `image-generator` 发送指令时，**不要只给一句笼统描述**，必须按以下 **4 段式结构** 组织提示词，才能锁定底图结构、杜绝模型“自由发挥”。

---

## 4 段式结构拆解

1. **第 1 段 · `STRICT IN-PLACE EDIT`（底图模式锁定）**：明确告知模型这是一次基于原截图的原位局部编辑，而非整页重设计，且只输出纯界面（无浏览器壳、无水印）。
2. **第 2 段 · `IMMUTABLE ANCHORS`（绝对保留清单）**：逐一列举绝对不能动的区域（侧边栏名称、顶栏、多页签、页面标题与右侧按钮、原有表格列与代表性行样式）。
3. **第 3 段 · `FRONTEND DESIGN TOKENS`（前端规范硬注入）**：填入当前系统的色值、圆角 px、控件高度 px、间距密度、扁平 1px 描边策略及“禁止事项”。
4. **第 4 段 · `SURGICAL LOCAL DIFF`（精确边界的局部修改说明）**：明确限定“**仅在 XX 行与 YY 行之间修改**”，用中文写明新控件的排布、文字标签与交互状态，并顺带说明需清理的小噪音（如去掉突兀亮黄表头底色）。

---

## 模板 A：单图高还原局部微调（现有页面截图 → 局部改图）

调用 `image-generator` / `generate_image` 时：仅传入 `ImagePaths: ["<纯净原图路径>"]`，且必须在指令顶部附带极速硬约束。

```text
SPEED RULE: Call generate_image ONCE only and return the saved file path immediately. Do NOT regenerate or run multi-attempt self-retries unless the tool throws an error.

Perform a STRICT IN-PLACE UI SCREENSHOT EDIT on the provided base screenshot (`<base_image_path>`).

### 1. STRICT IN-PLACE EDIT MODE
- Edit the provided screenshot directly in-place. DO NOT redesign the whole page or redraw the layout from scratch.
- Keep it as a pure full-bleed web UI screenshot (no browser frame, no diagonal watermarks).

### 2. IMMUTABLE ANCHORS (MUST PRESERVE FAITHFULLY)
- **Left Sidebar**: Preserve the exact brand logo, menu hierarchy, icons, wording, and active pale-purple highlight (`学生一张表`).
- **Top Bar & Multi-Tab Strip**: Keep the exact breadcrumb bar, right utility icons/avatar, and the exact multi-tab strip unchanged.
- **Page Header & Primary Actions**: Keep the exact sub-tabs (`本科生 / 研究生`), page title, and right-side primary/secondary buttons intact.
- **Main Data Area Style**: Preserve the original table columns, compact row spacing, blue link styling, semantic badges, and action links.

### 3. FRONTEND DESIGN TOKENS (KEPLER / STUDENTONE HARD CONSTRAINTS)
- **Palette & Runtime Theme Fidelity**: Preserve the exact runtime `--primary` hue shown in `<base_image_path>` (e.g., plum purple `#7A2687` or classic blue `#0061AE`) and its soft low-opacity active tint (`8% primary` mix); keep `--link` blue (`hsl(217 82% 43%)`) for student name links, `--ai-accent` violet for AI badges, `#FFFFFF` card/table surfaces, `#F7F8FA` / `hsl(216 20% 95%)` deep surfaces, and `1px solid #E5E7EB` hairline borders.
- **Border Radius (`--radius: 8px` scale)**: `4px` (`--radius-sm`) for compact micro-tags and sidebar active items; `6px` (`--radius-md`) for inputs, buttons, filter chips, and `FlowStatusTag`; `8px` (`--radius-lg`) for containers; `0px` upper corners for top navigation tabs. Do NOT turn rectangular tags into `999px` oversized pills.
- **Spacing & Density (4pt scale)**: Strict `4px / 8px / 12px / 16px / 24px` spacing rhythm. Standard desktop controls, action buttons, `QuickFilterGroup` filter chips, and square `RefreshButton` are **`32px` tall** (`--control-height-md`) with `8px` horizontal gap, `12px` horizontal padding inside filter buttons, and `80px` right-aligned group labels when showing multi-row `QuickFilterGroup`. Keep single-layer `8px` outer padding (no nested double cards).
- **Typography**: System sans-serif (`PingFang SC`), strictly 4 weights (`400` body/cells, `500` buttons/chips/counts with `tabular-nums`, `600` section/table headers/filter group labels, `700` page title).
- **Kepler Never Do**: Do NOT add unnecessary KPI summary stat cards (put filterable counts inside `QuickFilterGroup` `count` badges instead), do NOT add page subtitles/taglines, do NOT move business actions (`导入/导出/新增`) down into the filter row, do NOT use colored dot indicators instead of `CustomTag` rounded rectangles, do NOT add heavy drop shadows or gradients, and do NOT add circular letter avatars to table rows.

### 4. SURGICAL LOCAL DIFF (ONLY EDIT THIS SPECIFIC REGION)
- **Global Cleanup**: Remove diagonal gray watermarks and replace any jarring bright highlight on table headers (e.g., yellow `关爱分级` background) with uniform `#F7F8FA`.
- **Local Modification (Strictly between `<上方锚点行>` and `<下方锚点行>`)**:
  - <在这里精确描述第1处局部修改，例如：将原本占4行的筛选区收拢为1行32px高紧凑工具栏 + 1行已选条件胶囊，列出具体中文按钮文案...>
  - <在这里精确描述第2处局部修改，例如：在表头正下方加入可折叠分组标题行，标注具体的徽章与人数文案...>

Ensure every Simplified Chinese label is crisp, accurate, and matches the base UI's exact rendering style.
```

---

## 模板 B：双图大厂参考融合（Image 1 原系统图 + Image 2 大厂参考图）

调用 `image-generator` / `generate_image` 时：传入 `ImagePaths: ["<纯净原图路径>", "<大厂参考图路径>"]`，必须在指令顶部附带极速硬约束，并严格区分两张图的职责，防止原图被大厂图“带跑偏”。

```text
SPEED RULE: Call generate_image ONCE only and return the saved file path immediately. Do NOT regenerate or run multi-attempt self-retries unless the tool throws an error.

Perform a STRICT IN-PLACE UI SCREENSHOT EDIT combining two reference images with strictly separated roles:
- **Image 1 (`<base_image_path>`) = BASE UI CANVAS (85%–90% PRESERVED)**: This is our real production system. Keep its entire shell, sidebar, top bars, multi-tab strip, color system, typography, and non-target content virtually identical.
- **Image 2 (`<reference_image_path>`) = LOCAL PATTERN REFERENCE ONLY**: Extract ONLY the `<具体的局部交互/排布模式，例如：顶部紧凑分级筛选条的布局逻辑 / 左侧二级筛选树的组织方式>`. STRICTLY DO NOT copy Image 2's brand colors, dark/glass themes, heavy shadows, rounded corners, fonts, or outer navigation chrome.

### 1. IMMUTABLE ANCHORS FROM IMAGE 1
- Preserve Image 1's left navigation sidebar, top global bar, multi-tab strip, sub-tabs, page title row, primary action buttons, and existing table column/row visual style.

### 2. TRANSLATE INTO OUR KEPLER FRONTEND DESIGN TOKENS
- Re-skin the inspired pattern from Image 2 completely using OUR Kepler (`kepler-web`) frontend tokens:
  - Preserve Image 1's exact runtime `--primary` color and light tint, `--link` navigation blue for record links, `#FFFFFF` / `#F7F8FA` flat surfaces, and `1px solid #E5E7EB` hairline borders (zero heavy `box-shadow`, zero gradients).
  - Radius (`--radius: 8px` scale): `4px` compact tags / `6px` inputs, buttons, filter chips / `8px` containers (never oversized `999px` pills for normal tags).
  - Density (4pt scale): `32px` control & `QuickFilterGroup` chip height (`12px` horizontal padding, `8px` item gap, `80px` right-aligned group label, `12px / 500` `tabular-nums` count badge), single-layer `8px` page margin (no nested cards), no subtitles, no extra KPI stat cards unless strictly required, and keep business action buttons in the title row (never inside the filter row).

### 3. SURGICAL LOCAL DIFF ON IMAGE 1
- **Global Cleanup**: Clean watermarks and unify table header background to `#F7F8FA`.
- **Apply Adapted Pattern Between `<上方锚点>` and `<下方锚点>`**:
  - <具体描述如何把 Image 2 的局部布局逻辑映射到 Image 1 对应的业务中文标签与筛选字段上...>

Output a flat, crisp UI screenshot that clearly looks like our exact system upgraded with the borrowed local interaction pattern.
```
