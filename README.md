# 社会科学论文插图制图与校验

这个 Skill 用于社会科学论文插图的选型、绘制、修改和校验，适用于统计图、流程图、理论框架图、网络图、地图及科研照片。它覆盖成品尺寸、字体、色板、图题图注和投稿文件交付。

## 安装

将 [`social-science-paper-figures`](skills/social-science-paper-figures/) 整个目录复制到所用工具的 Skill 目录。[`SKILL.md`](skills/social-science-paper-figures/SKILL.md) 是技能入口。

## 使用

1. 告诉代理你希望选图、制图、返工还是校验已有图件。制图时明确图件语种（中文或英文）、成品宽度（70 或 140 mm）及来源。可以用 [制图输入模板](skills/social-science-paper-figures/assets/figure-input.yaml) 整理材料。
2. 按图型提供材料。统计图提供数据和样本量，示意图提供框名与连线关系，照片提供原始图像。
3. 按 [交付清单](skills/social-science-paper-figures/references/delivery.md#交付清单) 核对文件。数据图和示意图交付矢量 PDF 与 SVG，照片交付 TIFF。逐项记录校验结果可使用 [校验报告模板](skills/social-science-paper-figures/assets/validation-report.md)。

## 随附脚本

- [色板解析](skills/social-science-paper-figures/scripts/resolve_palette.py) 根据色板编号查取固定色值。
- [交付文件检查](skills/social-science-paper-figures/scripts/check_figure_files.py) 检查文件名、图面尺寸和 TIFF 属性。检查矢量文件需要 `pypdf`，检查照片需要 Pillow。
