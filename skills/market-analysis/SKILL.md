---
name: market-analysis
description: 拉取当日美股市场重要新闻并生成市场分析摘要（情绪、热点、板块轮动）。用法：/market-analysis 或 输入"市场分析"
---

# 美股市场分析 Skill

当用户触发此技能时，执行以下步骤：

## Step 1: 获取市场新闻

运行以下命令获取当日美股市场新闻：

```bash
cd ~/.agents/stock-analysis && venv/bin/python -m scripts.cli market-news
```

如果返回 `"status": "error"`，告知用户无法获取新闻数据，并显示 error message。

## Step 2: 分析新闻数据

仔细阅读返回的 JSON 中 `articles` 数组里的每一条新闻（包括 headline、summary、source、datetime）。

基于分析，生成一份结构化的 Markdown 市场分析报告。报告必须包含以下 5 个部分：

1. **核心主题 (1-3 个)** — 从新闻中总结出今天最重要的市场主题。每个主题用 1-2 句描述，并说明为什么这个主题重要。

2. **市场情绪** — 综合判断（乐观/悲观/中性），并给出 2-3 句推理依据。参考新闻中利多和利空消息的比例、主要指数走势相关报道。

3. **板块动向** — 指出哪些板块表现突出、哪些承压，列出具体的行业和代表性个股。

4. **重要事件** — 列出 1-3 个对市场影响最大的事件，简要说明潜在影响。

5. **风险提示** — 点出当前需要关注的 2-3 个风险因素（如即将发布的经济数据、政策变化、地缘政治等）。

报告结尾必须包含固定声明：
> 以上分析仅供参考，不构成任何投资建议。

## Step 3: 保存报告

将分析报告保存到 `~/.agents/stock-analysis/reports/market-analysis-{YYYY-MM-DD}.md`。

## Step 4: 输出

在对话中直接输出完整的 Markdown 报告。告诉用户报告已保存的路径。
