"""由规则表导出 RAM 评分表（CSV，Excel 可直接打开）。
每行 = 一个"情景 × 方案"；专家在 E1–E9 列填 1–9 分。阈值行单独评分。
用法：python engine/export_ram_form.py ram_form.csv
"""
import csv
import sys
import yaml
from rule_engine import CATALOG, ROOT, RULES

rows = []
for r in RULES:
    if not r.get("recommend"):
        continue
    scen = "；".join(c["text"] for c in r.get("when", []))
    if r.get("any"):
        scen += ("；" if scen else "") + "（" + " 或 ".join(c["text"] for c in r["any"]) + "）"
    for rec in r["recommend"]:
        option = CATALOG["treatments"][rec["tx"]]["name"] + (f"（{rec['condition']}）" if rec.get("condition") else "")
        rows.append([r["id"], r["class"], r["title"], scen, rec["tx"], option, rec["ram"]] + [""] * 9)
for k, v in yaml.safe_load((ROOT / "03_measurement/params.yaml").read_text(encoding="utf-8"))["params"].items():
    if v["value"] is not None and k not in ("OPG_MAGNIFICATION",):
        rows.append([f"T-{k}", "阈值", k, v["basis"], "", f"取值 {v['value']} {v['unit']}", "待评"] + [""] * 9)
header = ["规则编号", "类别", "情景名称", "情景条件", "方案编号", "方案", "当前分类"] + [f"E{i}" for i in range(1, 10)]
with open(sys.argv[1] if len(sys.argv) > 1 else "ram_form.csv", "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows([header] + rows)
print(f"已导出 {len(rows)} 行")
