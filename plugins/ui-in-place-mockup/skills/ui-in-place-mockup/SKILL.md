---
name: ui-in-place-mockup
description: >-
  Perform high-fidelity in-place UI design mockup refinements based on an existing
  system screenshot (optionally combined with a big-tech reference screenshot) while
  strictly following the project's frontend design tokens (colors, spacing, border
  radius, typography, borders, and component style). Trigger whenever the user asks
  to fine-tune, refine, or generate UI mockup images based on an existing page
  screenshot ("基于已有页面微调设计稿", "参考大厂图出我们系统的设计稿",
  "局部改图", "按前端规范出UI图").
---

# 原图高还原度 UI 局部微调工作流（极速默认版）

本技能用于在**高度保留现有系统视觉架构**的前提下，快速输出遵循前端规范的 UI 局部微调设计稿。默认走**极速单次出图模式（目标 45~60 秒）**，让用户先看到图再按需微调，**不在后台耗费十几分钟做自动返工或脚本修图**。

---

## 核心默认流程（极速出图模式）

### 步骤 1：极速底图准备（仅在有浏览器壳时单次裁剪）
* 若用户截图不含浏览器地址栏、书签栏或测试横幅，**直接使用原图，不做任何预处理**。
* 若顶部带有浏览器外壳，仅执行 **1 次** Python（PIL）命令精准裁掉浏览器外壳，保存为 `base_original_ui.png`；**禁止额外跑多轮像素采样或颜色分析脚本**。

---

### 步骤 2：直读内置规范摘要（默认禁止全库扫描）
* **默认直接读取 [references/frontend-design-spec.md](./references/frontend-design-spec.md)**（已同步 Kepler 官方 Token：4pt 间距、4/6/8/12px 圆角、32px 控件高度、四级字重、1px 扁平边框、无多余统计卡/副标题等）。
* **严禁**在普通出图任务中再去检索或阅读 `kepler-web` 的 Vue 业务源码和多份长文档。
* 仅当用户明确要求“同步最新仓库规范”或明确针对非 Kepler 新项目时，才扫描当前工作区配置文件（如 `tailwind.config.*`、CSS 变量文件或 `.agents/ui-design-spec.md`）。

---

### 步骤 3：单次调用 `image-generator` 直接出稿
1. 读取 [references/prompt-template.md](./references/prompt-template.md)，根据素材选择模板：
   - **模式 A（单图微调）**：仅传入纯净底图 `ImagePaths: [base_image]`。
   - **模式 B（双图大厂参考融合）**：传入 `ImagePaths: [base_image, ref_image]`，严格声明 Image 1 保留 85%~90% 结构与品牌色系，Image 2 仅提取局部布局逻辑并翻译为我方前端规范。
2. 调用 `image-generator` 子代理时，**必须在提示词顶部附上单次出图硬限制**：要求其**只调用 `generate_image` 生成 1 次即立刻返回保存路径，禁止在内部自行多次重试/重刷**。
3. 收到图片路径后，**直接展示/交付图片链接给用户看效果，立即结束当前轮次**（默认不做自动验收、不自动返工）。

---

## 严禁事项（防耗时失控红线）
* **严禁**为了修补扩散模型的小字模糊或行距偏差，而编写 Python/PIL 坐标扫描、图像拼接或系统字体重绘脚本。
* **严禁**在用户未开口的情况下自动触发第 2 轮重绘或撰写长篇自检报告。

---

## 可选环节：轻量验收（仅在用户明确要求时执行）
仅当用户显式提出“帮我验收一下 / 检查规范”时，才执行一次**轻量目视 3 点快查（总耗时 ≤ 15 秒）**：
1. **调用 1 次 `read_file`** 查看生成图，只快速核查 3 项：
   - 外框/菜单/页签与原图主色是否还原；
   - 目标局部改法是否符合用户诉求；
   - 是否踩中明显规范红线（如多余统计卡、重阴影、副标题）。
2. 向用户输出 **3~4 行简短清单**（通过项 + 发现的小瑕疵），由用户拍板是否要改，**绝不擅自自动返工**。
