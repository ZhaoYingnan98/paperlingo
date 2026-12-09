# PaperLingo

PaperLingo 是一个本地运行的英文论文阅读环境。它把一篇论文拆成五类可学习的语言对象——词汇、词伙、句型、篇章结构、写作风格——并保留每一条目的原文出处。

面向需要以英文阅读和写作的研究者。对跨学科研究者尤其有用：进入一个新领域时，术语、搭配和论证惯例往往比语法更构成障碍。

![阅读界面](docs/screenshot-reading.png)

## 功能

| | 内容 |
| --- | --- |
| 词汇 | 按通用频率、学科相关性与出现次数排序，附 CMU 美式音标、中文释义、考试标签与原文例句 |
| 词伙 | n-gram 语块、动词+介词、形容词+名词三类，均回链原文 |
| 句型 | 45 个学术句型框架，逐句匹配，标注修辞功能并给出可替换骨架 |
| 结构 | 章节树与段落修辞功能：背景、缺口、目的、方法、结果、解释、局限、意义 |
| 风格 | 句长、名词化、被动、模糊限制、引用密度；输出可直接复用的风格提示词 |
| 生词本 | 收藏与已掌握跨文献汇总，支持搜索、朗读与 CSV 导出 |
| 导出 | Anki CSV、Markdown 精读笔记、风格提示词 |

结构页把每一节拆成核心观点、论据与反驳，并给出全篇的修辞动作分布。

![章节结构](docs/screenshot-structure.png)

## 运行

需要 Python 3.9 及以上，无第三方依赖（pypdf 已内置）。

```bash
git clone https://github.com/ZhaoYingnan98/paperlingo.git
cd paperlingo
python app.py
```

Windows 可双击 `start.bat`。浏览器打开 `http://127.0.0.1:8765`，导入 PDF。

单篇论文首次解析约 2–5 秒。

## 研究用途

同一套解析管线可以批量处理论文语料，输出章节级数据集，用于计算社会科学、科学学或语料库研究：

```bash
python research/batch.py papers/ --out research/out/corpus.csv
python research/batch.py papers/ --sections --out research/out/corpus.csv
```

论文级字段包括修辞动作分布、句长、名词化、被动、模糊限制、引用密度与高频术语；`--sections` 额外输出每节的主题句、论据类型与关键词。字段定义与效度说明见 [`research/README.md`](research/README.md)。

## 方法

1. pypdf 读取内容流，按坐标重建行、段落与标题
2. 分句，处理 `e.g.`、`et al.` 与引用年份
3. 词频、通用频率表、考试标签与学术动词加权
4. n-gram 语块、动词+介词、形容词+名词
5. 45 个句型框架逐句匹配
6. 章节先验与线索词结合，判断段落修辞功能
7. 统计风格指标，生成仿写提示词

## 局限

- 扫描件无文字层，需先 OCR
- 双栏排版依赖 PDF 内容流顺序，个别出版社可能串行
- 修辞动作由线索词与章节位置启发式判定，适合阅读提示，不构成研究结论
- 中文释义不随仓库分发（来源授权不明）；需要时运行 `tools/fetch_sources.py` 与 `tools/build_data.py`

## 数据与隐私

PDF 仅保存在本机 `library/`。程序不联网、不调用外部 API、不收集数据；朗读使用系统自带语音。

## 引用

仓库包含 `CITATION.cff`。打 release 后可在 Zenodo 获得 DOI。

## License

MIT。第三方组件与数据来源见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## 致谢

[pypdf](https://github.com/py-pdf/pypdf) · [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) · [ECDICT](https://github.com/skywind3000/ECDICT) · [mahavivo/english-wordlists](https://github.com/mahavivo/english-wordlists)
