[English](./README.en.md) | 中文

# 牙源性囊肿诊疗共识 Skills v1.0.0

本包把根尖周囊肿（RC）和含牙囊肿（DC）的诊疗规范写成可执行的 skills。EDG-YOLO-seg 输出病灶卡，规则引擎给出候选方案，Qwen3-VL 按 skills 组织报告，校验器检查报告。

## 目录

| 目录 | 内容 | 类型 |
|---|---|---|
| `00_router/` | 总入口与工作流程 | SKILL.md |
| `01_knowledge/` | 知识条目（RC 28 条、DC 29 条，带适用阶段）、术语表、方案目录、G 层来源 | YAML |
| `02_imaging_diagnosis/` | 影像诊断标准、诊断标准核对表、视觉问题 V-01~V-10、本院图例目录 | SKILL.md + 图例 |
| `03_measurement/` | 测量与描述规范；全部阈值参数 `params.yaml` | SKILL.md + YAML |
| `04_rc_pathway/` | RC 规则 12 条 | SKILL.md + rules.yaml |
| `05_dc_pathway/` | DC 规则 9 条（含儿童混合牙列） | SKILL.md + rules.yaml |
| `06_red_flags/` | 拒答规则 2 条、升级规则 10 条 | SKILL.md + rules.yaml |
| `07_clinical_info/` | 缺失信息提问清单 | SKILL.md + YAML |
| `08_report_template/` | 报告 JSON 格式、阅读版排版、用语规范 | SKILL.md + 模板 |
| `engine/` | 规则引擎、校验器、模型工具、RAM 评分表导出 | Python |
| `tests/` | 24 个规则用例和校验器正反例 | Python + JSON |

## 运行

依赖：Python 3.9+、PyYAML；`zoom` 工具另需 Pillow。

```bash
python tests/run_tests.py                                   # 运行全部用例
python engine/rule_engine.py tests/cases/rc_rct.json        # 对一个病例运行规则引擎
python engine/validator.py tests/cases/rc_rct.json tests/cases/rc_rct_report.json   # 校验一份报告
python engine/export_ram_form.py ram_form.csv              # 导出 RAM 评分表
```

## 与 Qwen3-VL 连接

1. 用 vLLM 或 SGLang 启动 Qwen3-VL，开启工具调用。
2. 把 `engine/tools.py` 中的 `TOOL_SCHEMAS` 传给模型；用 `dispatch()` 执行模型发出的工具调用。
3. 系统提示词 = `00_router/SKILL.md` 正文。
4. 模型输出 JSON 后调用 `validator.validate()`；不通过时把错误清单作为下一轮用户消息发回模型，最多 3 轮。

## 病例输入格式

```json
{
  "case_id": "OPG_000123",
  "image_interpretable": true,
  "clinical": {"age": 38, "prior_jaw_surgery": false, "lip_numbness": false, "rapid_growth": false},
  "lesions": [
    {"lesion_id": "L1", "class": "radicular_cyst", "confidence": 0.91, "solidity": 0.95,
     "jaw": "maxilla", "related_teeth_fdi": [11], "rc_position": "apical", "edentulous_site": false,
     "max_diameter_mm": 12.0, "distance_to_sinus_mm": 9.0, "vlm_flags": [],
     "clinical": {"pulp_vitality": "negative", "tooth_restorable": true, "prior_rct": false, "symptomatic": false}}
  ]
}
```

缺失字段写 `null` 或省略。规则引擎把缺失字段转为条件式建议，并生成提问。

## 修改规则

- 改阈值：只改 `03_measurement/params.yaml`。
- 改方案名称或复查方案：只改 `01_knowledge/catalog.yaml`。
- 改决策：改对应 `rules.yaml`，同时在 `tests/run_tests.py` 增加用例，并更新 SKILL.md 的 `version`。
- RAM 评分后：把"当前分类"按评分结果改为 适宜 / 不确定；"不适宜"的方案移入该规则的 `forbid`。
