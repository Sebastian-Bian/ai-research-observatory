# AI Atlas · 人工智能前沿与量化金融

[前沿总览](https://sebastian-bian.github.io/ai-research-observatory/) · [AI × QF](https://sebastian-bian.github.io/ai-research-observatory/#qf) · [模型发布](https://sebastian-bian.github.io/ai-research-observatory/#models) · [研究文库](https://sebastian-bian.github.io/ai-research-observatory/#library) · [信息源](https://sebastian-bian.github.io/ai-research-observatory/#sources) · [全领域 RSS](https://sebastian-bian.github.io/ai-research-observatory/feed.xml) · [金融 RSS](https://sebastian-bian.github.io/ai-research-observatory/qf.xml)

AI Atlas tracks AI releases, research, systems, evaluations, industry news and governance. Chinese-language reviews connect primary sources with a baseline, a limitation and a practical test, with a focus on quantitative finance.

看到模型升级，先问哪些输入、训练过程、推理资源或工具发生了变化。看到金融应用，再追问当时能看到什么数据、对照是否公平、改善能否延续到实际决策。

## 用十分钟读一条进展

1. 用两分钟扫[近七天](https://sebastian-bian.github.io/ai-research-observatory/#library?when=7&order=date)，分清已研读内容和自动题录。按 `/` 搜索，中英文关键词之间用空格。
2. 用五分钟打开一篇研读，先看比较口径，再跳转原文核对表格或版本说明。可将三篇材料[并排对照](https://sebastian-bian.github.io/ai-research-observatory/#compare)。
3. 用三分钟写下一个能推翻主张的实验。收藏、勾选、已读和笔记只保存在当前浏览器，在[我的收藏](https://sebastian-bian.github.io/ai-research-observatory/#saved)导出 JSON 备份。清理网站数据会删除本机记录。

## 第一次从这里开始

| 想知道什么 | 从哪里读起 | 要核查的差别 |
| --- | --- | --- |
| 金融模型为何改变排名 | [同一论文，两种夏普率口径](https://sebastian-bian.github.io/ai-research-observatory/#read/financial-world-models) | 在交互图中切换表 3、表 4，检查仓位平均、收益频率和跨年合并。[原文附录 C](https://arxiv.org/html/2612.41421v1#A3.T3) |
| 股票预测能否带来可执行的交易 | [从因子到成交](https://sebastian-bian.github.io/ai-research-observatory/#compare?with=factor-llm,equity-constraints,queue-position) | 公式有效性、组合约束和排队成交各需要怎样的实验 |
| 模型进步还是检索变好 | [财报工作流](https://sebastian-bian.github.io/ai-research-observatory/#compare?with=finance-search,claude-finance,numerical-grounding) | 同一模型更换索引、拆分任务、核对数字及出处 |
| 定价更准能否降低风险 | [期权与对冲](https://sebastian-bian.github.io/ai-research-observatory/#compare?with=neural-deamericanisation,neural-tree,deep-hedging) | 拟合报价、无套利与对冲损益需要各自的检验 |
| 模型性能怎样产生 | [训练顺序](https://sebastian-bian.github.io/ai-research-observatory/#compare?with=training-stages,distillation-order,synthetic-warmup) · [模型与推理](https://sebastian-bian.github.io/ai-research-observatory/#compare?with=gpt-63-astra,claude-56,gemini-4-neon) | 训练阶段、推理预算和执行框架分别决定什么 |
| 视觉和视频有什么变化 | [图像生成](https://sebastian-bian.github.io/ai-research-observatory/#models?tasks=图像生成) · [视频生成](https://sebastian-bian.github.io/ai-research-observatory/#models?tasks=视频生成) · [视频理解](https://sebastian-bian.github.io/ai-research-observatory/#models?tasks=视频理解) | 区分输入与输出，核对时长、分辨率和计价单位 |

## 收录与研究规范

- **自动题录**来自 [48 个采集入口](data/sources.json)，另整理了 [36 个手查入口](data/manual.json)。不同入口可能来自同一机构。GitHub Actions 计划每四小时在第 41 分刷新，可能延迟。页面按 UTC+8 显示快照时间，超过 12 小时提示延迟。重新加载网页获取新数据。[同步日志](https://github.com/Sebastian-Bian/ai-research-observatory/actions/workflows/atlas.yml)与[收录范围和遗漏](docs/sources.md)可查。
- **精选研读**以公开原始资料为依据，由 AI 辅助整理。初版 53 篇，其中正文关键位置 29 篇，技术文档 7 篇，发布公告 14 篇，仅摘要 3 篇。数字来自标注材料，尚未独立复现实验。初版有 22 篇直接讨论金融数据、市场或业务，24 篇提出可验证的迁移假设，另 7 篇专注通用技术。
- **定期研读**由维护者本机的 Codex 任务在北京时间每周一、三、五 10:15 执行，优先 AI × QF，有合格材料才发布。GitHub 工作流负责采集、测试和部署。克隆仓库不会复制本机研读任务。
- **阅读方法**见[分类与核查手册](docs/method.md)。[七类金融任务](data/desks.json)给出对照、指标和停止条件。需要补原理时可回到 [Frontier AI Lab](https://github.com/Sebastian-Bian/frontier-ai-lab) 的课程和 CPU 实验，核对金融基础时可到 [Quant Atlas](https://sebastian-bian.github.io/quant-research-observatory/)。

## 本地运行

构建与离线测试使用 Python 3.11 以上的标准库。刷新题录另需 curl，检查网页脚本语法需要 Node.js。

```sh
python3 -m unittest discover -s tests -v
python3 tools/build.py
node --check site/art.js
node --check site/app.js
python3 -m http.server 8000 --bind 127.0.0.1 -d dist
```

打开 [本地网站](http://127.0.0.1:8000/) 或直接双击生成的 `dist/index.html`。本地与线上浏览器记录相互独立。更新公开快照可运行 `python3 tools/collect.py`，再重新构建。

公开内容只供学习与研究训练。来源可能修订，自动分类可能误判。金融研究结果不构成投资建议。
