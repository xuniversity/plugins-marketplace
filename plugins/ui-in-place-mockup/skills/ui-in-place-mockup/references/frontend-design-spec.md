# Kepler / StudentONE 前端视觉与 UI 设计规范（权威同步版）

> **权威规范来源（Source of Truth）**：已从 `kepler-web` 仓库（Vben + Ant Design Vue + Tailwind CSS v4）同步以下设计文档与运行时 Token 文件：
> - `kepler-web/.impeccable.md`
> - `kepler-web/docs/design-system/design-tokens.yaml` (`v2026-08-02`)
> - `kepler-web/docs/design-system/ai-ui-rules.md`
> - `kepler-web/docs/design-system/design-principles.md`
> - `kepler-web/docs/design-system/component-recipes.md`
> - `kepler-web/docs/design-system/runtime-token-map.md`
> - `kepler-web/docs/standards/表格页布局与头部数据展示规范.md`
> - `kepler-web/docs/standards/普通业务状态标签展示规范.md`
> - `kepler-web/internal/tailwind-config/src/theme.css`
> - `kepler-web/packages/@core/base/design/src/design-tokens/default.css`

---

## 1. 产品定位、技术栈与整体气质
* **技术底座**：`kepler-web`（Vue 3 + Vben Admin + Ant Design Vue + Tailwind CSS v4）。
* **整体视觉气质**：高校学工业务中枢——**专业、清爽、可信、紧凑**；浅色中后台表面为主，靠清晰的信息层级、稳定的 4pt 间距节奏和 1px 细边框分层，不做展示型样板页或营销化装饰。
* **核心体验模式**：
  * `System Mode`（列表/配置/台账）：可读性与信息密度优先 → 筛选/表格/操作效率 → 结构稳定与组件一致性。
  * `Workflow Mode`（申请/审批/处置）：强化当前状态、节点处理人、主动作后果与恢复路径。
  * `Mobile Mode`（`MobileKit` H5）：44px 触控热区、底部安全区，不把桌面端等比例缩小充数。

---

## 2. 4pt 间距体系（Spacing Scale）
基于 `--spacing: 0.25rem`（`4px` 基准）派生全球语义变量：
* `--spacing-xxs`：**`4px`**（图标间距、行内紧凑间隔）
* `--spacing-xs`：**`8px`**（页面级默认单层外间距 `m-2` / `p-2`、快捷筛选按钮项间距；**严禁外层 `p-2` 与非 `embedded` `TableLayout` 叠成 `16px`**）
* `--spacing-sm`：**`12px`**（控件组间距、标题内边距、快捷筛选按钮水平内边距、提示横幅与工具栏间距）
* `--spacing-md`：**`16px`**（标准内容间距、移动端卡片内边距）
* `--spacing-lg`：**`20px`**（网格行距、中等区块间距）
* `--spacing-xl`：**`24px`**（抽屉主体内边距）
* `--spacing-section`：**`32px`**（默认详情分节间距）

---

## 3. 圆角体系（Border Radius）
基于运行时 `--radius: 0.5rem`（`8px`）统一派生，**禁止使用私有固定 px 圆角体系**：
* `--radius-sm`：**`4px`**（紧凑标签、侧边栏菜单项 `--navigation-item-radius`、内部微元素）
* `--radius-md`：**`6px`**（输入框、常规按钮、筛选芯片、下拉框、`FlowStatusTag`、紧凑面板）
* `--radius-lg`：**`8px`**（共享卡片、Popover 浮层）
* `--radius-xl`：**`12px`**（页面级表面、重点面板、MobileKit 卡片）
* `pill`：**`999px`**（**仅用于真实胶囊、圆点、头像与开关**；不得把圆角方形业务标签擅自改为全椭圆胶囊）
* **通用单行导航页签**：`--navigation-tab-radius: 0px`、`--navigation-tab-inset: 0px`、`--navigation-tab-gap: 0px`（贴顶矩形页签 + 单条细竖线分隔，`2px` `--navigation-accent` 顶线，选中页签白底 `--background`，未选中 `--muted`）。

---

## 4. 控件高度、布局尺寸与边框
* **边框厚度**：`--border-width: 1px`（全局共享 1px 细边框 `--border: hsl(240 5.9% 90%)`、输入框边框 `--input`）。
* **标准控件高度**：
  * `--control-height-sm`：**`24px`**（紧凑桌面标签与微控件）
  * `--control-height-md`：**`32px`**（**桌面端核心基准高度**：标题行操作按钮、搜索框、快捷筛选按钮 `QuickFilterGroup`、方形 `RefreshButton` `32×32px` 配 `16px` 图标）
  * `--control-height-lg`：**`40px`**（大号交互控件、桌面侧边栏菜单行高 `--navigation-menu-height: 40px`）
  * `--control-height-touch`：**`44px`**（移动端最小无障碍触控热区）
* **壳层关键尺寸**：
  * 通用单行导航顶栏高度 `header.unifiedHeight`：**`48px`**；
  * 审核工作台（`AuditLayout`）左侧待审队列宽度 `--audit-queue-width`：**`296px` (`18.5rem`)**。

---

## 5. 色彩与多校主题边界（Color Tokens）
* **运行时品牌主色 `--primary`（多校主题自适应）**：
  * 代码默认“经典蓝” `#0061AE`（可选“仁心蓝” `#004098`、薄荷绿 `#B5D2BE`、梅子紫 `#7A2687` 等各校定制主题色）。
  * **出微调稿铁律**：必须严格沿用**原图底图当前展现的运行时 `--primary` 及其派生浅底**（如侧栏选中底 `--navigation-active-background` 为 `8% primary` 混色、快捷筛选选中态采用低透明度语义边框与浅底），禁止跨色系换色！
* **独立于学校主色的固定锚点**：
  * 表格主键/学生姓名链接 `--link`：`hsl(217 82% 43%)`（标准导航蓝，hover 加下划线）；
  * AI 能力标识 `--ai-accent`：`hsl(245 82% 62%)`（紫罗兰微标，用于 `AiWatermark`、`✨ AI摘要`）；
  * 页面主背景 `--background`：`#FFFFFF`（`0 0% 100%`）；壳层/分组浅灰底 `--background-deep`：`hsl(216 20.11% 95.47%)`；静音控件底 `--muted`：`hsl(240 4.8% 95.9%)`；
  * 主文字 `--foreground`：`hsl(210 6% 21%)`；次文字/元信息 `--muted-foreground`：`hsl(240 3.8% 46.1%)`。
* **状态色语义边界**：
  * `success`（`hsl(144 57% 58%)`）：已通过、已完成、已启用；
  * `warning`（`hsl(42 84% 61%)`）：待处理、待审核、临期、关注；
  * `destructive`（`hsl(359.33 100% 65.1%)`）：已驳回、失败、异常、危险操作；
  * **中性退出/终态**：关闭、取消（`CANCEL` / `CANCELLED`）、草稿、停用必须用中性灰（`idle` / `muted`），不得误标为红色告警；`--info` 仅作低强调信息表面，不作蓝色状态文字。

---

## 6. 四级字重与字体层级（严禁越界）
* **字体栈**：`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif`（系统中文无衬线 PingFang SC / Microsoft YaHei）。
* **仅允许四级字重**（**禁止 `100–300 / font-light` 和 `800–900 / font-extrabold / font-black`**）：
  * `400` (`font-normal`)：正文、描述、表格单元格数据；
  * `500` (`font-medium`)：按钮、表单标签、快捷筛选、导航菜单、紧凑数字计数（配 `tabular-nums` 等宽数字）；
  * `600` (`font-semibold`)：分节标题、表格列头、筛选分组标题、紧凑嵌入标题；
  * `700` (`font-bold`)：页面主标题、关键总数。
* **字号尺度**：
  * 页面/主列表标题：**`20px–24px / 700`**（紧凑嵌入标题 `18px / 600`）；
  * 分节标题：**`15px / 600`**（表单与详情一级分组左侧带主题色短竖线）；
  * 正文与交互控件：**`14px–16px`**（桌面端常规按钮/筛选为 `14px`）；
  * 元信息、计数角标与时间戳：**`12px–13px`**（计数角标 `12px / 500` + `tabular-nums`）。

---

## 7. 表格页与筛选区专属硬规则（`TableLayout` & `QuickFilterGroup`）
在微调列表页、台账页（如「学生一张表」）时，必须遵守以下规范：
1. **结构顺序固定**：`标题与主操作` → `搜索与快捷筛选` → `表格内容` → `分页`。
2. **标题行极简原则**：标题默认只展示标题本身，**不自动补充副标题、口号或重复解释文案**；首屏最多保留 1 条页面级提示横幅。
3. **非必要不新增统计卡**：总数应由“全部”快捷筛选和分页承载，可筛选数量统一进入快捷筛选 `QuickFilterGroup` 的 `count` 徽标（`20px` 最小方形占位、`12px / 500`、`tabular-nums`）。仅当指标直接影响决策且无法由快捷筛选/表格列承载时才允许保留统计卡。
4. **标题操作与筛选区分工严格**：
   * 新增、导入导出、批量处理等业务操作统一放在**标题行右侧**（`32px` 高、可选 `16px` 前置固定图标、主操作位于最右），**绝不下移到筛选行**；
   * 筛选行只放搜索框、展开筛选、`QuickFilterGroup` 与右侧 `32×32px` 方形 `RefreshButton`。
5. **多组快捷筛选 `QuickFilterGroup` 视觉规范**：
   * 分组标题固定 **`80px` 宽右对齐**（`600` 字重），保证多行起点对齐；
   * 筛选按钮统一 **`32px` 高、`12px` 水平内边距、`8px` 项间距、`14px / 500`**；
   * 未选中项：正文色 + 中性 1px 边框 + 卡片白底；
   * 选中项：**使用低透明度语义边框与浅表面**（文字、数量与边框语义色一致），避免多组同时出现刺眼的实底重描边竞争；
   * VXE 筛选区与工具栏之间仅用 `1px` 语义细边框分隔，不用大块深色带或重阴影。
6. **状态标签组件边界**：
   * 普通业务状态列表默认使用 **`CustomTag`**（圆角矩形浅底 + `1px` 语义边框，**不用“彩色小圆点 + 文字”**）；
   * 流程状态使用 **`FlowStatusTag`**（`28px`/`26px` 高、`6px` 圆角、`1px` 边框）；
   * 关爱分级保留原版四色盾牌徽标 + 语义文字色；
   * 表格行内操作列紧凑对齐，使用纯文字 link button（如 `查看`），避免无意义大块留白。
7. **视觉克制禁区**：
   * 单层 `8px` 外间距 + 单层表面，**禁止卡片嵌套卡片**；
   * **禁止重阴影（box-shadow）、强渐变、玻璃拟态**；
   * **禁止给表格姓名列擅自加上大圆形首字母头像**；
   * **禁止生成浏览器外框、地址栏、测试横幅或斜向水印**。
