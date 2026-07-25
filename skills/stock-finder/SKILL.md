---
name: stock-finder
description: 宏观驱动型美股量化策略筛选系统。当用户需要生成美股投资策略报告、筛选低估股票、进行宏观基本面与量化结合分析时使用。触发词包括 /stock-finder、生成宏观策略报告、美股量化筛选、宏观驱动选股、stock finder、筛选低估美股。
---

# Stock Finder

> **完整 Skill 定义**: /Users/henry/code/1_repositories/finance/stock-finder/skill/SKILL.md
> **项目路径**: /Users/henry/code/1_repositories/finance/stock-finder/

本 Skill 封装了一套完整的四阶段宏观量化美股策略筛选流水线：

1. **数据采集**: yfinance + RSS 并行拉取宏观指标、S&P 500 成分股基本面和金融新闻
2. **量化筛选**: 行业相对估值 + 多因子打分模型精选低估标的
3. **AI 深度分析**: 对候选标的进行催化剂搜索和基本面深度研判
4. **报告生成**: 结构化 Markdown 策略报告输出

CLI 入口: `./run.sh [--deep|--quick]`

## 触发后行为

当被触发时，Agent 必须立即读取完整 Skill 定义文件:
`/Users/henry/code/1_repositories/finance/stock-finder/skill/SKILL.md`

并严格按照其中的四阶段流程执行。
