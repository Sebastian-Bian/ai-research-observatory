# 来源、筛选与同步

[自动源清单](../data/sources.json) · [人工查阅入口](../data/manual.json) · [同步状态和候选题录](../data/inbox.json) · [采集脚本](../tools/collect.py)

自动题录用于发现线索。读到感兴趣的结果，先核对原文、版本和发布日期，再查方法、对照试验与局限。公司发布、预印本、正式论文和软件版本的证据性质各不相同。人工查阅入口里的会议和机构需单独访问。

## 48 个自动入口

| 来源组 | 主要入口 | 阅读时留意 |
| --- | --- | --- |
| 模型与实验室 · 15 | [OpenAI](https://openai.com/news/)、[Anthropic 新闻](https://www.anthropic.com/news) 与 [研究](https://www.anthropic.com/research)、[DeepMind](https://deepmind.google/blog/)、[DeepSeek 更新日志](https://api-docs.deepseek.com/updates/)、Kimi、Mistral、Runway、Stability AI、ElevenLabs 等 | 同一系列可能出现预告、正式发布、系统卡、接口开放和案例文章。核对具体版本、可用范围与原始评测。 |
| 工程与开源 · 10 | [Anthropic Engineering](https://www.anthropic.com/engineering)、Hugging Face、NVIDIA、AWS、PyTorch，以及 [Qlib](https://github.com/microsoft/qlib/releases)、Chronos、TimesFM、SGLang、Transformers 的版本记录 | 查看版本差异和兼容条件。软件更新与模型训练突破分开读。 |
| 论文与会议 · 11 | arXiv 的 cs.AI、cs.LG、cs.CL、cs.CV、cs.SD、cs.RO、stat.ML 和题名含 time series 的查询，[Hugging Face Daily Papers](https://huggingface.co/papers)、Nature Machine Intelligence、AAAI 论文集 | arXiv 和社区推荐可早于审稿。推荐热度不能证明质量，正式接收与评审意见可回到会议官网查。 |
| 金融与经济 · 12 | [arXiv q-fin](https://arxiv.org/list/q-fin/recent)、美联储、BIS、欧洲央行、NBER，以及 Quantitative Finance、SIAM Journal on Financial Mathematics、JF、JFE、RFS、JFEC、International Journal of Forecasting | 先看方法是否与 AI 有关，再看是否真正涉及交易、定价或其他金融任务。工作论文可能大幅修订。 |

清单中 `id` 用于程序和局部同步，`url` 用于取数，`home` 是人工查阅入口。不同栏目可能属于同一家机构。

## AI × QF 怎样进入筛选结果

1. 金融与经济来源及时间序列检索先过 AI 条件。标题中出现 AI 或人工智能的英文全称，或题名、摘要中出现机器学习、语言模型、强化学习、深度对冲、神经网络、树模型等具体方法才进入候选。单提随机扩散或常规期权定价不够。
2. 用[分类表](../data/taxonomy.json)区分来源、内容种类、模态、技术主题和金融任务。优先看题名，必要时查摘要线索。通用 AI 来源仅凭预测、时序或评测词不会打金融标签。摘要中的金融任务还需金融领域词或多个市场相关用词佐证。
3. 明确任务可跨类。例如一篇以财报预测股票收益的研究可以同时进入“研报与财报”和“因子与预测”。明确金融领域、尚无细分任务的部分候选会进入“研究工具”，这里也包含 Qlib 版本记录。通用时序库本身只标时序。
4. 标签是关键词生成的阅读提示。标题含糊、缺失摘要、论文仅在附录评测金融数据时可能漏检。摘要也可能只在相关工作中提到某任务。看到“交易与执行”时，核对测量的是读图、预测、模拟委托还是真实成交。检查时间切分、时点可得数据、回看偏差、成本和样本外验证后再判断可用性。

## 数据口径与局限

- 新闻优先读取 RSS 或 Atom。缺少稳定订阅的官网从同一条目匹配标题、链接与日期，DeepSeek 用更新日志同一日期下的小节锚点。只保存公开题录、规则标签和同步状态。用于筛选的摘要、页面正文及软件发布说明不写入快照。作者可能缺失或截短。
- [arXiv API](https://info.arxiv.org/help/api/user-manual.html) 按提交时间取最近一页。q-fin 取最多 200 条，时间序列取 100 条，其他分类取 60 至 100 条。[Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) 按元数据创建时间取每刊最近 40 条，NBER 取 100 条并筛工作论文。期刊批量登记和漏跑期间高频更新可能造成缺口。其他订阅与官网只覆盖上游当前可见列表。
- `date` 采用来源给出的日期，arXiv 用首发时间，Crossref 优先在线发表日期。只知道年份或月份时保留该精度。排除无法核实日期、未来日期和早于当前 UTC 年份减二的新增记录。`seen` 是在当前保留窗口内首次收录的 UTC 时间。`updated` 是最近一次程序运行生成快照的时间，局部刷新后各源时间仍可能不同。
- 用规范化链接识别重复项，同一 arXiv 编号的修订共享 ID，优先保留 q-fin 来源。DeepSeek 同一页不同锚点分别保留。预印本与正式期刊版链接可能不同，比较时要看作者、题名和版本。构建站点时还会去掉与研读卡重复的内容。
- 每个来源滚动保留最近一批。q-fin 与时序检索各最多 180 条，其他 arXiv 分类各 125 条，其他金融与经济来源及 OpenAI 各 80 条，其余各 45 条。旧条目在新结果中消失时仍可能保留，直至被较新的题录挤出。请在源站确认撤稿、更正和功能下线。

## 同步与排查

在项目根目录使用 Python 3 和 curl。以下命令依次演示全量刷新、指定来源刷新和离线测试。

```sh
python3 tools/collect.py
python3 tools/collect.py --only openai claude-news ax-q-fin
python3 -m unittest discover -s tests -p 'test_collect.py'
```

- 单次最多同时访问 6 个不同主机，同主机串行，arXiv 请求间隔至少 3.2 秒。curl 连接超时 9 秒、单次总时限 35 秒、响应上限 10 MB。失败来源在首轮结束后等待 4 秒重试一次。
- `status` 下的 `checked` 是本次检查时间，`success` 是最近成功时间，`ok` 表示是否成功读取并解析该来源，`count` 是本次筛选及单源截断后的数量，尚未跨源去重。成功且数量为零一般表示当前窗口没有符合条件的记录。
- 失败源保留历史记录与上次成功时间。`HTTP 429` 表示需降低频率，`curl 28` 表示超时，`ValueError` 可能是页面结构变化或无法提取有效条目。先用 `home` 核对官网，再用 `--only` 单独复查。所有所选来源均失败时，脚本在写入失败状态后以非零状态退出。
