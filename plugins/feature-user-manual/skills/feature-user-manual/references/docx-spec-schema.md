# `render_manual_docx.py` JSON 规格说明

`scripts/render_manual_docx.py` 通过一份 UTF-8 编码的 JSON 文件驱动生成出版级 Word（`.docx`）操作手册。

## 一、CLI 调用方式

```bash
python3 -B <skill-dir>/scripts/render_manual_docx.py \
  --spec manual-spec.json \
  --output /path/to/输出手册.docx \
  [--assets-dir /path/to/screenshots] \
  [--theme blue|green|purple|slate] \
  [--primary-hex "#1E5631"]
```

- `--assets-dir`：截图基准目录；若省略，图片相对路径按 `--spec` 文件所在目录解析。
- `--theme`：覆盖 JSON 中的 `theme.preset`（默认 `blue`）。
- `--primary-hex`：覆盖主色调（`#RRGGBB`），自动派生协调的中色、浅底色与隔行淡底纹。

---

## 二、顶层字段结构

```json
{
  "header_title": "页眉右上角显示的文档标题",
  "font_cn": "PingFang SC",
  "font_en": "Calibri",
  "theme": {
    "preset": "blue",
    "primary_hex": "#1D4ED8"
  },
  "cover": {
    "banner": "所属平台 · 业务系统名称",
    "title": "「XX 功能模块」\n系统使用手册",
    "subtitle": "管理员操作指南  |  用户操作指南（PC 端 + 移动端 H5）",
    "meta": [
      ["适用平台", "平台名称（访问入口）"],
      ["功能入口", "左侧导航栏 → 功能分组"],
      ["适用对象", "系统管理员、业务负责人、全体用户"],
      ["文档版本", "V1.0（2026 年 12 月）"],
      ["截图说明", "如采用演示数据或脱敏界面，在此说明"]
    ],
    "toc_title": "手册导览",
    "toc": [
      "一、系统入口与角色分工",
      "二、管理员首次启用指南"
    ]
  },
  "sections": [
    {
      "title": "一、系统入口与角色分工",
      "page_break_before": false,
      "blocks": []
    }
  ]
}
```

### 内置主题预设（`theme.preset`）
| 预设名 | 风格定位 | 主色 |
| --- | --- | --- |
| `blue`（默认） | 现代中后台 / 通用管理平台商务蓝 | `#1D4ED8` |
| `green` | 高校学术深绿 / 清爽政务风 | `#1E5631` |
| `purple` | 典雅紫主题 | `#6B21A8` |
| `slate` | 沉稳中性青灰 | `#1E293B` |

---

## 三、支持的 `blocks` 类型

所有 `paragraph`、`bullets`、`steps`、`callout`、`faq` 文本均支持使用 `**关键词**` 内联标记自动加粗。

### 1. 二级 / 三级标题（`h2` / `h3`）
```json
{ "type": "h2", "text": "1.1 菜单入口位置" }
{ "type": "h3", "text": "批量导入校验规则" }
```

### 2. 正文段落（`paragraph`）
```json
{
  "type": "paragraph",
  "text": "登录系统后，展开左侧导航栏中的 **「业务管理」**，按角色展示对应菜单。"
}
```

### 3. 无序列表 / 有序步骤（`bullets` / `steps`）
每条可以是纯字符串，或带 `lead`（加粗前导）与 `text` 的对象：
```json
{
  "type": "steps",
  "items": [
    { "lead": "进入设置页：", "text": "打开「系统配置 → 基础参数」。" },
    { "lead": "保存生效：", "text": "点击右上角 **「保存」**，系统自动重算结果。" }
  ]
}
```
`bullets` 结构完全相同，前缀自动渲染为 `•  `；`steps` 自动编号为 `1. `、`2. `……。

### 4. 提示框（`callout`）
`kind` 支持 `info`（主题色）、`warn`（琥珀警示）、`tip`（提示蓝）：
```json
{
  "type": "callout",
  "kind": "warn",
  "title": "首次启用权限提示",
  "body": "新角色默认不自动绑定人员，请前往「组织管理 → 角色管理」完成授权后重新登录。"
}
```

### 5. 结构化表格（`table`）
- 自动启用主题色表头、跨页重复表头（`w:tblHeader`）、防单行跨页截断（`w:cantSplit`）及隔行淡底纹。
- `col_widths` 可传厘米数值或任意正数权重比例，脚本会自动等比缩放到 A4 正文可用宽度（`16.6 cm`）。
- `bold_cols`（可选数组，如 `[0]` 或 `[1]`）指定加粗列索引。
```json
{
  "type": "table",
  "headers": ["端形态", "菜单名称", "功能定位", "默认角色"],
  "col_widths": [3.2, 3.0, 6.8, 3.6],
  "bold_cols": [1],
  "rows": [
    ["管理端（PC）", "活动管理", "发布、编辑、取消与签到管理", "业务管理员"]
  ]
}
```

### 6. 高 DPI 业务闭环流程图（`workflow_diagram`）
脚本自动用 Pillow 绘制圆角卡片与箭头，1–4 步自动单行排列，5–8 步自动优雅折为两行并绘制直角折线连接箭头：
- `tone` 可选 `primary`（主题色，默认）、`blue`（运营蓝）、`amber`（归档琥珀）。
```json
{
  "type": "workflow_diagram",
  "title": "端到端业务闭环流程",
  "caption": "图 1-2 全流程业务闭环示意图",
  "width_cm": 16.0,
  "steps": [
    { "num": "01", "title": "初始化配置", "subtitle": "新建周期与规则", "tone": "primary" },
    { "num": "02", "title": "维护名单", "subtitle": "同步或批量导入", "tone": "primary" },
    { "num": "03", "title": "发布任务", "subtitle": "圈选对象并通知", "tone": "blue" },
    { "num": "04", "title": "用户办理", "subtitle": "PC / H5 提交签到", "tone": "blue" },
    { "num": "05", "title": "统计归档", "subtitle": "看板核查与导出", "tone": "amber" }
  ]
}
```

### 7. 单张 PC 截图（`figure`）
自动按 `max_width_px`（默认 `1800`）高质量缩放并加 `2px` 淡灰边框，通过 `keep_with_next` 绑定下方斜体图注：
```json
{
  "type": "figure",
  "path": "01-sidebar-entries.png",
  "caption": "图 1-1 左侧导航栏模块入口示意图",
  "width_cm": 15.8,
  "border": true
}
```

### 8. 移动端 H5 多图并排（`mobile_pair`）
支持 2 张或 3 张手机端截图无边框居中并排排版及各自图注：
```json
{
  "type": "mobile_pair",
  "items": [
    { "path": "12-mobile-home.png", "caption": "图 4-4 移动端 H5 → 首页" },
    { "path": "13-mobile-detail.png", "caption": "图 4-5 移动端 H5 → 进度与详情" }
  ]
}
```

### 9. 常见问题列表（`faq`）
```json
{
  "type": "faq",
  "items": [
    {
      "q": "Q1：为什么登录后看不到管理端菜单？",
      "a": "菜单按账号角色权限动态展示，请联系系统管理员在「角色管理」中授予对应角色后重新登录。"
    }
  ]
}
```
