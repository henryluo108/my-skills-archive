import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime


INDUSTRY_PEERS = {
    "semiconductors": ["AMD", "INTC", "TSM", "MU", "AVGO", "QCOM", "TXN", "ADI", "MRVL", "ARM"],
    "software-infrastructure": ["MSFT", "ORCL", "CRM", "NOW", "ADBE", "INTU", "SNOW", "PANW", "CRWD", "FTNT"],
    "software-application": ["MSFT", "ADBE", "CRM", "INTU", "WDAY", "TEAM", "ZM", "DOCU", "SPOT"],
    "consumer-electronics": ["AAPL", "SONY", "HPQ", "DELL", "HPE", "LOGI"],
    "computer-hardware": ["AAPL", "DELL", "HPE", "HPQ", "WDC", "NTAP", "ANET", "SMCI"],
    "internet-content-information": ["GOOGL", "META", "PINS", "SNAP", "RDDT", "NFLX", "TWLO"],
    "telecom": ["T", "VZ", "TMUS", "CMCSA"],
    "auto-manufacturers": ["TSLA", "F", "GM", "STLA", "TM", "RIVN", "LCID"],
    "auto-parts": ["APTV", "BWA", "MGA", "LEA", "LKQ"],
    "banks-diversified": ["JPM", "BAC", "WFC", "C", "HSBC"],
    "banks-regional": ["JPM", "USB", "PNC", "TFC", "COF", "SCHW", "FITB"],
    "capital-markets": ["GS", "MS", "SCHW", "BLK", "BX", "APO", "JEF"],
    "insurance-life": ["PRU", "MET", "AFL", "LNC"],
    "insurance-diversified": ["BRK-B", "AIG", "ALL", "TRV"],
    "drug-manufacturers-general": ["PFE", "JNJ", "MRK", "ABBV", "BMY", "LLY", "NVO", "AZN", "GSK"],
    "drug-manufacturers-specialty-generic": ["TEVA", "VTRS", "MYL"],
    "biotechnology": ["AMGN", "GILD", "REGN", "VRTX", "BIIB", "MRNA", "BNTX"],
    "medical-devices": ["MDT", "ABT", "SYK", "BSX", "ZBH", "EW", "ISRG"],
    "medical-instruments-supplies": ["TMO", "DHR", "A", "WAT", "MTD"],
    "healthcare-plans": ["UNH", "CVS", "CI", "HUM", "ELV"],
    "oil-gas-integrated": ["XOM", "CVX", "BP", "SHEL", "TTE"],
    "oil-gas-e-p": ["COP", "EOG", "PXD", "OXY", "DVN", "FANG"],
    "oil-gas-services": ["SLB", "HAL", "BKR", "WFRD"],
    "oil-gas-refining-marketing": ["VLO", "MPC", "PSX"],
    "oil-gas-drilling": ["RIG", "VAL", "NE"],
    "discount-stores": ["WMT", "COST", "TGT", "DG", "DLTR", "BJ"],
    "beverages-non-alcoholic": ["KO", "PEP", "MNST", "KDP"],
    "beverages-alcoholic": ["BUD", "ABV", "STZ", "TAP", "DEO"],
    "household-personal-products": ["PG", "CL", "KMB", "CHD", "CLX", "NWL"],
    "aerospace-defense": ["BA", "LMT", "RTX", "NOC", "GD", "HII", "TXT"],
    "specialty-retail": ["AMZN", "HD", "LOW", "TJX", "ROST", "BBWI", "ULTA"],
    "apparel-retail": ["NKE", "LULU", "TJX", "ANF", "URBN", "GPS", "DECK"],
    "restaurants": ["MCD", "SBUX", "CMG", "YUM", "DPZ", "QSR", "WEN"],
    "travel-leisure": ["BKNG", "ABNB", "MAR", "HLT", "EXPE"],
    "hotels-resorts-cruise-lines": ["MAR", "HLT", "CCL", "RCL", "NCLH"],
    "entertainment": ["NFLX", "DIS", "WBD", "PARA", "SONY", "SPOT"],
    "gaming": ["LVS", "MGM", "WYNN", "CZR", "DKNG", "PENN"],
    "casino-online": ["LVS", "MGM", "WYNN", "CZR", "DKNG"],
    "reit-retail": ["PLD", "AMT", "EQIX", "CCI", "SPG", "O", "PSA"],
    "reit-specialized": ["AMT", "EQIX", "CCI", "PSA", "EXR", "DLR"],
    "reit-residential": ["EQR", "AVB", "ESS", "MAA", "CPT"],
    "reit-office": ["BXP", "VNO", "KRC", "SLG"],
    "reit-healthcare": ["WELL", "VTR", "ARE", "DOC"],
    "specialty-chemicals": ["LIN", "APD", "ECL", "SHW", "DD", "PPG"],
    "industrial-machinery": ["CAT", "DE", "CMI", "PCAR", "ETN", "HON"],
    "farm-heavy-construction-machinery": ["DE", "CAT", "AGCO", "CNHI"],
    "electrical-equipment-parts": ["GE", "EMR", "ETN", "PH", "ROK", "HUBB"],
    "semiconductor-equipment-materials": ["ASML", "AMAT", "LRCX", "KLAC", "TER"],
    "engineering-construction": ["FLR", "KBR", "EPC", "PWR", "MTZ"],
    "building-products-equipment": ["MAS", "OC", "VMC", "BLDR", "JELD"],
    "packaging-containers": ["PKG", "IP", "AMCR", "CCK", "BERY"],
    "steel": ["NUE", "X", "CLF", "STLD", "AA"],
    "aluminum": ["AA", "CENX", "KALU"],
    "copper": ["FCX", "SCCO"],
    "gold": ["NEM", "GOLD", "AEM", "FNV", "WPM"],
    "silver": ["PAAS", "AG", "HL", "CDE"],
    "asset-management": ["BLK", "BX", "APO", "KKR", "ARES", "TROW"],
    "credit-services": ["V", "MA", "PYPL", "AXP", "COF", "DFS"],
    "financial-data-stock-exchange": ["ICE", "CME", "NDAQ", "CBOE", "MKTX"],
    "solar": ["ENPH", "FSLR", "JKS", "RUN", "NEE"],
    "utilities-renewable": ["NEE", "BEP", "AEP", "DUK", "SO"],
    "utilities-regulated-electric": ["NEE", "DUK", "SO", "AEP", "EXC", "SRE"],
    "airlines": ["DAL", "UAL", "AAL", "LUV", "JBLU", "ALK"],
    "railroads": ["UNP", "CSX", "NSC", "CNI"],
    "trucking": ["UPS", "FDX", "JBHT", "KNX", "ODFL"],
    "waste-management": ["WM", "RSG", "CLH"],
    "staffing-employment-services": ["ADP", "PAYX", "RHI", "MAN"],
    "consulting-services": ["ACN", "IBM", "CTSH", "GEN"],
    "information-technology-services": ["ACN", "IBM", "CTSH", "GEN", "FIS", "JKHY"],
    "rental-leasing-services": ["URI", "FAST", "HEES", "WSC"],
    "security-protection-services": ["ADT", "ALLE"],
    "internet-retail": ["AMZN", "EBAY", "ETSY", "MELI", "JD"],
    "luxury-goods": ["EL", "OR", "TIF", "CPRI"],
    "footwear-accessories": ["NKE", "DECK", "ONON", "SKX", "CROX"],
    "tobacco": ["PM", "MO", "BTI", "IMBBY"],
    "agricultural-commodities-milling": ["ADM", "BG", "CTVA"],
    "farm-products": ["ADM", "BG", "CTVA", "MOS"],
    "food-distribution": ["SYY", "USFD", "PFGC"],
    "grocery-stores": ["KR", "ACI", "WBA", "GO"],
    "food-processing": ["GIS", "K", "HSY", "HRL", "CAG", "TSN", "CPB", "SJM"],
    "confectioners": ["HSY", "MDLZ", "TR", "LANC"],
    "packaged-foods": ["GIS", "K", "HSY", "HRL", "CAG", "TSN", "CPB", "MDLZ"],
    "personal-care-services": ["ELF", "COTY", "KVUE"],
    "education-training-services": ["DUOL", "CHGG", "STRA", "LRN"],
    "diagnostics-research": ["TMO", "DHR", "A", "ILMN", "BIO"],
    "thermal-coal": ["BTU", "ARCH", "HCC"],
    "uranium": ["CCJ", "NXE", "DNN", "UUUU"],
    "publishing": ["NYT", "NWSA", "FOX", "FOXA"],
    "broadcasting": ["NXST", "TGNA", "SBGI"],
    "ad-supported-specialty-media": ["ROKU", "TTD", "MGNI"],
}


def fetch_stock_data(symbol: str, period: str = "1y") -> dict:
    ticker = yf.Ticker(symbol.upper())
    df = ticker.history(period=period)

    if df.empty:
        return {"status": "error", "symbol": symbol.upper(), "message": f"No data found for {symbol}"}

    info = ticker.info

    latest = df.iloc[-1]
    prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
    change_pct = None
    if prev_close and prev_close > 0:
        change_pct = round((latest["Close"] - prev_close) / prev_close * 100, 2)

    indicators = compute_indicators(df)
    levels = identify_levels(df)
    signals = compute_signal_summary(indicators, latest["Close"])
    fundamentals = compute_fundamentals(info)
    industry_key = info.get("industryKey")
    peers = fetch_peer_comparison(symbol.upper(), industry_key)
    analyst = compute_analyst_data(info, float(latest["Close"]))
    earnings = fetch_earnings_history(ticker)
    quarterly = fetch_quarterly_financials(ticker)
    macro = fetch_macro_context(info.get("sector"))

    return {
        "status": "ok",
        "symbol": symbol.upper(),
        "name": info.get("longName") or info.get("shortName", symbol.upper()),
        "sector": info.get("sector", ""),
        "industry": info.get("industry", ""),
        "market_cap": info.get("marketCap"),
        "price": round(float(latest["Close"]), 2),
        "change_pct": change_pct,
        "prev_close": prev_close,
        "volume": int(latest["Volume"]),
        "high_52w": info.get("fiftyTwoWeekHigh"),
        "low_52w": info.get("fiftyTwoWeekLow"),
        "52w_change_pct": info.get("52WeekChange"),
        "indicators": indicators,
        "levels": levels,
        "signals": signals,
        "fundamentals": fundamentals,
        "peers": peers,
        "analyst": analyst,
        "earnings": earnings,
        "quarterly": quarterly,
        "macro": macro,
    }


def compute_fundamentals(info: dict) -> dict:
    def safe_round(v, n=2):
        if v is None:
            return None
        try:
            return round(float(v), n)
        except (TypeError, ValueError):
            return None

    return {
        "pe_ratio": safe_round(info.get("trailingPE")),
        "forward_pe": safe_round(info.get("forwardPE")),
        "eps": safe_round(info.get("trailingEps"), 4),
        "forward_eps": safe_round(info.get("forwardEps"), 4),
        "ps_ratio": safe_round(info.get("priceToSalesTrailing12Months")),
        "pb_ratio": safe_round(info.get("priceToBook")),
        "peg_ratio": safe_round(info.get("pegRatio")),
        "ev_ebitda": safe_round(info.get("enterpriseToEbitda")),
        "ev_revenue": safe_round(info.get("enterpriseToRevenue")),
        "dividend_yield": safe_round(info.get("dividendYield"), 4),
        "beta": safe_round(info.get("beta")),
        "profit_margin": safe_round(info.get("profitMargins"), 4),
        "gross_margin": safe_round(info.get("grossMargins"), 4),
        "operating_margin": safe_round(info.get("operatingMargins"), 4),
        "revenue_growth": safe_round(info.get("revenueGrowth"), 4),
        "earnings_growth": safe_round(info.get("earningsGrowth"), 4),
        "earnings_quarterly_growth": safe_round(info.get("earningsQuarterlyGrowth"), 4),
        "currency": info.get("currency", "USD"),
    }


def fetch_peer_comparison(symbol: str, industry_key: str | None) -> dict:
    if not industry_key:
        return {"industry": None, "peers": [], "averages": {}, "status": "no_industry"}

    industry_key_lower = industry_key.lower()
    peer_list = INDUSTRY_PEERS.get(industry_key_lower, [])
    if not peer_list:
        return {
            "industry": industry_key,
            "peers": [],
            "averages": {},
            "status": "no_peer_mapping",
        }

    candidates = [p for p in peer_list if p != symbol.upper()][:5]
    if not candidates:
        return {
            "industry": industry_key,
            "peers": [],
            "averages": {},
            "status": "no_peers",
        }

    peer_data = []
    for peer_symbol in candidates:
        try:
            peer_info = yf.Ticker(peer_symbol).info
            if not peer_info or peer_info.get("regularMarketPrice") is None:
                continue
            peer_data.append(
                {
                    "symbol": peer_symbol,
                    "name": peer_info.get("shortName") or peer_info.get("longName", peer_symbol),
                    "price": safe_float(peer_info.get("currentPrice") or peer_info.get("regularMarketPrice")),
                    "market_cap": safe_float(peer_info.get("marketCap")),
                    "pe_ratio": safe_float(peer_info.get("trailingPE")),
                    "forward_pe": safe_float(peer_info.get("forwardPE")),
                    "eps": safe_float(peer_info.get("trailingEps")),
                    "ps_ratio": safe_float(peer_info.get("priceToSalesTrailing12Months")),
                    "pb_ratio": safe_float(peer_info.get("priceToBook")),
                    "revenue_growth": safe_float(peer_info.get("revenueGrowth")),
                    "profit_margin": safe_float(peer_info.get("profitMargins")),
                }
            )
        except Exception:
            continue

    if not peer_data:
        return {
            "industry": industry_key,
            "peers": [],
            "averages": {},
            "status": "fetch_failed",
        }

    metrics_to_avg = ["pe_ratio", "forward_pe", "ps_ratio", "pb_ratio", "revenue_growth", "profit_margin"]
    averages = {}
    for m in metrics_to_avg:
        values = [p[m] for p in peer_data if p.get(m) is not None]
        if values:
            averages[f"avg_{m}"] = round(sum(values) / len(values), 4)
        else:
            averages[f"avg_{m}"] = None
    averages["peer_count"] = len(peer_data)

    return {
        "industry": industry_key,
        "peers": peer_data,
        "averages": averages,
        "status": "ok",
    }


def safe_float(v):
    if v is None:
        return None
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def compute_indicators(df: pd.DataFrame) -> dict:
    close = df["Close"].astype(float)
    volume = df["Volume"].astype(float)

    sma5 = close.rolling(5).mean()
    sma10 = close.rolling(10).mean()
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()
    sma60 = close.rolling(60).mean()
    sma200 = close.rolling(200).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = macd_line - signal_line

    bb_sma = close.rolling(20).mean()
    bb_std = close.rolling(20).std()
    bb_upper = bb_sma + 2 * bb_std
    bb_lower = bb_sma - 2 * bb_std

    sign = (delta > 0).astype(int) * 2 - 1
    obv = (sign * volume).cumsum()
    obv_sma20 = obv.rolling(20).mean()
    volume_sma20 = volume.rolling(20).mean()

    def latest_or_none(series) -> float | None:
        v = series.dropna()
        return round(float(v.iloc[-1]), 2) if len(v) > 0 else None

    def latest_int(series) -> int | None:
        v = series.dropna()
        return int(v.iloc[-1]) if len(v) > 0 else None

    return {
        "sma5": latest_or_none(sma5),
        "sma10": latest_or_none(sma10),
        "sma20": latest_or_none(sma20),
        "sma50": latest_or_none(sma50),
        "sma60": latest_or_none(sma60),
        "sma200": latest_or_none(sma200),
        "rsi14": latest_or_none(rsi),
        "macd_line": latest_or_none(macd_line),
        "macd_signal": latest_or_none(signal_line),
        "macd_hist": latest_or_none(macd_hist),
        "bb_upper": latest_or_none(bb_upper),
        "bb_middle": latest_or_none(bb_sma),
        "bb_lower": latest_or_none(bb_lower),
        "obv": latest_int(obv),
        "obv_sma20": latest_int(obv_sma20),
        "volume_sma20": latest_int(volume_sma20),
    }


def identify_levels(df: pd.DataFrame, window: int = 5, threshold: float = 0.02) -> dict:
    close = df["Close"].values
    highs = df["High"].values
    lows = df["Low"].values

    resistance_points = []
    support_points = []

    for i in range(window, len(df) - window):
        if highs[i] == max(highs[i - window : i + window + 1]):
            resistance_points.append(float(highs[i]))
        if lows[i] == min(lows[i - window : i + window + 1]):
            support_points.append(float(lows[i]))

    def cluster_levels(points: list[float], threshold: float) -> list[float]:
        if not points:
            return []
        points = sorted(points, reverse=True)
        clusters = []
        current_cluster = [points[0]]
        for p in points[1:]:
            if abs(p - current_cluster[0]) / current_cluster[0] < threshold:
                current_cluster.append(p)
            else:
                clusters.append(round(sum(current_cluster) / len(current_cluster), 2))
                current_cluster = [p]
        clusters.append(round(sum(current_cluster) / len(current_cluster), 2))
        return clusters[:3]

    current_price = float(close[-1])
    resistance = [r for r in cluster_levels(resistance_points, threshold) if r > current_price]
    support = [s for s in cluster_levels(support_points, threshold) if s < current_price]

    return {
        "support": support[:3],
        "resistance": resistance[:3],
    }


def compute_signal_summary(indicators: dict, price: float) -> dict:
    score = 0
    signals = []

    ma5 = indicators.get("sma5")
    ma10 = indicators.get("sma10")
    ma20 = indicators.get("sma20")
    ma60 = indicators.get("sma60")
    if all(v is not None for v in [ma5, ma10, ma20, ma60]):
        if ma5 > ma10 > ma20 > ma60:
            signals.append("MA强势多头排列")
            score += 3
        elif ma5 < ma10 < ma20 < ma60:
            signals.append("MA强势空头排列")
            score -= 3
        elif price > ma60:
            signals.append("价格在MA60上方，中期偏多")
            score += 1
        else:
            signals.append("价格在MA60下方，中期偏空")
            score -= 1

    rsi = indicators.get("rsi14")
    if rsi is not None:
        if rsi > 70:
            signals.append(f"RSI={rsi} 超买区域")
            score -= 1
        elif rsi < 30:
            signals.append(f"RSI={rsi} 超卖区域")
            score += 1
        else:
            signals.append(f"RSI={rsi} 中性区间")

    macd = indicators.get("macd_line")
    macd_sig = indicators.get("macd_signal")
    macd_hist = indicators.get("macd_hist")
    if all(v is not None for v in [macd, macd_sig, macd_hist]):
        if macd_hist > 0:
            signals.append("MACD柱状图为正，动能偏多")
            score += 1
        else:
            signals.append("MACD柱状图为负，动能偏空")
            score -= 1
        if macd > macd_sig:
            signals.append("MACD在信号线上方")
            score += 1
        else:
            signals.append("MACD在信号线下方")
            score -= 1

    bb_upper = indicators.get("bb_upper")
    bb_lower = indicators.get("bb_lower")
    bb_mid = indicators.get("bb_middle")
    if all(v is not None for v in [bb_upper, bb_lower, bb_mid]):
        if price >= bb_upper:
            signals.append("价格触及布林带上轨，可能超买")
            score -= 1
        elif price <= bb_lower:
            signals.append("价格触及布林带下轨，可能超卖")
            score += 1
        else:
            pct_b = (price - bb_lower) / (bb_upper - bb_lower) if bb_upper != bb_lower else 0.5
            if pct_b > 0.7:
                signals.append("价格在布林带上半区")
            elif pct_b < 0.3:
                signals.append("价格在布林带下半区")

    score = max(-5, min(5, score))
    if score >= 3:
        bias = "看涨"
    elif score <= -3:
        bias = "看跌"
    else:
        bias = "中性/震荡"

    return {
        "score": score,
        "bias": bias,
        "signals": signals,
    }


SECTOR_ETF = {
    "Technology": "XLK",
    "Financial Services": "XLF",
    "Energy": "XLE",
    "Healthcare": "XLV",
    "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP",
    "Industrials": "XLI",
    "Utilities": "XLU",
    "Basic Materials": "XLB",
    "Real Estate": "XLRE",
    "Communication Services": "XLC",
}


def compute_analyst_data(info: dict, current_price: float) -> dict:
    def f(v, n=2):
        if v is None:
            return None
        try:
            return round(float(v), n)
        except (TypeError, ValueError):
            return None

    target_mean = f(info.get("targetMeanPrice"))
    target_high = f(info.get("targetHighPrice"))
    target_low = f(info.get("targetLowPrice"))
    upside_pct = None
    if target_mean and current_price > 0:
        upside_pct = round((target_mean / current_price - 1) * 100, 2)

    rec_mean = info.get("recommendationMean")
    rec_key = info.get("recommendationKey")

    return {
        "target_mean": target_mean,
        "target_high": target_high,
        "target_low": target_low,
        "current_price": current_price,
        "upside_pct": upside_pct,
        "recommendation_mean": f(rec_mean),
        "recommendation_key": rec_key,
        "analyst_count": info.get("numberOfAnalystOpinions"),
    }


def fetch_earnings_history(ticker) -> dict:
    try:
        eh = ticker.earnings_history
        if eh is None or eh.empty:
            return {"quarters": [], "status": "unavailable"}
        quarters = []
        for idx, row in eh.iterrows():
            quarters.append(
                {
                    "date": idx.strftime("%Y-%m-%d"),
                    "eps_actual": safe_float(row.get("epsActual")),
                    "eps_estimate": safe_float(row.get("epsEstimate")),
                    "surprise_pct": safe_float(row.get("surprisePercent")),
                }
            )
        return {"quarters": quarters, "status": "ok"}
    except Exception:
        return {"quarters": [], "status": "fetch_failed"}


def fetch_quarterly_financials(ticker) -> dict:
    try:
        qis = ticker.quarterly_income_stmt
        if qis is None or qis.empty:
            return {"periods": [], "status": "unavailable"}

        display_cols = list(qis.columns[:4])
        periods = [d.strftime("%Y-%m-%d") for d in display_cols]
        rows = {}
        for metric_key in ["Total Revenue", "Gross Profit", "Net Income", "Diluted EPS", "Basic EPS"]:
            if metric_key in qis.index:
                values = []
                for col in display_cols:
                    v = qis.loc[metric_key, col]
                    try:
                        fv = float(v) if v is not None and not (isinstance(v, float) and v != v) else None
                    except (TypeError, ValueError):
                        fv = None
                    values.append(fv)
                rows[metric_key] = values

        gross_margins = []
        if "Total Revenue" in rows and "Gross Profit" in rows:
            for rev, gp in zip(rows["Total Revenue"], rows["Gross Profit"]):
                if rev and gp and rev > 0:
                    gross_margins.append(round(gp / rev, 4))
                else:
                    gross_margins.append(None)
            rows["Gross Margin"] = gross_margins

        net_margins = []
        if "Total Revenue" in rows and "Net Income" in rows:
            for rev, ni in zip(rows["Total Revenue"], rows["Net Income"]):
                if rev and ni is not None and rev > 0:
                    net_margins.append(round(ni / rev, 4))
                else:
                    net_margins.append(None)
            rows["Net Margin"] = net_margins

        if "Total Revenue" in qis.index and len(qis.columns) >= 5:
            yoy_values = []
            for col in display_cols:
                cur_v = qis.loc["Total Revenue", col]
                target_date = col - pd.DateOffset(months=12)
                prev_v = None
                for prev_col in qis.columns:
                    if abs((prev_col - target_date).days) <= 35:
                        prev_v = qis.loc["Total Revenue", prev_col]
                        break
                try:
                    cur_f = float(cur_v) if cur_v is not None and not (isinstance(cur_v, float) and cur_v != cur_v) else None
                    prev_f = float(prev_v) if prev_v is not None and not (isinstance(prev_v, float) and prev_v != prev_v) else None
                except (TypeError, ValueError):
                    cur_f, prev_f = None, None
                if cur_f and prev_f and prev_f > 0:
                    yoy_values.append(round((cur_f / prev_f - 1) * 100, 2))
                else:
                    yoy_values.append(None)
            rows["Revenue YoY %"] = yoy_values

        return {"periods": periods, "rows": rows, "status": "ok"}
    except Exception:
        return {"periods": [], "rows": {}, "status": "fetch_failed"}


def fetch_macro_context(sector: str | None) -> dict:
    out = {"status": "ok"}
    try:
        out["vix"] = _safe_close(yf.Ticker("^VIX"), "1d")
    except Exception:
        out["vix"] = None
    try:
        out["dxy"] = _safe_close(yf.Ticker("DX-Y.NYB"), "5d")
    except Exception:
        out["dxy"] = None
    try:
        out["us_10y_yield"] = _safe_close(yf.Ticker("^TNX"), "1d")
    except Exception:
        out["us_10y_yield"] = None

    etf = SECTOR_ETF.get(sector) if sector else None
    if etf:
        try:
            df = yf.Ticker(etf).history(period="1mo")
            if not df.empty:
                cur = float(df["Close"].iloc[-1])
                chg_1d = None
                if len(df) >= 2:
                    chg_1d = round((cur / float(df["Close"].iloc[-2]) - 1) * 100, 2)
                chg_20d = None
                if len(df) >= 2:
                    chg_20d = round((cur / float(df["Close"].iloc[0]) - 1) * 100, 2)
                out["sector_etf"] = etf
                out["sector_price"] = round(cur, 2)
                out["sector_change_1d_pct"] = chg_1d
                out["sector_change_20d_pct"] = chg_20d
        except Exception:
            out["sector_etf"] = etf
    else:
        out["sector_etf"] = None

    return out


def _safe_close(ticker, period: str) -> float | None:
    try:
        df = ticker.history(period=period)
        if df is None or df.empty:
            return None
        return round(float(df["Close"].iloc[-1]), 2)
    except Exception:
        return None
