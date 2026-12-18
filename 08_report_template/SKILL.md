---
name: cyst-report-template
description: 本院牙源性囊肿全景片结构化报告模板、JSON 格式和用语规范。输出报告前加载。
version: 1.0.0
review_status: RAM 第 1 轮评分稿
provenance: [08_report_template/template.md, 08_report_template/style.md, 01_knowledge/terminology.yaml]
intended_use: 所有报告
---
# 输出

1. 按 `template.md` 的 JSON 格式输出，字段齐全，不加多余字段。
2. 用语按 `style.md`。术语只用 `01_knowledge/terminology.yaml` 的"标准术语"。
3. `statements` 写入规则引擎给出的全部固定语句，原文照抄。
4. 医生端阅读版由 JSON 自动排版，不由模型另写。
