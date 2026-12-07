---
name: university-formal-doc
description: >-
  Use this skill when drafting, rewriting, polishing, auditing, or formatting formal
  external documents for university clients (e.g., situation/delay explanations, project
  proposals, project summaries, budget quotations, acceptance functional or
  regression test reports, user notices/guides, and procurement/bidding specifications)
  to ensure appropriate tone, scope boundaries, strict template preservation, and
  pre-delivery verification. Do NOT use for internal engineering design specs, OpenSpec
  changes, or pure code documentation.
---

# 高校正式文书编写与交付规范（university-formal-doc）

面向高校客户（学工部、研工部、网信中心、招采与财务审计、评审专家及一线师生）编制、改写、审校并排版交付正式对外文书时启用本技能，沉淀高校项目沟通过程中的措辞分寸、口径边界、原版式复刻与验收闭环经验。

## 一、定位与技能协同

- **本技能职责**：把控高校对外文书的**受众立场、措辞红线、范围与成本边界、原模板沿用、逻辑时间线闭环及交付前机械核验**。
- **Word（`.docx`）底层操作**：涉及 `.docx` 解包、XML 克隆、OOXML 结构校验（`validate.py`）、LibreOffice 转 PDF 与 `pdftoppm` 转图抽查时，联动 `docx` 技能执行。
- **云端归档**：用户明确要求同步或归档时，按指定目标联动 `gdrive` 或 `lark-doc` 技能。

## 二、五大铁律（强制遵守）

1. **格式沿用优先，严禁自由发挥**
   - 只要存在原件、同事底稿或校方模板，必须直接基于原 `.docx` 克隆/修改，**100% 沿用**页面尺寸、页边距、字体、字号、缩进、行距、标题层级、表格配色、边框及落款结构。
   - 未经用户明确要求，严禁擅自添加页眉/页脚、副标题、标题底线、摘要高亮框、表格斑马纹或更换字体/主题色。
   - **绝不覆盖原底稿**：原文件保持不动，输出独立新文件（如追加 `（优化版）`、`（修正版）` 或采用正式规范标题）。

2. **三方体面与正向归因，绝不甩锅**
   - 正式归档与盖章材料需经业务部门、网信、招采、财务、审计多方审阅。严禁将延期、返工或卡点归咎于学校、业务老师或网信中心（避免“需求反复变更”“审核卡进度”等指责性表述）。
   - 严禁把本应由承建方前置把关的合同硬性失误或资质波折（如“首次机构资质未达招标文件要求”“未通过审核”“重新开展安全测试”）写入正式说明。
   - 统一使用**正向协作归因**（如“试运行期间围绕实际业务场景深入研讨、持续细化功能与体验，并同步推进联调与验收前置准备”），且前段定性必须与后段衔接自洽（写“完成主体功能开发”而非“已全部按期完成”）。

3. **对外边界清晰，牢牢控住成本**
   - **清除内部流转语**：彻底去除“批复”“已批复”“待补批”“老师口头同意”等内部审批用语，改用“经学校授权的现有校园数据”“当前已具备对接条件的数据源”“后续按需扩展”。
   - **聚焦主线不摊大饼**：简介与建设方案不得把所有周边子系统写进新建范围以免交付成本失控；周边模块明确定位为**“既有功能复用与轻量化衔接，不重复建设”**。
   - **能力边界声明**：涉及学生预警、画像或数据分析时，必须声明**“分析结果仅作工作线索参考，不替代学校现行困难认定、处分或学籍管理等既有制度”**。
   - **严格脱敏与内外分离**：对外正稿严禁出现接口密钥（`Applyid`/`Secretkey`/Token）、内网 IP/端口、数据库/测试账号、真实学生隐私及内部代码服务名/表名；内部复用率与毛利评估仅在对话中供用户内部把关，绝不写入对外文档。

4. **逻辑闭环与零穿帮**
   - **复测一一对应**：回归/复测报告必须按原报告用例编号 **1:1 逐条闭环**，覆盖附件全部“不通过 / 阻塞 / 待复测”项及正文遗留问题，禁止只写“按模块汇总”“用例表仍保留第一轮状态”或留存“暂不出具通过结论”等悬空表述。
   - **时间线零倒挂**：封面日期、修订记录、执行日期、落款日期及正文中引用的附件文件名日期必须前后顺畅一致（避免出现封面日期早于正文引用附件日期的穿帮）。
   - **算术与签章自洽**：用例总数/通过数/通过率、报价人月单价与含税总价、工期周数与人力匹配须严密一致；签章栏（承建单位、建设单位、测试单位及签字栏）齐全并独立落在末页且留白充足，公章/签章区不压正文。

5. **纯净交付与机械核验**
   - 正文与表格严禁残留 Markdown 标记（`**`、`` ` ``、`###`、`<br>`）或占位符（`待确认`、`TBD`、`XXX`）。
   - 仅当用户或系统表单明确给出字数上限时，须用脚本实测含标点总字数并按上限预留约 5%–10% 余量，避免因全角字符或换行计字差异导致截断；未规定字数上限时不强行截短。
   - 所有 `.docx` 交付前必须完成：**OOXML 结构校验 → 禁词/口径/算术扫描 → PDF 转图逐页视觉抽查**。

## 三、标准五步工作流

1. **摸底输入**：明确文书类型、核心受众（校方/网信/专家/师生）、是否有原底稿或模板、以及硬约束（字数上限、目标预算、工期、签章要求、归档位置）。
2. **对齐口径与边界**：先排查原稿硬伤（算术打架、时间线倒挂、甩锅措辞、范围失控、遗漏条目），若存在多种补救路径（如“仅重交复测报告兜底” vs “主报告+复测报告成套重交”）或关键参数未定，先与用户确认口径后再大改。
3. **起草与措辞审校**：按需读取 [措辞规范与雷区对照](./references/tone-and-wording.md) 与 [高频高校文书实战手册](./references/doc-type-playbooks.md) 组织内容。
4. **排版与 `.docx` 生成**：读取 [版式规范与 Word 交付流](./references/formatting-and-docx.md)，优先克隆原 `.docx` 样式并联动 `docx` 技能生成独立文件。
5. **交付前红线核验**：对照 [交付前 12 项红线检查清单](./references/pre-delivery-checklist.md) 执行脚本快检、OOXML 校验与 PDF 转图视觉抽查，确认无误后再交付。

## 四、参考资料索引

- **措辞、立场与脱敏**：遇到延期解释、外部沟通口径、书面语润色或脱敏把关时，读取 [references/tone-and-wording.md](./references/tone-and-wording.md)。
- **格式复刻与 Word 生成**：需要解析原模板样式、无模板从零排版或执行 OOXML/视觉核验时，读取 [references/formatting-and-docx.md](./references/formatting-and-docx.md)。
- **分文书类型写法**：编写情况说明、立项方案/项目简介/报价、测试/复测报告、师生通知指南或采购文件时，读取 [references/doc-type-playbooks.md](./references/doc-type-playbooks.md)。
- **终审清单与快检脚本**：每次交付文书前，读取 [references/pre-delivery-checklist.md](./references/pre-delivery-checklist.md) 逐项核对。
