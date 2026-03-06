# Category Patterns Reference

This document defines the semantic patterns for existing directory categories in your paper library. The classifier uses these patterns to match papers to appropriate directories.

## Top-Level Categories (数字前缀目录)

### 01_Recsys/
**Description:** Recommender Systems - 推荐系统相关论文
**Keywords:** recommendation, recommender, recsys, ranking, ctr, click-through rate, user profile, personalization, collaborative filtering, content-based, hybrid recommendation, multi-task learning, multi-objective
**Subdirectories:**
- `Ranking_CTR/` - 排序学习、CTR预估、点击率预测
- `Retrieval/` - 召回、检索、embedding-based retrieval、dual-tower、two-tower
- `Sequence_UserModel/` - 序列建模、用户行为序列、user representation、Session-based
- `GenerativeRec_SemanticID/` - 生成式推荐、semantic identifiers、ID generation

### 02_IR_Search/
**Description:** Information Retrieval and Search Systems - 信息检索与搜索
**Keywords:** information retrieval, IR, search, query understanding, document ranking, passage retrieval, BM25, semantic search, query expansion
**Examples:** DPR, ANCE, RocketQA, BEIR

### 03_LLM/
**Description:** Large Language Models - 大语言模型
**Keywords:** large language model, LLM, transformer, GPT, BERT, T5, pre-training, fine-tuning, prompt, in-context learning, instruction tuning
**Subdirectories:**
- `Foundation_Reports/` - 基础模型技术报告（GPT系列、Claude、PaLM等）
- `Architecture_Attention_SSM/` - 架构、注意力机制、状态空间模型（SSM）、Mamba
- `Agents/` - 智能体、Agent、tool use、multi-agent systems

### 04_CV/
**Description:** Computer Vision - 计算机视觉
**Keywords:** computer vision, CV, image classification, object detection, segmentation, vision transformer, ViT, CNN, convolutional, image understanding
**Topics:** Vision Transformers, Contrastive Learning (SimCLR, MoCo), Visual Representation

### 05_Surveys/
**Description:** Survey Papers - 综述论文
**Keywords:** survey, review, comprehensive, overview, taxonomy, state-of-the-art, a survey on, a review of
**Subdirectories:**
- `LLM_CV/` - LLM和CV领域的综述
- `Misc/` - 其他主题综述

### 06_Systems/
**Description:** Systems and Infrastructure - 系统与基础设施
**Keywords:** distributed systems, big data, mapreduce, hadoop, spark, storage, database, streaming, message queue
**Subdirectories:**
- `Big_Data/` - 大数据系统（MapReduce, Bigtable, GFS等经典系统论文）

### 07_Books/
**Description:** Technical Books - 技术书籍
**Keywords:** book, textbook, guide, handbook, tutorial, learn, mastering
**Note:** 通常文件名包含 "by Author" 或出版社信息

### 08_ML_Foundation/
**Description:** Machine Learning Foundation - 机器学习基础
**Keywords:** machine learning, deep learning, neural network, optimization, regularization, curriculum learning, knowledge distillation, contrastive learning, self-supervised
**Subdirectories:**
- `NLP_Classic/` - NLP经典方法（FastText, Word2Vec等）
- `Training_Tricks/` - 训练技巧（Distillation, Curriculum Learning, etc.）
- `SSL_Contrastive/` - 自监督学习、对比学习
- `Geometry_Embedding/` - 几何嵌入（Hyperbolic Embeddings等）

### 09_? (预留)
**Description:** Reserved for future categories
**Note:** 如果检测到新的主要主题，建议使用 09_、10_ 等编号

## Pattern Matching Strategy

### Primary Matching (主匹配)
- 目录名中的数字和关键词直接对应
- 例如: `01_Recsys/` 匹配包含 "recommend" 或 "ctr" 关键词的论文

### Secondary Matching (次匹配 - 子目录)
- 在确定顶级目录后，进一步匹配子目录
- 例如: 确认是 Recsys 后，根据 "retrieval/recall/embedding" 细分到 `Retrieval/`

### Name Extraction Patterns (文件名解析)

标准年份-会议-标题格式:
```
2023-BART-Pretraining.pdf
2019-BERT-Pretraining.pdf
2020-ColBERT-Retrieval.pdf

提取:
- Year: 2020
- Model/Conference: ColBERT
- Topic hints: Retrieval
```

## Customization

To add new patterns, extend this file with:

```markdown
### New_Category/
**Description:** One-line description
**Keywords:** comma, separated, list, of, trigger, words
**Exclude:** words that indicate NOT this category
```

Then update the category_matcher.py to load these patterns.
