# CRAG-Railway-Aide: 铁路标准纠正性检索增强生成系统

本项目是针对铁路行业标准（TB/T系列）深度定制的 **CRAG (Corrective Retrieval-Augmented Generation)** 复现实现。项目涵盖了从标准在线抓取、基于视觉大模型的文档解析、到具备自纠错能力的 RAG 问答全生命周期。

---

## 🛠 项目核心模块

### 1. 数据采集与预处理 (`doc_prepare/`)
针对铁路行业标准在线预览系统（hbba.sacinfo.org.cn）设计的自动化工具链：
- **`requst.py` (爬虫模块)**：
    - 自动化检索“铁路”相关现行标准。
    - 绕过 Referer 防盗链机制，逐页抓取标准预览图（PNG）。
    - 自动建立标准化文件夹结构，按页码排序存储原始图像。
- **`ocr.py` (MinerU 2.5 解析模块)**：
    - **模型选型**：部署 `MinerU2.5-2509-1.2B` 视觉语言模型（基于 Qwen2-VL）。
    - **深度解析**：利用 MinerU 的 `two_step_extract` 技术，精准识别复杂的铁路标准排版、公式、多级标题（1, 1.1, 1.1.1）及表格。
    - **结构化导出**：将多页图像合并转换为结构清晰、层次分明的 Markdown 文件，为后续切分提供高质量上下文。

### 2. CRAG 算法引擎 (`src/`)
严格遵循 **arXiv:2401.15884** 论文逻辑实现：
- **置信度评估器 (Evaluator)**：对检索到的 $k$ 个文档逐一打分，通过上阈值（Tu）和下阈值（Tl）判定置信区间。
- **纠错机制**：
  - `Correct`：本地知识细化（Refinement）。
  - `Incorrect`：全量触发网络搜索（Web Search）。
  - `Ambiguous`：本地知识与网络知识混合增强。

---

## 📂 文件结构

```text
railway_aide
├── doc_prepare/           # 数据准备阶段
│   ├── requst.py          # 爬虫：在线标准图片抓取
│   └── ocr.py             # 解析：MinerU 2.5 视觉解析转 Markdown
├── data/
│   ├── docs/              # 存放 MinerU 生成的高质量 MD 知识库
│   └── faiss_index/       # FAISS 向量索引
├── src/
│   ├── graph_agent.py     # CRAG 核心逻辑 (阈值评分、自纠错路由)
│   ├── rag_engine.py      # 检索引擎 (支持中文语义模型 shibing624)
│   └── __init__.py
├── main.py                # 交互入口 (支持 Standard RAG vs CRAG 对比)
├── seed_rag.py            # 向量库初始化
└── .env                   # 环境变量 (Kimi/Tavily API Keys)
```

---

## 🚀 快速启动

### 1. 文档抓取与解析
```bash
# 1. 抓取标准图片 (默认关键词: 铁路)
python doc_prepare/requst.py

# 2. 调用 MinerU 2.5 进行视觉解析 (需配置本地模型路径)
python doc_prepare/ocr.py
```

### 2. 构建向量库
确保使用中文增强的 Embedding 模型（如 `shibing624/text2vec-base-chinese`）：
```bash
python seed_rag.py
```

### 3. 开启对比对话
```bash
python main.py
```

---

## 📈 为什么选择 CRAG + MinerU？

| 痛点 | 解决方案 | 效果 |
| :--- | :--- | :--- |
| **PDF 表格/公式解析难** | **MinerU 2.5** | 保持了铁路标准中参数表和层级标题的完整语义。 |
| **检索到无关文档** | **CRAG Evaluator** | 自动过滤掉前言、目录等噪音，判定置信度。 |
| **知识库未覆盖/时效性** | **Corrective Web Search** | 当本地标准库不足时，自动触发 Tavily 联网纠错。 |


## 🔗 参考引用
- **CRAG Paper**: [arXiv:2401.15884](https://arxiv.org/pdf/2401.15884)
- **MinerU**: [OpenDataLab/MinerU](https://github.com/opendatalab/MinerU)
- **数据来源**: [国家标准化管理委员会铁路标准在线阅读](https://hbba.sacinfo.org.cn/)

