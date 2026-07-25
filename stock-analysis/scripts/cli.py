#!/usr/bin/env python3
import json
import sys
import argparse
from datetime import datetime

from .news_fetcher import fetch_market_news, fetch_company_news
from .stock_data import fetch_stock_data


def cmd_market_news(args):
    result = fetch_market_news(use_cache=not args.no_cache)
    output_json(result, args)


def cmd_stock(args):
    symbols = [s.upper().strip() for s in args.symbols]
    results = []
    for symbol in symbols:
        try:
            news = fetch_company_news(symbol, use_cache=not args.no_cache)
            data = fetch_stock_data(symbol)
            data["news"] = news
            results.append(data)
        except Exception as e:
            results.append({"status": "error", "symbol": symbol, "message": str(e)})

    if len(symbols) == 1:
        output_json(results[0], args)
    else:
        output_json({"status": "ok", "count": len(results), "results": results}, args)


def output_json(data, args):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if args.output:
        path = args.output
        if not path.endswith(".json"):
            path = f"{path}.json"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Saved to {path}", file=sys.stderr)
    else:
        print(text)


def main():
    parser = argparse.ArgumentParser(description="美股市场分析数据工具")
    sub = parser.add_subparsers(dest="command")

    p_market = sub.add_parser("market-news", help="获取市场新闻")
    p_market.add_argument("--no-cache", action="store_true", help="跳过缓存")
    p_market.add_argument("-o", "--output", help="输出到文件")

    p_stock = sub.add_parser("stock", help="获取个股数据")
    p_stock.add_argument("symbols", nargs="+", help="股票代码")
    p_stock.add_argument("--no-cache", action="store_true", help="跳过缓存")
    p_stock.add_argument("-o", "--output", help="输出到文件")

    args = parser.parse_args()

    if args.command == "market-news":
        cmd_market_news(args)
    elif args.command == "stock":
        cmd_stock(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
