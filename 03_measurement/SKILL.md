---
name: cyst-measurement
description: 病灶测量与描述规范：像素到毫米的换算、部位与牙位的写法。写"影像所见"中的数值和部位时加载。
version: 1.0.0
review_status: RAM 第 1 轮评分稿
provenance: [03_measurement/params.yaml, K:RC-012]
intended_use: 影像报告阶段
---
# 规则

1. 数值只引用病灶卡，不自行估计。
2. 换算：毫米 = 像素 × PIXEL_SPACING_MM ÷ OPG_MAGNIFICATION（参数见 params.yaml）。PIXEL_SPACING_MM 为空时只写像素值，不写毫米。
3. 毫米值保留 1 位小数，前加"约"，如"最大径约 12.0 mm"。
4. 出现毫米值时，报告 statements 中加入 ST-MEASURE。
5. 部位写法：颌骨 + 侧别 + 区段 + 相关牙位（FDI），如"右侧上颌前牙区，11 根尖区"。
6. 牙位一律用 FDI 两位数编号。
7. 多个病灶按 L1、L2… 编号，与叠加图一致。

# 描述顺序

部位 → 形态（圆形/卵圆形/不规则）→ 大小 → 边界与边缘 → 与牙的关系 → 对邻牙和邻近结构的影响。

# 示例

- RC："右侧上颌前牙区 11 根尖区类圆形透射影，最大径约 12.0 mm，边界清楚，可见皮质化边缘，11 根尖位于透射区内。"（M:region、M:max_diameter_mm、V-01、V-02、M:apex_inside_lesion）
- DC："左侧下颌磨牙区 38 牙冠周围单房透射影，最大径约 18.0 mm，冠周间隙约 7.0 mm，附着于 38 釉牙骨质界，呈中央型。"（M:region、M:max_diameter_mm、M:pericoronal_width_mm、M:cej_offset_px、M:dc_type）
