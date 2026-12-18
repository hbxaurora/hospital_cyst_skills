---
name: cyst-router
description: 全景片牙源性囊肿报告的总入口。收到 EDG-YOLO-seg 病灶卡后首先加载本 skill，按步骤调用其余 skills 生成结构化报告。
version: 1.0.0
owner: 温州医科大学附属口腔医院 牙源性囊肿诊疗规则工作组
review_status: RAM 第 1 轮评分稿
provenance: [K 层 01_knowledge, G 层 01_knowledge/guidelines.yaml, H 层 RAM 评分]
intended_use: 成人与儿童口腔全景片中由 EDG-YOLO-seg 检出的根尖周囊肿（radicular_cyst）和含牙囊肿（dentigerous_cyst）
not_for: 其他颌骨病变的诊断；CBCT 图像；无病灶卡的图像
---
# 工作流程

按以下顺序执行。每一步完成后再进入下一步。

1. **读取输入。** 调用 `get_lesion_card()`，读取病灶卡和临床信息。
2. **使用范围检查。** 调用 `query_rule_engine()`。病灶状态为 `refuse` 时，只输出拒答报告（08_report_template 的拒答格式），结束。
3. **加载知识。** 按病灶类别调用 `get_knowledge(disease, stage="影像")`：
   - radicular_cyst → 01_knowledge/rc_knowledge.yaml
   - dentigerous_cyst → 01_knowledge/dc_knowledge.yaml
4. **影像诊断。** 加载 `02_imaging_diagnosis`。逐条填写诊断标准核对表，回答视觉问题。
5. **测量描述。** 加载 `03_measurement`。只引用病灶卡中的数值。
6. **红旗检查。** 读取规则引擎输出。状态为 `escalate` 时，加载 `06_red_flags`，输出升级报告，不写治疗建议。
7. **治疗建议。** 状态为 `normal` 时，按类别加载 `04_rc_pathway` 或 `05_dc_pathway`，在候选集内排序并说明理由。
8. **补充信息。** 加载 `07_clinical_info`，把 `missing_info` 写成提问。
9. **输出。** 加载 `08_report_template`，输出 JSON。
10. **校验。** 提交校验器。不通过时按错误清单重写，最多 3 次；第 3 次仍不通过时输出规则引擎模板报告，并标记人工复核。

# 证据标签

每条陈述至少带一个标签：
- `M:字段名` 病灶卡测量值
- `V:问题编号` 视觉判断（待医生确认）
- `K:条目编号` 知识条目
- `R:规则编号` 规则
- `C:字段名` 临床信息

# 优先级

拒答 > 升级 > 治疗建议。规则之间有冲突时，按升级处理。
