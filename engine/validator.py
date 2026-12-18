"""报告校验器：用病灶卡、规则引擎输出和知识条目检查 VLM 生成的报告 JSON。

用法：python engine/validator.py <病例.json> <报告.json>
返回：通过时退出码 0；不通过时打印错误清单，退出码 1。错误清单回传给 VLM 重写。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rule_engine import ROOT, CATALOG, run_case  # noqa: E402

ALLOWED_STAGES = {"影像", "治疗", "全部"}
PATHOLOGY_TERMS = ["衬里", "鳞状上皮", "非角化", "Rushton", "胆固醇裂隙", "上皮钉突", "泡沫细胞", "黏液细胞", "纤毛细胞"]
BANNED_WORDS = ["确诊", "可以排除", "肯定是"]
REQUIRED_KEYS = ["findings", "criteria_checklist", "impression", "recommendations",
                 "further_exams", "missing_info", "escalation", "refusal", "statements"]


def _knowledge():
    kb = {}
    for f in ("01_knowledge/rc_knowledge.yaml", "01_knowledge/dc_knowledge.yaml"):
        for item in yaml.safe_load((ROOT / f).read_text(encoding="utf-8")):
            kb[item["chunk_id"]] = item
    return kb


def _terms():
    return yaml.safe_load((ROOT / "01_knowledge/terminology.yaml").read_text(encoding="utf-8"))


def _text(report) -> str:
    return json.dumps(report, ensure_ascii=False)


def validate(case: dict, report: dict) -> list[str]:
    errors = []
    engine = {l["lesion_id"]: l for l in run_case(case)["lesions"]}
    cards = {l["lesion_id"]: l for l in case["lesions"]}
    kb = _knowledge()
    text = _text(report)

    # 1 格式
    for k in REQUIRED_KEYS:
        if k not in report:
            errors.append(f"格式：缺少字段 {k}")
    if errors:
        return errors

    # 2 候选集、禁用清单、升级与拒答
    for rec in report["recommendations"]:
        lid, tx = rec.get("lesion_id"), rec.get("tx")
        eng = engine.get(lid)
        if eng is None:
            errors.append(f"事实：建议引用了不存在的病灶 {lid}")
            continue
        allowed = {r["tx"] for r in eng["recommendations"]}
        if tx not in allowed:
            errors.append(f"候选集：{lid} 的方案 {tx} 不在规则引擎候选集 {sorted(allowed)} 内")
        if any(f.startswith(f"{tx}：") for f in eng["forbidden"]):
            errors.append(f"禁用：{lid} 的方案 {tx} 在禁用清单内")
        if not rec.get("rule_ids"):
            errors.append(f"证据：{lid} 的方案 {tx} 没有规则编号")
    for lid, eng in engine.items():
        recs = [r for r in report["recommendations"] if r.get("lesion_id") == lid]
        if eng["status"] == "refuse":
            if recs or not report["refusal"].get("refused"):
                errors.append(f"拒答：{lid} 应拒答，报告不得给出建议")
        elif eng["status"] == "escalate":
            if recs or not report["escalation"].get("needed"):
                errors.append(f"升级：{lid} 应升级人工复核，报告不得给出治疗建议")
        elif eng["recommendations"] and not recs:
            errors.append(f"完整性：{lid} 没有给出治疗建议")

    # 3 按病种必含的鉴别诊断
    for lid, eng in engine.items():
        if eng["status"] == "refuse":
            continue
        imp = [i for i in report["impression"] if i.get("lesion_id") == lid]
        diffs = set(sum((i.get("differential", []) for i in imp), []))
        for d in eng["differentials"]:
            if d not in diffs:
                errors.append(f"必含项：{lid} 的鉴别诊断缺少「{d}」")

    # 4 固定语句
    needed = set(sum((e["statements"] for e in engine.values()), []))
    for s in needed:
        if s not in report["statements"]:
            errors.append(f"必含项：缺少固定语句「{s}」")

    # 5 知识条目引用
    for ref in re.findall(r"K:([A-Z]{2}-\d{3}[ab]?)", text):
        if ref not in kb:
            errors.append(f"引用：知识条目 {ref} 不存在")
        elif kb[ref]["stage"] not in ALLOWED_STAGES:
            errors.append(f"引用：知识条目 {ref} 为病理阶段，影像报告不得引用")
    for row in report["criteria_checklist"]:
        if not str(row.get("source", "")).startswith("K:"):
            errors.append(f"核对表：标准「{row.get('criterion')}」没有 K 条目出处")
        if row.get("result") not in ("符合", "不符合", "不确定"):
            errors.append(f"核对表：标准「{row.get('criterion')}」的结果不是 符合/不符合/不确定")

    # 6 病理描述、禁用语、术语
    for t in PATHOLOGY_TERMS:
        if t in text:
            errors.append(f"禁用语：影像报告出现病理描述「{t}」")
    for w in BANNED_WORDS:
        if w in text:
            errors.append(f"禁用语：出现「{w}」")
    stripped = text
    terms = _terms()
    for t in sorted((x["standard"] for x in terms), key=len, reverse=True):
        stripped = stripped.replace(t, "")
    for t in terms:
        for syn in t["synonyms"]:
            if syn in stripped:
                errors.append(f"术语：使用了非标准术语「{syn}」，应为「{t['standard']}」")

    # 7 数值一致
    for f in report["findings"]:
        lid = f.get("lesion_id")
        card = engine.get(lid, {}).get("facts", {})
        allowed = [card.get(k) for k in ("max_diameter_mm", "pericoronal_width_mm") if card.get(k) is not None]
        for num in re.findall(r"(\d+(?:\.\d+)?)\s*mm", f.get("text", "")):
            if not any(abs(float(num) - a) <= 0.5 for a in allowed):
                errors.append(f"事实：{lid} 所见中的 {num} mm 与病灶卡不一致（病灶卡：{allowed}）")
        if not f.get("evidence"):
            errors.append(f"证据：{lid} 的所见没有证据标签")
        if lid not in cards:
            errors.append(f"事实：所见引用了不存在的病灶 {lid}")
    return errors


if __name__ == "__main__":
    case = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    report = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    errs = validate(case, report)
    print("通过" if not errs else "不通过：\n- " + "\n- ".join(errs))
    sys.exit(0 if not errs else 1)
