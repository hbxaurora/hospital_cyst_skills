"""牙源性囊肿规则引擎。

输入：病例 JSON（病灶卡 + 临床信息）。
输出：每个病灶的状态（refuse / escalate / normal）、候选方案、禁用清单、
      检查、鉴别诊断、需补充信息、固定语句和复查方案。

用法：python engine/rule_engine.py tests/cases/case_rc_basic.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RULE_FILES = ["06_red_flags/rules.yaml", "04_rc_pathway/rules.yaml", "05_dc_pathway/rules.yaml"]


def _load(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


PARAMS = {k: v["value"] for k, v in _load("03_measurement/params.yaml")["params"].items()}
CATALOG = _load("01_knowledge/catalog.yaml")
QUESTIONS = _load("07_clinical_info/questions.yaml")
RULES = [r for f in RULE_FILES for r in _load(f)["rules"]]


# ---------- 事实推导 ----------
def _px_to_mm(px):
    spacing = PARAMS["PIXEL_SPACING_MM"]
    if px is None or not spacing:
        return None
    return round(px * spacing / PARAMS["OPG_MAGNIFICATION"], 1)


def derive_facts(case: dict, lesion: dict) -> dict:
    """合并病例级、病灶级和临床信息，并计算派生事实。缺失值保持为 None。"""
    facts = {}
    facts.update(case.get("clinical", {}))
    facts["image_interpretable"] = case.get("image_interpretable")
    facts.update({k: v for k, v in lesion.items() if k != "clinical"})
    facts.update(lesion.get("clinical", {}))

    for key in ("max_diameter", "pericoronal_width", "distance_to_canal", "distance_to_sinus"):
        if facts.get(f"{key}_mm") is None:
            facts[f"{key}_mm"] = _px_to_mm(facts.get(f"{key}_px"))

    if facts.get("near_vital_structure") is None:
        # 下颌病灶看下颌管，上颌病灶看上颌窦底
        key = {"mandible": "distance_to_canal_mm", "maxilla": "distance_to_sinus_mm"}.get(facts.get("jaw"))
        d = facts.get(key) if key else None
        if d is not None:
            facts["near_vital_structure"] = d < PARAMS["NEAR_STRUCTURE_MM"]

    facts["related_teeth_count"] = len(facts.get("related_teeth_fdi") or []) or None

    tooth = facts.get("enclosed_tooth_type")
    if facts.get("eruption_potential") is None:
        if tooth == "third_molar":
            facts["eruption_potential"] = False
        elif facts.get("root_development") == "incomplete":
            facts["eruption_potential"] = True
        elif facts.get("root_development") == "complete":
            facts["eruption_potential"] = False

    facts["mandibular_third_molar"] = (tooth == "third_molar" and facts.get("jaw") == "mandible") if tooth else None
    off = facts.get("cej_offset_px")
    facts["cej_beyond"] = None if off is None else off > PARAMS["CEJ_OFFSET_MAX_PX"]
    facts["dc_count"] = sum(1 for l in case["lesions"] if l.get("class") == "dentigerous_cyst")
    facts.setdefault("vlm_flags", [])
    return facts


# ---------- 条件求值：True / False / None（未知） ----------
def _value(v):
    return PARAMS[v[1:]] if isinstance(v, str) and v.startswith("$") else v


def eval_cond(cond: dict, facts: dict):
    x = facts.get(cond["fact"])
    v = _value(cond["value"])
    op = cond["op"]
    if op == "contains":
        return v in (x or [])
    if x is None:
        return None
    ops = {
        "eq": lambda: x == v, "ne": lambda: x != v, "lt": lambda: x < v, "lte": lambda: x <= v,
        "gt": lambda: x > v, "gte": lambda: x >= v, "in": lambda: x in v,
    }
    return ops[op]()


def eval_rule(rule: dict, facts: dict):
    """返回 (结果, 未知条件列表)。结果：True 触发；None 条件触发；False 不触发。"""
    unknown = []
    for c in rule.get("when", []):
        r = eval_cond(c, facts)
        if r is False:
            return False, []
        if r is None:
            unknown.append(c)
    if rule.get("any"):
        rs = [eval_cond(c, facts) for c in rule["any"]]
        if True not in rs:
            if all(r is False for r in rs):
                return False, []
            unknown.append({"fact": "|".join(c["fact"] for c, r in zip(rule["any"], rs) if r is None),
                            "text": "或".join(c["text"] for c, r in zip(rule["any"], rs) if r is None)})
    return (True if not unknown else None), unknown


def _applies(rule, cls):
    return rule.get("class") in ("any", cls)


# ---------- 主流程 ----------
def run_lesion(case: dict, lesion: dict) -> dict:
    facts = derive_facts(case, lesion)
    cls = lesion["class"]
    out = {
        "lesion_id": lesion["lesion_id"], "class": cls, "status": "normal", "reasons": [],
        "recommendations": [], "forbidden": [], "exams": [], "consult": [],
        "differentials": [], "missing_info": [], "statements": [],
        "fired_rules": [], "refs": [], "facts": facts,
    }

    def add(key, items):
        for i in items or []:
            if i not in out[key]:
                out[key].append(i)

    def ask(fact_names):
        for f in fact_names:
            for name in f.split("|"):
                if facts.get(name) is None and name in QUESTIONS:
                    add("missing_info", [QUESTIONS[name]["ask"]])

    candidates = {}
    for rule in sorted((r for r in RULES if _applies(r, cls)), key=lambda r: r.get("priority", 50)):
        result, unknown = eval_rule(rule, facts)
        if result is False:
            continue
        ask(rule.get("need_info", []))
        ask([c["fact"] for c in unknown])
        action = rule.get("action")
        if action in ("refuse", "escalate"):
            if result is True:
                if action == "refuse":
                    out["status"] = "refuse"
                elif out["status"] == "normal":
                    out["status"] = "escalate"
                out["reasons"].append(f'{rule["id"]}：{rule["reason"]}')
                out["fired_rules"].append(rule["id"])
                add("exams", rule.get("exams"))
                add("differentials", rule.get("add_differential"))
                add("forbidden", rule.get("forbid"))
                add("refs", rule.get("refs"))
            continue
        definite = result is True
        out["fired_rules"].append(rule["id"] + ("" if definite else "(条件)"))
        add("refs", rule.get("refs"))
        if definite:  # 只有确定触发的规则才加入检查、会诊、语句、鉴别和禁用项
            add("statements", rule.get("statements"))
            add("exams", rule.get("exams"))
            add("consult", rule.get("consult"))
            add("differentials", rule.get("add_differential"))
            add("forbidden", rule.get("forbid"))
        conds = [c["text"] for c in unknown]
        for rec in rule.get("recommend", []):
            tx = CATALOG["treatments"][rec["tx"]]
            item = {
                "tx": rec["tx"], "name": tx["name"], "pathology": tx["pathology"],
                "followup": f'{tx["followup"]}：{CATALOG["followups"][tx["followup"]]}',
                "ram": rec["ram"], "rank": rec["rank"], "rule_id": rule["id"],
                "priority": rule.get("priority", 50), "definite": definite,
                "conditions": conds + ([rec["condition"]] if rec.get("condition") else []),
            }
            old = candidates.get(rec["tx"])
            if old is None or (item["definite"], -item["priority"]) > (old["definite"], -old["priority"]):
                candidates[rec["tx"]] = item

    if out["status"] == "normal":
        recs = sorted(candidates.values(), key=lambda r: (not r["definite"], r["priority"], r["rank"]))
        recs = [r for r in recs if r["tx"] not in out["forbidden"]]
        for i, r in enumerate(recs, 1):
            r["order"] = i
        out["recommendations"] = recs
        if any(r["definite"] and r["pathology"] for r in recs):
            add("exams", ["EX-PATH"])
    elif out["status"] == "escalate":
        out["recommendations"] = []
        add("statements", ["ST-PATHOLOGY", "ST-SCOPE"])
    else:  # refuse：只保留拒答原因
        out.update(recommendations=[], differentials=[], forbidden=[], exams=[], consult=[],
                   missing_info=[], statements=["ST-SCOPE"])

    out["exams"] = [f"{e}：{CATALOG['exams'][e]}" for e in out["exams"]]
    out["forbidden"] = [f"{x}：{CATALOG['forbidden'][x]['name']}" for x in out["forbidden"]]
    out["statements"] = [CATALOG["statements"][s] for s in out["statements"]]
    return out


def run_case(case: dict) -> dict:
    return {"case_id": case.get("case_id"), "lesions": [run_lesion(case, l) for l in case["lesions"]]}


if __name__ == "__main__":
    case = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    result = run_case(case)
    for les in result["lesions"]:
        les.pop("facts")
    print(json.dumps(result, ensure_ascii=False, indent=2))
