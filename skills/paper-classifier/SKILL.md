---
name: paper-classifier
description: 批量自动分类学术论文PDF文件的智能工具。分析PDF文件名和内容（摘要/introduction），结合现有目录结构模式，智能推荐分类目录并执行移动操作。支持置信度评分、多选项建议、新目录创建，并完整记录分类日志。
---

# Academic Paper Classifier

## Overview

这是一个专门为学术论文库设计的自动分类工具，能够智能地将散落在根目录的PDF论文文件整理到合适的子目录中。它通过分析论文标题和内容摘要，结合你现有的分类体系（如 01_Recsys/、02_IR_Search/、03_LLM/ 等），自动识别论文主题并执行分类操作。

## When to Use This Skill

使用此技能的场景包括：
- 批量下载论文后需要一次性整理归类
- 根目录积累了未分类的PDF文件
- 建立新的论文分类体系时需要智能推荐
- 希望自动化论文管理工作流

## Workflow Decision Tree

```mermaid
flowchart TD
    Start[开始: 扫描根目录PDF] --> Analyze[分析每个PDF文件]
    Analyze --> Extract[提取标题 + 读取摘要]
    Extract --> Match[匹配现有目录模式]

    Match --> HighConfidence{置信度 ≥ 0.8?}
    HighConfidence -->|是| Auto[自动移动到推荐目录]
    HighConfidence -->|否| Suggest[提供多选项+置信度]

    Suggest --> User{用户确认?}
    User -->|选择选项| Move[执行移动操作]
    User -->|拒绝所有| Skip[跳过该文件]
    User -->|创建新目录| NewDir[创建并移动到新目录]

    Auto --> Log[记录操作日志]
    Move --> Log
    Skip --> Next{还有未处理文件?}
    NewDir --> Log
    Log --> Next

    Next -->|是| Analyze
    Next -->|否| Complete[完成批量处理]
```

## Quick Start

最简单的用法是批量处理当前目录所有PDF文件：

```bash
# Claude Code CLI中使用
# 只需告诉我: "请帮我分类根目录的所有PDF文件"

# 或直接调用技能
classify_papers.py --dir . --log organize_log_$(date +%Y-%m-%d).jsonl
```

## Core Capabilities

### 1. Intelligent Topic Detection

提取PDF信息进行分析：
- **文件名解析**: 识别年份、会议/期刊、关键词
- **内容摘要读取**: 提取前3页的introduction和abstract部分
- **主题关键词识别**: 使用LLM理解或关键词匹配（Recsys、NLP、CV、IR等）

### 2. Existing Directory Pattern Matching

自动分析你的目录结构：
```python
# 示例: 检测现有分类模式
01_Recsys/
   Ranking_CTR/       → CTR预测、排序学习
   Retrieval/         → 召回、embedding检索
   Sequence_UserModel/ → 序列建模、用户画像
02_IR_Search/         → 信息检索、搜索系统
03_LLM/               → 大语言模型、Transformer
04_CV/                → 计算机视觉
08_ML_Foundation/     → 机器学习基础
```

### 3. Confidence-Based Recommendations

为每个PDF文件提供多个分类选项：

```
文件: 2020-ColBERT- Efficient and Effective Passage Search via Contextualized Late Interaction over BERT.pdf

推荐选项:
1. 01_Recsys/Retrieval/  [置信度: 0.95] ✓
   - 理由: ColBERT是经典的embedding召回模型，检索任务

2. 02_IR_Search/         [置信度: 0.75]
   - 理由:  Passage检索属于信息检索范畴

3. 01_Recsys/Ranking_CTR/ [置信度: 0.30]
   - 理由:  可能涉及reranking阶段

请选择 (1/2/3/skip/new):
```

### 4. Smart New Directory Creation

当无法匹配现有目录时，自动建议新分类：

```
无法找到合适的现有目录。

建议新建目录:
A) 新主题: Graph_Neural_Networks/  (基于GNN论文)
B) 新主题: Reinforcement_Learning/  (基于强化学习方法)
C) 子目录扩展: 01_Recsys/Graph_Enhanced/  (在Recsys下创建子类)

请选择 (A/B/C/skip):
```

### 5. Comprehensive Logging

所有操作记录到JSON Lines格式日志：

```json
{"timestamp": "2026-02-03T21:30:00", "action": "moved", "file": "2020-ColBERT.pdf", "source": ".", "target": "01_Recsys/Retrieval/", "confidence": 0.95, "reason": "ColBERT is a dense retrieval model for passage search", "mode": "auto"}
{"timestamp": "2026-02-03T21:31:00", "action": "created_dir", "path": "09_GNN/", "reason": "Detected new topic: Graph Neural Networks"}
{"timestamp": "2026-02-03T21:32:00", "action": "skipped", "file": "unclear-paper.pdf", "reason": "user_choice"}
```

## Detailed Usage

### Batch Processing (批量处理)

```python
# 使用主脚本处理所有PDF
python3 scripts/classify_papers.py \
    --source-dir . \
    --log papers_organize_$(date +%Y-%m-%d).jsonl \
    --auto-threshold 0.85 \
    --dry-run  # 预览不执行
```

**参数说明:**
- `--source-dir`: PDF文件所在目录（默认当前目录）
- `--log`: 日志文件路径（默认自动生成）
- `--auto-threshold`: 自动执行置信度阈值（默认0.8）
- `--dry-run`: 只显示建议，不实际移动文件
- `--create-new-dir`: 允许自动创建新目录（需用户确认）

### Interactive Mode (交互模式)

当置信度低于阈值时，自动进入交互模式：
- 显示所有推荐选项和置信度
- 用户输入选择或跳过
- 支持创建新目录的子选项

### Manual Classification (手动模式)

对单个文件进行分类：

```python
python3 scripts/classify_papers.py \
    --file "specific-paper.pdf" \
    --show-recommendations
```

## Configuration

分类逻辑基于两个参考文档：

### Category Patterns (category_patterns.md)

定义现有目录的语义模式和关键词映射，用于快速匹配。

### Confidence Rules (confidence_rules.md)

置信度计算规则：
- 关键词匹配强度
- 内容分析深度
- 历史决策学习

## Resources

This skill includes specialized resource directories:

### scripts/

核心执行脚本：

- **`classify_papers.py`**: 主入口，协调整个工作流
- **`pdf_analyzer.py`**: PDF内容提取和文本分析
- **`category_matcher.py`**: 目录模式匹配和推荐生成
- **`logger.py`**: 操作日志记录和报告生成

### references/

参考文档：

- **`category_patterns.md`**: 现有分类体系的语义映射
- **`confidence_rules.md`**: 置信度评估算法和阈值

### assets/

空目录，可用于存储：
- 自定义分类模式配置文件
- 第三方NLP模型文件
- 停用词表和领域词典

## Implementation Notes

### PDF Content Extraction

使用 `pypdf2` 或 `pdfplumber` 提取文本，优先读取：
1. 第一页（通常包含标题、作者、摘要）
2. 目录页
3. Introduction章节（如果可识别）

### Handling Edge Cases

- **无文本PDF**: 仅基于文件名分类，置信度降低
- **扫描版PDF**: 提示用户手动分类
- **多主题论文**: 选择最匹配的主类别，记录次要主题
- **同名文件**: 检测到冲突时询问用户是否覆盖

### Safety Guarantees

- 所有移动操作先显示预览，用户确认后执行
- `--dry-run` 模式允许零风险测试
- 日志完整记录所有操作，便于回滚
- 不会覆盖现有文件（重名时添加后缀）

## Examples

### Example 1: Clear Classification

```
输入: 2023-BART- Denoising Sequence-to-Sequence Pre-training for Natural Language Generation.pdf

分析:
- 文件名包含 "BART" (知名NLP模型)
- 内容摘要提到 "sequence-to-sequence", "denoising autoencoder"

推荐: 03_LLM/Architecture_Attention_SSM/  [置信度: 0.92]
操作: 自动执行
```

### Example 2: Ambiguous Paper

```
输入: 2022-Hybrid-Recommendation-Systems-A-Survey.pdf

分析:
- 综述论文，覆盖推荐系统多个子领域
- 涉及CF、Content-based、Hybrid方法

推荐选项:
1. 01_Recsys/                          [置信度: 0.65]
2. 05_Surveys/                         [置信度: 0.70]
3. 01_Recsys/Surveys/ (需创建)         [置信度: 0.60]

用户选择: 2 (05_Surveys/)
操作: 移动到 05_Surveys/Recsys_Survey.pdf
```

### Example 3: New Topic Discovery

```
输入: 2023-Federated-Learning-for-Recommendation.pdf

分析:
- 联邦学习 + 推荐系统
- 现有目录无联邦学习分类

推荐:
- 创建新目录: 10_Federated_Learning/
  或子目录: 01_Recsys/Federated/

用户选择: 创建 01_Recsys/Federated/
操作: 创建目录并移动文件
```

## Best Practices

1. **首次运行**: 先使用 `--dry-run` 预览所有建议
2. **置信度阈值**: 根据数据集特点调整 `--auto-threshold`
3. **日志审查**: 每次批量处理后检查日志文件
4. **模式定制**: 编辑 `references/category_patterns.md` 自定义分类规则
5. **渐进式**: 先处理少量文件验证准确性，再批量执行

## Troubleshooting

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| PDF无法读取文本 | 扫描版或加密PDF | 手动分类或使用OCR工具预处理 |
| 置信度过低 (<0.3) | 文件名信息不足 | 使用 `--auto-threshold 0.3` 降低阈值或检查内容 |
| 误分类到错误目录 | 分类模式不完整 | 更新 `category_patterns.md` 添加领域关键词 |
| 磁盘空间不足 | 大量PDF复制操作 | 使用 `--dry-run` 验证后再执行，或清理临时文件 |

## Future Enhancements

Potential improvements for future versions:
- 学习用户手动分类决策，优化推荐算法
- 支持从PDF元数据（作者、会议、关键词）提取信息
- 集成bibtex数据库进行论文去重
- 可视化分类报告（饼图、热力图）
- Web界面交互模式
- 自动重命名文件（标准化格式: 年份-会议-标题）
