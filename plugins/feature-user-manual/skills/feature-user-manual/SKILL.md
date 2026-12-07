---
name: feature-user-manual
description: >-
  Generate polished, screenshot-rich user operation manuals and training guides
  after building or shipping a feature or module. Verifies real menus, roles,
  business rules, and FAQs directly from source code and live UI, captures and
  redacts PC/H5 screenshots, delivers a Markdown preview first (or directly
  renders a publication-grade Word .docx with auto-drawn workflow diagrams via
  the bundled script), and runs PDF-to-image layout inspection before delivery.
  Do NOT use for formal external commercial/bidding/acceptance governance
  documents (use university-formal-doc instead) or pure internal API/architecture
  docs.
---

# 功能操作手册与培训指南生成规范（feature-user-manual）

每完成一个新功能、业务模块或系统版本后，用于端到端编制**图文并茂、与线上界面 100% 对齐、可直接面向业务管理员与终端用户分发**的操作手册与培训指南。

## 一、定位与技能协同

- **本技能职责**：把控功能手册的**源码规则核对、分角色信息架构、实景截图采集与隐私脱敏、Markdown 预览稿编写、出版级 Word（`.docx`）一键渲染与逐页排版视觉验收**。
- **与 `university-formal-doc` 的边界**：
  - 本技能聚焦**产品/功能使用手册、操作指南与培训手册**（图文并茂、现代版式、含实景截图与业务闭环流程图）；
  - 面向客户的正式公文、延期/情况说明、立项申报、报价明细、验收/回归测试报告与招采技术规格，交由 `university-formal-doc` 处理。
- **浏览器截图协同**：优先按当前环境约定的浏览器自动化通道（如内置浏览器子代理、项目浏览器验证技能或 Playwright）执行**只读采集**，严禁在生产环境写入脏数据。
- **云端归档**：若用户指定同步到云盘或飞书，可在本地成稿验收通过后再按需联动对应工具。

## 二、五条硬红线（强制遵守）

1. **源码与界面双核对，零凭空编造**
   - 动笔前必须对照前端路由/菜单/按钮文案、后端角色权限/状态枚举/校验规则与产品规格（若有），确保手册中的菜单路径、按钮名称、前置条件、字段限制、状态判定口径与真实系统一字不差。
   - 严禁把内部微服务名、数据库表名、代码字段/英文状态枚举或研发黑话写进操作手册。

2. **生产零污染与隐私彻底脱敏**
   - 面向生产环境采集截图时**全程只读**，严禁新建测试数据、触发真实通知或改动业务配置。
   - 截图中的真实账号头像、姓名、工号/学号、手机号、组织敏感信息及斜向账号水印必须无痕遮盖，或采用**双轨策略**（生产真实入口图 + 同版本脱敏演示/测试环境操作图，并在手册“截图说明”中坦诚注明）。

3. **截图逐张目视验收，拒绝残图错图**
   - 所有采集到的截图落盘后必须**逐张读取目视检查**：确认无浏览器地址栏/书签栏、无报错弹窗/空白加载态、无文字截断、脱敏彻底，且确认拍到了目标业务页面本身（例如移动端 H5 须拍到真实业务界面，而非入口目录页）。
   - PC 截图建议统一 `1440×900` 视口，移动端 H5 建议统一 `430×900` 视口。

4. **按角色分章，讲人话且可落地**
   - 围绕「入口与角色分工 → 管理员首次启用 → 管理员日常运营 → 终端用户操作（PC + 移动端）→ 常见问题 FAQ」组织内容（按功能实际复杂度裁剪无关章节，不硬凑）。
   - FAQ 必须提炼自真实权限前置、状态锁定、多场景统计口径与时间窗口约束，不写空洞凑数问答。

5. **双阶段交付与排版视觉验收闭环**
   - **默认两阶段交付**：先输出图文完整的 Markdown 预览稿（存放在会话产物目录或用户指定目录，不污染业务代码仓库）供用户快速审阅内容与截图；用户确认后再一键渲染出版级 Word（`.docx`）。若用户一开始就明确要求直接导出 `.docx`，则一步出稿。
   - **Word 必经渲染抽查**：运行内置脚本生成 `.docx` 后，必须通过 `soffice --headless --convert-to pdf` 与 `pdftoppm -png -r 150` 转出页面图片并实际抽查（重点核查**第 1 页封面与手册导览是否单页完整无孤页**、跨页表格表头是否重复、图片是否清晰无截断、中文字体有无乱码），发现版式瑕疵立即微调重出并复查后再交付。

## 三、标准六步工作流

### 第 1 步：范围摸底
确认 5 项输入（已有明确上下文则不反复追问）：
- 目标功能/模块名称与对应代码仓库；
- 面向的角色（管理员、一线业务员/教师、终端用户/学生等）及端形态（PC / 移动端 H5）；
- 可用的截图环境（本地、测试环境、演示环境或生产只读入口）；
- 期望交付格式（默认先 Markdown 预览再导出 `.docx`，或直接导出 `.docx`）与输出路径；
- 是否需要特定品牌主题色（默认商务蓝，可选学术绿、典雅紫、沉稳青灰或指定十六进制主色）。

### 第 2 步：源码与规则核对
通读相关前端页面、菜单路由配置、权限角色定义、后端枚举/状态流转与表单校验逻辑，整理一份准确的事实清单：
- 全部入口菜单路径（`一级菜单 → 二级菜单 → 页签`）与默认授权角色；
- 端到端业务闭环步骤（3–8 步）；
- 首次启用前置条件（角色绑定、基础配置、数据初始化等）；
- 关键按钮、导入导出校验机制、状态页签判定口径与常见踩坑点。

### 第 3 步：实景截图规划、采集与逐张验收
按 [references/screenshot-capture-guide.md](./references/screenshot-capture-guide.md) 制定编号截图清单（`01-...png` 起），执行只读采集与隐私脱敏，并逐张读取核验画面质量与隐私边界。

### 第 4 步：编写 Markdown 图文预览稿
按 [references/manual-structure-guide.md](./references/manual-structure-guide.md) 撰写完整 Markdown 手册：
- 使用 Mermaid 绘制业务闭环流程图；
- PC 截图单图居中配图注，移动端 H5 成对图使用 carousel 或并排展示；
- 若用户未要求直接出 Word，交付预览稿并询问是否需要微调内容或直接导出 `.docx`。

### 第 5 步：结构化 Spec 与一键渲染 Word（`.docx`）
按 [references/docx-spec-schema.md](./references/docx-spec-schema.md) 将手册内容整理为 JSON 规格文件，调用内置通用渲染脚本生成出版级 Word 文档（命令中的 `<skill-dir>` 替换为本技能实际目录）：

```bash
python3 -B <skill-dir>/scripts/render_manual_docx.py \
  --spec /tmp/manual-work/manual-spec.json \
  --assets-dir /path/to/manual-screenshots \
  --output "/path/to/目标目录/XX功能使用手册.docx" \
  --theme blue
```

内置脚本会自动完成：封面横幅与元数据卡片、紧凑型手册导览、高 DPI 业务闭环流程图绘制（替代 Word 不原生支持的 Mermaid）、三色 Callout 提示框、跨页自动重复表头的斑马纹表格、截图自动缩放描边、移动端 H5 双图并排排版及正文页眉页码。

### 第 6 步：PDF 视觉验收与交付收口
1. 将生成的 `.docx` 转为临时 PDF 和 PNG 预览图（放在 `/tmp/`，验收后删除），并顺手用 `pdffonts` 核查 PDF 实际嵌入字体无异常书法/艺术字体回退：
   ```bash
   soffice --headless --convert-to pdf --outdir /tmp/manual-preview "/path/to/目标.docx"
   pdffonts /tmp/manual-preview/*.pdf
   pdftoppm -png -r 150 /tmp/manual-preview/*.pdf /tmp/manual-preview/page
   ```
2. 逐页或重点抽查（**必查第 1 页封面、第 2 页起首、流程图页、跨页表格页、移动端双图页与末页**）：
   - 封面底部的「手册导览」若被挤到第 2 页形成孤页，精简元数据或导览行数后重新生成并复查；
   - 确认图注不与图片分离、表格行不跨页劈断、无中文方框乱码。
3. 清理 `/tmp/manual-preview` 等临时产物，向用户交付最终路径并简要汇报截图脱敏情况与视觉验收结果（不提交临时截图或预览产物到业务代码仓库）。

## 四、参考资料与内置工具索引

- **手册结构与措辞规范**：[references/manual-structure-guide.md](./references/manual-structure-guide.md)
- **截图规划、双轨采集与脱敏验收**：[references/screenshot-capture-guide.md](./references/screenshot-capture-guide.md)
- **Word JSON 规格文档**：[references/docx-spec-schema.md](./references/docx-spec-schema.md)
- **通用 Word 渲染引擎**：[scripts/render_manual_docx.py](./scripts/render_manual_docx.py)
- **可运行脱敏示例 JSON**：[scripts/sample-manual-spec.json](./scripts/sample-manual-spec.json)
