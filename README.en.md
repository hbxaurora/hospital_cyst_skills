[中文](./README.md) | English

# Odontogenic Cyst Diagnosis and Treatment Consensus Skills v1.0.0

This package codifies the diagnostic and treatment protocols for radicular cysts (RC) and dentigerous cysts (DC) as executable skills. EDG-YOLO-seg outputs lesion cards, the rule engine produces candidate plans, Qwen3-VL organizes reports according to the skills, and the validator checks the reports.

## Directory

| Directory | Contents | Type |
|---|---|---|
| `00_router/` | Main entry point and workflow | SKILL.md |
| `01_knowledge/` | Knowledge entries (28 RC, 29 DC, each with applicable stage), terminology, plan catalog, G-level sources | YAML |
| `02_imaging_diagnosis/` | Imaging diagnostic criteria, diagnostic criteria checklist, visual questions V-01~V-10, in-house image example catalog | SKILL.md + examples |
| `03_measurement/` | Measurement and description specifications; all threshold parameters in `params.yaml` | SKILL.md + YAML |
| `04_rc_pathway/` | 12 RC rules | SKILL.md + rules.yaml |
| `05_dc_pathway/` | 9 DC rules (including pediatric mixed dentition) | SKILL.md + rules.yaml |
| `06_red_flags/` | 2 refusal rules, 10 escalation rules | SKILL.md + rules.yaml |
| `07_clinical_info/` | Checklist of questions for missing information | SKILL.md + YAML |
| `08_report_template/` | Report JSON format, reader-facing layout, language conventions | SKILL.md + templates |
| `engine/` | Rule engine, validator, model tools, RAM scoring form export | Python |
| `tests/` | 24 rule test cases and positive/negative validator examples | Python + JSON |

## Run

Requirements: Python 3.9+, PyYAML; the `zoom` tool additionally requires Pillow.

```bash
python tests/run_tests.py                                   # Run all test cases
python engine/rule_engine.py tests/cases/rc_rct.json        # Run the rule engine on one case
python engine/validator.py tests/cases/rc_rct.json tests/cases/rc_rct_report.json   # Validate a report
python engine/export_ram_form.py ram_form.csv              # Export the RAM scoring form
```

## Connecting to Qwen3-VL

1. Start Qwen3-VL with vLLM or SGLang and enable tool calling.
2. Pass `TOOL_SCHEMAS` from `engine/tools.py` to the model; execute tool calls emitted by the model with `dispatch()`.
3. System prompt = the body of `00_router/SKILL.md`.
4. After the model outputs JSON, call `validator.validate()`; if validation fails, send the error list back to the model as the next user message, up to 3 rounds.

## Case Input Format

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

Write `null` for missing fields or omit them. The rule engine converts missing fields into conditional suggestions and generates follow-up questions.

## Modifying Rules

- To change thresholds: edit only `03_measurement/params.yaml`.
- To change plan names or follow-up plans: edit only `01_knowledge/catalog.yaml`.
- To change decisions: edit the corresponding `rules.yaml`, add test cases in `tests/run_tests.py` at the same time, and update the `version` in SKILL.md.
- After RAM scoring: change the "current classification" to Appropriate / Uncertain according to the scoring result; move plans classified as "Inappropriate" into the rule's `forbid`.
