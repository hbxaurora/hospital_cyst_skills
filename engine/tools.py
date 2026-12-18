"""供 Qwen3-VL 调用的工具（OpenAI 兼容 function calling 格式，可直接用于 vLLM / SGLang）。

TOOL_SCHEMAS：传给模型的工具定义。
dispatch(name, args, case, image_path)：执行工具调用，返回 JSON 字符串。
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from rule_engine import ROOT, run_case

KNOWLEDGE = {"radicular_cyst": "01_knowledge/rc_knowledge.yaml", "dentigerous_cyst": "01_knowledge/dc_knowledge.yaml"}
SKILLS = {p.parent.name: p for p in ROOT.glob("*/SKILL.md")}
STAGE_ALLOWED = {"影像": {"影像", "全部"}, "治疗": {"治疗", "全部"}}

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_lesion_card", "description": "读取病灶卡和临床信息。",
        "parameters": {"type": "object", "properties": {"lesion_id": {"type": "string"}}, "required": ["lesion_id"]}}},
    {"type": "function", "function": {
        "name": "load_skill", "description": "加载一个 skill 的 SKILL.md。",
        "parameters": {"type": "object", "properties": {"name": {"type": "string", "enum": sorted(SKILLS)}}, "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "get_knowledge", "description": "按病种和阶段读取知识条目。影像阶段不返回病理条目。",
        "parameters": {"type": "object", "properties": {
            "disease": {"type": "string", "enum": list(KNOWLEDGE)},
            "stage": {"type": "string", "enum": list(STAGE_ALLOWED)}}, "required": ["disease", "stage"]}}},
    {"type": "function", "function": {
        "name": "query_rule_engine", "description": "返回该病灶的状态、候选方案、禁用清单、检查、鉴别诊断、需补充信息和固定语句。",
        "parameters": {"type": "object", "properties": {"lesion_id": {"type": "string"}}, "required": ["lesion_id"]}}},
    {"type": "function", "function": {
        "name": "zoom", "description": "返回病灶局部放大图的文件路径。",
        "parameters": {"type": "object", "properties": {"lesion_id": {"type": "string"}, "factor": {"type": "number"}}, "required": ["lesion_id"]}}},
    {"type": "function", "function": {
        "name": "get_exemplars", "description": "返回某个视觉问题（V-01 至 V-10）的本院图例文件路径。",
        "parameters": {"type": "object", "properties": {"question_id": {"type": "string"}}, "required": ["question_id"]}}},
]


def _lesion(case, lesion_id):
    return next(l for l in case["lesions"] if l["lesion_id"] == lesion_id)


def dispatch(name: str, args: dict, case: dict, image_path: str | None = None) -> str:
    if name == "get_lesion_card":
        out = {"case_clinical": case.get("clinical", {}), "lesion": _lesion(case, args["lesion_id"])}
    elif name == "load_skill":
        out = {"skill": SKILLS[args["name"]].read_text(encoding="utf-8")}
    elif name == "get_knowledge":
        items = yaml.safe_load((ROOT / KNOWLEDGE[args["disease"]]).read_text(encoding="utf-8"))
        ok = STAGE_ALLOWED[args["stage"]]
        out = {"chunks": [{"chunk_id": i["chunk_id"], "text": i["text_zh"]} for i in items if i["stage"] in ok]}
    elif name == "query_rule_engine":
        les = next(l for l in run_case(case)["lesions"] if l["lesion_id"] == args["lesion_id"])
        les = {k: v for k, v in les.items() if k != "facts"}
        out = les
    elif name == "zoom":
        out = {"image": _zoom(case, args["lesion_id"], args.get("factor", 2.5), image_path)}
    elif name == "get_exemplars":
        d = ROOT / "02_imaging_diagnosis/assets/exemplars" / args["question_id"]
        out = {"images": sorted(str(p) for p in d.glob("*.png"))}
    else:
        out = {"error": f"未知工具 {name}"}
    return json.dumps(out, ensure_ascii=False)


def _zoom(case, lesion_id, factor, image_path):
    if not image_path:
        return None
    from PIL import Image
    x1, y1, x2, y2 = _lesion(case, lesion_id)["bbox_xyxy"]
    pad_x, pad_y = (x2 - x1) * 0.25, (y2 - y1) * 0.25
    im = Image.open(image_path)
    crop = im.crop((max(0, x1 - pad_x), max(0, y1 - pad_y), min(im.width, x2 + pad_x), min(im.height, y2 + pad_y)))
    crop = crop.resize((int(crop.width * factor), int(crop.height * factor)))
    out = Path(image_path).with_name(f"{Path(image_path).stem}_{lesion_id}_zoom.png")
    crop.save(out)
    return str(out)


if __name__ == "__main__":
    case = json.loads((ROOT / "tests/cases/rc_rct.json").read_text(encoding="utf-8"))
    print(json.dumps([t["function"]["name"] for t in TOOL_SCHEMAS], ensure_ascii=False))
    print(dispatch("get_knowledge", {"disease": "radicular_cyst", "stage": "影像"}, case)[:200])
    print(dispatch("query_rule_engine", {"lesion_id": "L1"}, case)[:300])
