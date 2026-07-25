from datetime import datetime


def format_market_news(result: dict) -> str:
    if result.get("status") != "ok":
        return f"[Error] {result.get('message', 'Unknown error')}"

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# 美股市场新闻 ({now})", f"共 {result['count']} 条新闻\n"]

    for i, a in enumerate(result["articles"], 1):
        ts = a.get("datetime", "")
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            time_str = dt.strftime("%m-%d %H:%M")
        except (ValueError, TypeError):
            time_str = ts[:16] if ts else ""

        lines.append(f"## {i}. {a['headline']}")
        lines.append(f"- 来源: {a['source']} | 时间: {time_str}")
        if a.get("summary"):
            lines.append(f"- 摘要: {a['summary']}")
        if a.get("url"):
            lines.append(f"- 链接: {a['url']}")
        lines.append("")

    return "\n".join(lines)


def format_stock_data_summary(data: dict) -> str:
    if data.get("status") != "ok":
        return f"[Error] {data.get('message', 'Unknown error')}"

    symbol = data["symbol"]
    name = data.get("name", symbol)
    lines = [f"# {symbol} ({name}) 数据摘要\n"]

    lines.append("## 基本信息")
    lines.append(f"- 价格: ${data['price']}")
    if data.get("change_pct") is not None:
        sign = "+" if data["change_pct"] >= 0 else ""
        lines.append(f"- 涨跌幅: {sign}{data['change_pct']}%")
    lines.append(f"- 成交量: {data['volume']:,}")
    if data.get("sector"):
        lines.append(f"- 板块: {data.get('sector')} / {data.get('industry', '')}")
    if data.get("market_cap"):
        cap_b = data["market_cap"] / 1e9
        lines.append(f"- 市值: ${cap_b:.2f}B")
    lines.append(f"- 52周高: ${data['high_52w']} | 52周低: ${data['low_52w']}")

    ind = data.get("indicators", {})
    lines.append("\n## 技术指标")
    lines.append("| 指标 | 数值 |")
    lines.append("|------|------|")
    for key, label in [("sma5", "MA5"), ("sma10", "MA10"), ("sma20", "MA20"), ("sma60", "MA60")]:
        val = ind.get(key)
        lines.append(f"| {label} | {val if val is not None else 'N/A'} |")
    rsi = ind.get("rsi14")
    lines.append(f"| RSI(14) | {rsi if rsi is not None else 'N/A'} |")
    for key, label in [("macd_line", "MACD"), ("macd_signal", "MACD Signal"), ("macd_hist", "MACD Hist")]:
        val = ind.get(key)
        lines.append(f"| {label} | {val if val is not None else 'N/A'} |")
    for key, label in [("bb_upper", "BB Upper"), ("bb_middle", "BB Middle"), ("bb_lower", "BB Lower")]:
        val = ind.get(key)
        lines.append(f"| {label} | {val if val is not None else 'N/A'} |")

    sig = data.get("signals", {})
    lines.append("\n## 信号摘要")
    lines.append(f"- 技术评分: {sig.get('score', 0)}/5 → {sig.get('bias', 'N/A')}")
    for s in sig.get("signals", []):
        lines.append(f"- {s}")

    levels = data.get("levels", {})
    support = levels.get("support", [])
    resistance = levels.get("resistance", [])
    if support or resistance:
        lines.append("\n## 关键价位")
        if support:
            lines.append(f"- 支撑位: {', '.join(f'${s}' for s in support)}")
        if resistance:
            lines.append(f"- 压力位: {', '.join(f'${r}' for r in resistance)}")

    news = data.get("news", {})
    if news.get("status") == "ok" and news.get("articles"):
        lines.append(f"\n## 近期新闻 ({news['count']} 条)")
        for a in news["articles"][:15]:
            headline = a.get("headline", "")
            source = a.get("source", "")
            lines.append(f"- [{source}] {headline}")

    return "\n".join(lines)
