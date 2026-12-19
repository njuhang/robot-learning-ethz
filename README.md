# ETH Robot Learning 2026｜中文精校讲稿与课程幻灯片

本仓库整理 ETH Zürich《Robot Learning: From Fundamentals to Foundation Models》的 11 份主课字幕。主讲 Oier Mees，课程导师 Marc Pollefeys。

[课程官方页面](https://cvg.ethz.ch/lectures/Robot-Learning/) · [幻灯片收集来源：SRA VJTI Robotics Study Group](https://sravjti.in/robotics-study-group/) · [讲稿目录](content/README.md) · [校验记录与待核实事项](content/_audit/REVIEW.md)

讲稿以用户提供的英文字幕为主，逐段清理口头语、重复及无意义现场互动，整理成带时间戳的中文结构化讲稿。保留课程讲解、例子、推导、实验条件和实质问答；专有名词保留英文注释。字幕、幻灯片或原始论文冲突时，在文末列出校注，不把猜测当作原话。

没有进行音视频听校。Lecture 9–11 按原字幕文件与 YouTube 标题编号 9–11 组织，并统一标注原课课件／开场口述编号（第 10–12 讲），不代表补录了缺失的课程或嘉宾讲座。

## 课程内容

| Lecture | 原课课件／口述 | 中文精校讲稿 | 幻灯片 PPTX | 页数 |
|---|---|---|---:|---:|
| 1 | 第 1 讲 | [机器人学习导论](content/lecture-1.md) | [Introduction](pptx/week-01-introduction.pptx) | 44 |
| 2 | 第 2 讲 | [机器人控制与马尔可夫决策过程](content/lecture-2.md) | [Control and MDPs](pptx/week-02-control-and-mdps.pptx) | 46 |
| 3 | 第 3 讲 | [模仿学习](content/lecture-3.md) | [Imitation Learning](pptx/week-03-imitation-learning.pptx) | 45 |
| 4 | 第 4 讲 | [强化学习 I：价值函数与 Q 学习](content/lecture-4.md) | [Reinforcement Learning I](pptx/week-04-reinforcement-learning-i.pptx) | 45 |
| 5 | 第 5 讲 | [强化学习 II：策略梯度与演员—评论家](content/lecture-5.md) | [Reinforcement Learning II](pptx/week-05-reinforcement-learning-ii.pptx) | 36 |
| 6 | 第 6 讲 | [机器人生成模型](content/lecture-6.md) | [Generative Models](pptx/week-06-generative-models.pptx) | 39 |
| 7 | 第 7 讲 | [序列建模与 Transformer](content/lecture-7.md) | [Sequence Modeling](pptx/week-07-sequence-modeling.pptx) | 39 |
| 8 | 第 8 讲 | [世界模型](content/lecture-8.md) | [World Models](pptx/week-08-world-models.pptx) | 55 |
| 9 | 第 10 讲 | [通用机器人策略](content/lecture-9.md) | [Generalist Policies](pptx/week-09-generalist-policies.pptx) | 59 |
| 10 | 第 11 讲 | [具身推理与测试时计算扩展](content/lecture-10.md) | [Embodied Reasoning](pptx/week-10-embodied-reasoning.pptx) | 57 |
| 11 | 第 12 讲 | [前沿、开放问题与研究方法](content/lecture-11.md) | [Frontiers](pptx/week-11-frontiers.pptx) | 50 |

共 11 份中文讲稿、11 份原字幕、11 个 PPTX、515 页幻灯片。PPTX 每页为一张原图，采用 16:9 版式；文字不是可单独编辑的文本框，可在 PowerPoint / WPS 中删页或调整整图。

## 文件组织

- [content/](content/)：每讲独立的中文精校 Markdown，及阅读目录。
- [transcription/](transcription/)：原始英文字幕，保留原始字节，未覆盖清洗。
- [pptx/](pptx/)：课程幻灯片。
- [slide-picture/](slide-picture/)：对应的原始幻灯片图片，用于核对讲稿及验证 PPTX。
- [scripts/](scripts/)：原有幻灯片获取／生成脚本，以及字幕覆盖、Markdown 与 PPTX 校验工具。
- [content/_audit/](content/_audit/)：原字幕 SHA-256 基线、逐段正文映射、校验结果与编辑说明。临时联系表和预览不纳入仓库。

讲稿中的 HTML 注释记录每组文字对应的字幕时间戳，正常 Markdown 阅读时不显示。它们支持回溯，不构成单独的语义正确性证明。

## 复核与重新生成

字幕与 Markdown 校验仅需 Python 3：

~~~bash
python scripts/audit_transcripts.py
python scripts/validate_markdown.py
~~~

PPTX 校验与重建需要额外依赖：

~~~bash
python -m pip install -r scripts/requirements.txt
python scripts/verify_pptx.py
~~~

校验逐页检查数量、页面尺寸、单图结构、嵌入图片与源图 SHA-256 一致性以及布局。已保存的 [PPTX 验证结果](content/_audit/pptx-verification.json) 对应本次交付文件。

如需根据现有图片重新生成 PPTX：

~~~bash
python scripts/build_pptx.py
~~~

如需重新抓取来源网站的图片和清单：

~~~bash
python scripts/fetch_slides.py
~~~

抓取和重建会写入相应文件；日常复核只运行两个文本校验脚本与 PPTX 校验脚本即可。不要重新生成原字幕基线来掩盖来源变化。

## 来源与内容边界

本仓库是课程资料的中文学习整理，并非 ETH 官方中文译稿。原课程、幻灯片、演示和论文的权利属于各自权利人；本仓库未对第三方资料另行授予许可。课程评价、项目时间和技术趋势均按授课时上下文理解，未用后来资料替换原有论点。

整理与核验日期：2026-09-13 至 2026-09-14。具体疑点、明确纠错与校验方法见[编辑复核记录](content/_audit/REVIEW.md)。
