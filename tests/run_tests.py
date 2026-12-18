"""规则单元测试。运行：python tests/run_tests.py
每个用例：输入病例 → 期望的状态、首选方案、必含鉴别、禁用项或检查。
用例同时写出到 tests/cases/，可单独用规则引擎运行。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from rule_engine import run_case  # noqa: E402
from validator import validate  # noqa: E402


def case(lesion, clinical=None, lesions=None, interpretable=True, cid="x"):
    return {"case_id": cid, "image_interpretable": interpretable,
            "clinical": clinical or {"prior_jaw_surgery": False, "lip_numbness": False, "rapid_growth": False},
            "lesions": lesions or [lesion]}


def rc(**kw):
    base = {"lesion_id": "L1", "class": "radicular_cyst", "confidence": 0.91, "solidity": 0.95,
            "jaw": "maxilla", "related_teeth_fdi": [11], "rc_position": "apical", "edentulous_site": False,
            "max_diameter_mm": 8.0, "distance_to_sinus_mm": 9.0, "vlm_flags": [], "clinical": {}}
    base["clinical"].update(kw.pop("clinical", {}))
    base.update(kw)
    return base


def dc(**kw):
    base = {"lesion_id": "L2", "class": "dentigerous_cyst", "confidence": 0.88, "solidity": 0.93,
            "jaw": "mandible", "related_teeth_fdi": [38], "enclosed_tooth_type": "third_molar",
            "unerupted_crown_enclosed": True, "cej_offset_px": 5, "max_diameter_mm": 18.0,
            "pericoronal_width_mm": 7.0, "distance_to_canal_mm": 5.0, "vlm_flags": [], "clinical": {}}
    base["clinical"].update(kw.pop("clinical", {}))
    base.update(kw)
    return base


FULL_RC = {"pulp_vitality": "negative", "tooth_restorable": True, "prior_rct": False, "symptomatic": False}
ADULT = {"age": 38, "prior_jaw_surgery": False, "lip_numbness": False, "rapid_growth": False}

CASES = {
    "rc_rct": (case(rc(max_diameter_mm=12.0, clinical=FULL_RC), ADULT),
               {"status": "normal", "first": "TX-RC-RCT", "diff": ["根尖周肉芽肿"], "exam": "EX-CBCT"}),
    "rc_missing_info": (case(rc(), ADULT),
               {"status": "normal", "missing": "牙髓活力", "conditional": True}),
    "rc_vital_tooth": (case(rc(clinical={**FULL_RC, "pulp_vitality": "positive"}), ADULT),
               {"status": "escalate", "forbid": "XX-RCT-VITAL", "diff": ["早期根尖周牙骨质-骨结构不良"]}),
    "rc_persistent": (case(rc(clinical={**FULL_RC, "prior_rct": True, "persistent_after_rct": True}), ADULT),
               {"status": "normal", "first": "TX-RC-RETX", "also": "TX-RC-APSURG", "diff": ["根尖瘢痕"]}),
    "rc_healing": (case(rc(clinical={**FULL_RC, "prior_rct": True, "persistent_after_rct": False}), ADULT),
               {"status": "normal", "first": "TX-RC-OBSERVE"}),
    "rc_non_restorable": (case(rc(clinical={**FULL_RC, "tooth_restorable": False}), ADULT),
               {"status": "normal", "first": "TX-RC-EXT-ENUC", "exam": "EX-PATH"}),
    "rc_small_no_cbct": (case(rc(clinical=FULL_RC), ADULT),
               {"status": "normal", "first": "TX-RC-RCT", "no_exam": "EX-CBCT"}),
    "dc_m3_near_canal_cbct": (case(dc(distance_to_canal_mm=1.0), ADULT),
               {"status": "normal", "first": "TX-DECOMP", "exam": "EX-CBCT"}),
    "rc_large": (case(rc(max_diameter_mm=34.0, clinical=FULL_RC), ADULT),
               {"status": "normal", "first": "TX-RC-RCT-ENUC", "exam": "EX-CBCT"}),
    "rc_large_near_sinus": (case(rc(max_diameter_mm=34.0, distance_to_sinus_mm=1.0, clinical=FULL_RC), ADULT),
               {"status": "normal", "first": "TX-RC-DECOMP", "exam": "EX-CBCT"}),
    "rc_residual": (case(rc(edentulous_site=True, related_teeth_fdi=[]), ADULT),
               {"status": "normal", "first": "TX-RESIDUAL-ENUC", "diff": ["残余根尖周囊肿"]}),
    "rc_lateral": (case(rc(rc_position="lateral", clinical=FULL_RC), ADULT),
               {"status": "normal", "diff": ["侧方牙周囊肿"], "exam": "EX-PERIO"}),
    "dc_adult_m3": (case(dc(clinical={"symptomatic": False}), ADULT),
               {"status": "normal", "first": "TX-DC-ENUC-EXT", "diff": ["牙源性角化囊肿", "单囊型成釉细胞瘤"], "exam": "EX-PATH"}),
    "dc_child_canine": (case(dc(enclosed_tooth_type="canine", jaw="maxilla", related_teeth_fdi=[13],
                                distance_to_sinus_mm=6.0, clinical={"root_development": "incomplete", "symptomatic": False}),
                             {**ADULT, "age": 11}),
               {"status": "normal", "first": "TX-DC-MARSUP-KEEP", "consult": "口腔正畸科"}),
    "dc_large_near_canal": (case(dc(max_diameter_mm=36.0, distance_to_canal_mm=0.5), ADULT),
               {"status": "normal", "first": "TX-DECOMP", "exam": "EX-CBCT"}),
    "dc_pediatric_inflammatory": (case(dc(enclosed_tooth_type="premolar", related_teeth_fdi=[35], max_diameter_mm=14.0,
                                          clinical={"root_development": "incomplete", "overlying_primary_tooth_nonvital": True}),
                                       {**ADULT, "age": 9}),
               {"status": "normal", "first": "TX-DC-PED", "diff": ["炎症性含牙囊肿"], "consult": "儿童口腔科"}),
    "dc_follicle_4mm": (case(dc(pericoronal_width_mm=4.0, clinical={"symptomatic": False}), ADULT),
               {"status": "normal", "first": "TX-FOLLICLE-EXT", "also": "TX-FOLLICLE-OBS", "diff": ["牙囊扩大"]}),
    "dc_follicle_normal": (case(dc(pericoronal_width_mm=2.0), ADULT), {"status": "escalate"}),
    "refuse_prior_surgery": (case(rc(clinical=FULL_RC), {**ADULT, "prior_jaw_surgery": True}), {"status": "refuse"}),
    "refuse_image": (case(rc(clinical=FULL_RC), ADULT, interpretable=False), {"status": "refuse"}),
    "flag_multiple_dc": (case(None, ADULT, lesions=[dc(), dc(lesion_id="L3", related_teeth_fdi=[48])]),
               {"status": "escalate", "diff": ["牙源性角化囊肿"]}),
    "flag_multilocular": (case(dc(vlm_flags=["多房"]), ADULT), {"status": "escalate", "exam": "EX-BIOPSY"}),
    "flag_low_confidence": (case(rc(confidence=0.31, clinical=FULL_RC), ADULT), {"status": "escalate"}),
    "flag_cej_beyond": (case(dc(cej_offset_px=40), ADULT), {"status": "escalate", "diff": ["牙源性腺样瘤"]}),
}


def check(name, c, exp):
    les = run_case(c)["lesions"][0]
    tx = [r["tx"] for r in les["recommendations"]]
    assert les["status"] == exp["status"], f'{name}: 状态 {les["status"]} ≠ {exp["status"]}'
    if "first" in exp:
        assert tx and tx[0] == exp["first"], f"{name}: 首选 {tx[:1]} ≠ {exp['first']}"
    if "also" in exp:
        assert exp["also"] in tx, f"{name}: 缺少 {exp['also']}（{tx}）"
    for d in exp.get("diff", []):
        assert d in les["differentials"], f"{name}: 鉴别缺少 {d}"
    if "forbid" in exp:
        assert any(f.startswith(exp["forbid"]) for f in les["forbidden"]), f"{name}: 禁用缺少 {exp['forbid']}"
    if "exam" in exp:
        assert any(e.startswith(exp["exam"]) for e in les["exams"]), f"{name}: 检查缺少 {exp['exam']}"
    if "no_exam" in exp:
        assert not any(e.startswith(exp["no_exam"]) for e in les["exams"]), f"{name}: 不应有 {exp['no_exam']}"
    if "consult" in exp:
        assert exp["consult"] in les["consult"], f"{name}: 会诊缺少 {exp['consult']}"
    if "missing" in exp:
        assert any(exp["missing"] in m for m in les["missing_info"]), f"{name}: 需补充信息缺少 {exp['missing']}"
    if exp.get("conditional"):
        assert les["recommendations"] and all(r["conditions"] for r in les["recommendations"]), f"{name}: 应为条件式建议"
    if les["status"] != "normal":
        assert not les["recommendations"], f"{name}: 升级或拒答时不得有建议"


GOOD_REPORT = {
    "findings": [{"lesion_id": "L1", "text": "右上颌中切牙根尖区类圆形透射影，最大径约 12.0 mm，边界清楚。",
                  "evidence": ["M:related_teeth_fdi", "M:max_diameter_mm", "V:border"]}],
    "criteria_checklist": [
        {"lesion_id": "L1", "criterion": "病灶位于患牙根尖区", "source": "K:RC-003", "value": "M:rc_position=apical", "result": "符合"},
        {"lesion_id": "L1", "criterion": "圆形或卵圆形、边界清楚、皮质化边缘", "source": "K:RC-011", "value": "V:border=清楚", "result": "符合"},
        {"lesion_id": "L1", "criterion": "病因牙为失活牙", "source": "K:RC-020a", "value": "C:pulp_vitality=negative", "result": "符合"}],
    "impression": [{"lesion_id": "L1", "diagnosis": "根尖周囊肿（影像拟诊）", "differential": ["根尖周肉芽肿"],
                    "evidence": ["K:RC-015", "K:RC-021"]}],
    "recommendations": [{"lesion_id": "L1", "tx": "TX-RC-RCT", "option": "根管治疗，按 FU-RCT 复查", "rule_ids": ["R-RC-01"], "conditions": []}],
    "further_exams": ["CBCT"], "missing_info": [],
    "escalation": {"needed": False, "reason": ""}, "refusal": {"refused": False, "reason": ""},
    "statements": ["影像拟诊，最终诊断以组织病理为准。", "本报告只评估根尖周囊肿和含牙囊肿，不评估其他颌骨病变。", "毫米值由全景片换算，为近似值。"],
}


def test_validator():
    c = CASES["rc_rct"][0]
    assert validate(c, GOOD_REPORT) == [], validate(c, GOOD_REPORT)
    bad = json.loads(json.dumps(GOOD_REPORT, ensure_ascii=False))
    bad["recommendations"][0]["tx"] = "TX-RC-EXT-ENUC"                 # 候选集外
    bad["impression"][0]["differential"] = []                           # 缺必含鉴别
    bad["findings"][0]["text"] = "根尖囊肿，最大径约 20 mm，囊壁衬里为鳞状上皮。"  # 术语、数值、病理描述
    bad["criteria_checklist"][2]["source"] = "K:RC-020b"                # 病理阶段条目
    errs = validate(c, bad)
    for key in ("候选集", "鉴别诊断缺少", "非标准术语", "与病灶卡不一致", "病理描述", "病理阶段"):
        assert any(key in e for e in errs), f"校验器未发现：{key}\n{errs}"
    return len(errs)


if __name__ == "__main__":
    out = ROOT / "tests" / "cases"
    out.mkdir(exist_ok=True)
    for name, (c, exp) in CASES.items():
        check(name, c, exp)
        (out / f"{name}.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "rc_rct_report.json").write_text(json.dumps(GOOD_REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
    n = test_validator()
    print(f"规则用例 {len(CASES)} 个全部通过；校验器正例通过，反例检出 {n} 项错误。")
