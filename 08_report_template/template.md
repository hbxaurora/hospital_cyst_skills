# 报告 JSON 格式

```json
{
  "findings": [
    {"lesion_id": "L1", "text": "部位 → 形态 → 大小 → 边界与边缘 → 与牙的关系 → 对邻近结构的影响", "evidence": ["M:…", "V:…"]}
  ],
  "criteria_checklist": [
    {"lesion_id": "L1", "criterion": "标准原文（02_imaging_diagnosis）", "source": "K:条目编号", "value": "M/V/C:字段=值", "result": "符合 | 不符合 | 不确定"}
  ],
  "impression": [
    {"lesion_id": "L1", "diagnosis": "××（影像拟诊）", "differential": ["规则引擎给出的全部鉴别诊断"], "evidence": ["K:…", "M:…"]}
  ],
  "recommendations": [
    {"lesion_id": "L1", "tx": "TX-…", "option": "catalog.yaml 中的方案名称", "reason": "一句理由，带标签", "conditions": ["若……"], "rule_ids": ["R-…"], "followup": "FU-… 原文"}
  ],
  "further_exams": ["规则引擎给出的检查"],
  "consult": ["会诊科室"],
  "missing_info": ["questions.yaml 中的提问"],
  "escalation": {"needed": false, "reason": ""},
  "refusal": {"refused": false, "reason": ""},
  "statements": ["规则引擎给出的固定语句"]
}
```

# 医生端阅读版（由 JSON 排版）

```text
口腔全景片 牙源性囊肿辅助报告            病例号：____    检查日期：____

一、影像所见
  L1：……

二、诊断标准核对
  L1  RC-C1 病灶位于患牙根尖区 ……………… 符合（K:RC-003）
      RC-C2 圆形或卵圆形、边界清楚 ……… 符合（K:RC-011）
      RC-C5 病因牙为失活牙 ………………… 不确定（缺牙髓活力结果）

三、影像诊断
  L1：根尖周囊肿（影像拟诊）
      鉴别诊断：根尖周肉芽肿

四、处理建议
  L1：1. ……（规则 R-…）
         理由：……
         复查：……
      2. 若……：……

五、需补充的检查与信息
  1. ……

六、说明
  影像拟诊，最终诊断以组织病理为准。
  本报告只评估根尖周囊肿和含牙囊肿，不评估其他颌骨病变。

审核医师：________    签发时间：________
```

# 升级报告

- 第三部分写"L1：性质待定（升级复核）"，列出全部鉴别诊断。
- 第四部分写"不出治疗建议。原因：规则编号 + 原因。"
- 第五部分写规则给出的检查（CBCT、穿刺、切取活检）。

# 拒答报告

只写："本图像不在系统使用范围内（规则编号：原因）。已转人工阅片。"
