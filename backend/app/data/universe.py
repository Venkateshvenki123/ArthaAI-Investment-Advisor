"""
Static directory metadata for Indian NSE/BSE stocks, market indices, and curated AMFI mutual fund scheme codes.
IMPORTANT: Contains ZERO fabricated prices, NAVs, returns, or financial metrics.
All numeric market values are strictly fetched live from verified external APIs at runtime.
"""

MARKET_INDICES = [
    {"symbol": "^NSEI", "display_symbol": "NIFTY 50", "name": "NIFTY 50 Index", "exchange": "NSE"},
    {"symbol": "^BSESN", "display_symbol": "SENSEX", "name": "S&P BSE SENSEX", "exchange": "BSE"},
    {"symbol": "^NSEBANK", "display_symbol": "BANK NIFTY", "name": "NIFTY Bank Index", "exchange": "NSE"},
    {"symbol": "^CNXIT", "display_symbol": "NIFTY IT", "name": "NIFTY IT Index", "exchange": "NSE"},
]

INDIAN_STOCK_UNIVERSE = [
    # Banking & Financial Services
    {"symbol": "HDFCBANK.NS", "ticker": "HDFCBANK", "name": "HDFC Bank Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "ICICIBANK.NS", "ticker": "ICICIBANK", "name": "ICICI Bank Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "SBIN.NS", "ticker": "SBIN", "name": "State Bank of India", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "KOTAKBANK.NS", "ticker": "KOTAKBANK", "name": "Kotak Mahindra Bank Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "AXISBANK.NS", "ticker": "AXISBANK", "name": "Axis Bank Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "BAJFINANCE.NS", "ticker": "BAJFINANCE", "name": "Bajaj Finance Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "BAJAJFINSV.NS", "ticker": "BAJAJFINSV", "name": "Bajaj Finserv Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    {"symbol": "SBILIFE.NS", "ticker": "SBILIFE", "name": "SBI Life Insurance Co Ltd", "sector": "Banking & Finance", "exchange": "NSE"},
    # IT Services
    {"symbol": "TCS.NS", "ticker": "TCS", "name": "Tata Consultancy Services Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "INFY.NS", "ticker": "INFY", "name": "Infosys Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "HCLTECH.NS", "ticker": "HCLTECH", "name": "HCL Technologies Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "WIPRO.NS", "ticker": "WIPRO", "name": "Wipro Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "TECHM.NS", "ticker": "TECHM", "name": "Tech Mahindra Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "LTIM.NS", "ticker": "LTIM", "name": "LTIMindtree Ltd", "sector": "Information Technology", "exchange": "NSE"},
    # Energy, Oil & Gas, Utilities
    {"symbol": "RELIANCE.NS", "ticker": "RELIANCE", "name": "Reliance Industries Ltd", "sector": "Energy & Conglomerate", "exchange": "NSE"},
    {"symbol": "ONGC.NS", "ticker": "ONGC", "name": "Oil and Natural Gas Corp Ltd", "sector": "Energy & Conglomerate", "exchange": "NSE"},
    {"symbol": "NTPC.NS", "ticker": "NTPC", "name": "NTPC Ltd", "sector": "Utilities & Power", "exchange": "NSE"},
    {"symbol": "POWERGRID.NS", "ticker": "POWERGRID", "name": "Power Grid Corp of India Ltd", "sector": "Utilities & Power", "exchange": "NSE"},
    {"symbol": "COALINDIA.NS", "ticker": "COALINDIA", "name": "Coal India Ltd", "sector": "Energy & Conglomerate", "exchange": "NSE"},
    # FMCG & Consumer
    {"symbol": "HINDUNILVR.NS", "ticker": "HINDUNILVR", "name": "Hindustan Unilever Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "ITC.NS", "ticker": "ITC", "name": "ITC Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "NESTLEIND.NS", "ticker": "NESTLEIND", "name": "Nestle India Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "BRITANNIA.NS", "ticker": "BRITANNIA", "name": "Britannia Industries Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "TITAN.NS", "ticker": "TITAN", "name": "Titan Company Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "ASIANPAINT.NS", "ticker": "ASIANPAINT", "name": "Asian Paints Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "DMART.NS", "ticker": "DMART", "name": "Avenue Supermarts Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    # Automobiles
    {"symbol": "MARUTI.NS", "ticker": "MARUTI", "name": "Maruti Suzuki India Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "TATAMOTORS.NS", "ticker": "TATAMOTORS", "name": "Tata Motors Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "M&M.NS", "ticker": "M&M", "name": "Mahindra & Mahindra Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "BAJAJ-AUTO.NS", "ticker": "BAJAJ-AUTO", "name": "Bajaj Auto Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "EICHERMOT.NS", "ticker": "EICHERMOT", "name": "Eicher Motors Ltd", "sector": "Automobiles", "exchange": "NSE"},
    # Healthcare & Pharma
    {"symbol": "SUNPHARMA.NS", "ticker": "SUNPHARMA", "name": "Sun Pharmaceutical Industries Ltd", "sector": "Pharma & Healthcare", "exchange": "NSE"},
    {"symbol": "DRREDDY.NS", "ticker": "DRREDDY", "name": "Dr. Reddy's Laboratories Ltd", "sector": "Pharma & Healthcare", "exchange": "NSE"},
    {"symbol": "CIPLA.NS", "ticker": "CIPLA", "name": "Cipla Ltd", "sector": "Pharma & Healthcare", "exchange": "NSE"},
    {"symbol": "APOLLOHOSP.NS", "ticker": "APOLLOHOSP", "name": "Apollo Hospitals Enterprise Ltd", "sector": "Pharma & Healthcare", "exchange": "NSE"},
    # Infrastructure, Capital Goods, Metals, Telecom
    {"symbol": "LT.NS", "ticker": "LT", "name": "Larsen & Toubro Ltd", "sector": "Infrastructure & Cap Goods", "exchange": "NSE"},
    {"symbol": "ULTRACEMCO.NS", "ticker": "ULTRACEMCO", "name": "UltraTech Cement Ltd", "sector": "Infrastructure & Cap Goods", "exchange": "NSE"},
    {"symbol": "BHARTIARTL.NS", "ticker": "BHARTIARTL", "name": "Bharti Airtel Ltd", "sector": "Telecom", "exchange": "NSE"},
    {"symbol": "TATASTEEL.NS", "ticker": "TATASTEEL", "name": "Tata Steel Ltd", "sector": "Metals & Mining", "exchange": "NSE"},
    {"symbol": "HINDALCO.NS", "ticker": "HINDALCO", "name": "Hindalco Industries Ltd", "sector": "Metals & Mining", "exchange": "NSE"},
    {"symbol": "JSWSTEEL.NS", "ticker": "JSWSTEEL", "name": "JSW Steel Ltd", "sector": "Metals & Mining", "exchange": "NSE"},
    {"symbol": "ADANIENT.NS", "ticker": "ADANIENT", "name": "Adani Enterprises Ltd", "sector": "Infrastructure & Cap Goods", "exchange": "NSE"},
    {"symbol": "ADANIPORTS.NS", "ticker": "ADANIPORTS", "name": "Adani Ports & SEZ Ltd", "sector": "Infrastructure & Cap Goods", "exchange": "NSE"},
    {"symbol": "PIDILITIND.NS", "ticker": "PIDILITIND", "name": "Pidilite Industries Ltd", "sector": "Chemicals & Materials", "exchange": "NSE"},
    {"symbol": "HAL.NS", "ticker": "HAL", "name": "Hindustan Aeronautics Ltd", "sector": "Aerospace & Defence", "exchange": "NSE"},
    {"symbol": "BEL.NS", "ticker": "BEL", "name": "Bharat Electronics Ltd", "sector": "Aerospace & Defence", "exchange": "NSE"},
    {"symbol": "TRENT.NS", "ticker": "TRENT", "name": "Trent Ltd", "sector": "FMCG & Consumer", "exchange": "NSE"},
    {"symbol": "ZOMATO.NS", "ticker": "ZOMATO", "name": "Zomato Ltd (Eternal)", "sector": "Consumer Tech", "exchange": "NSE"},
    # BSE-listed aliases example
    {"symbol": "RELIANCE.BO", "ticker": "RELIANCE", "name": "Reliance Industries Ltd (BSE)", "sector": "Energy & Conglomerate", "exchange": "BSE"},
    {"symbol": "TCS.BO", "ticker": "TCS", "name": "Tata Consultancy Services Ltd (BSE)", "sector": "Information Technology", "exchange": "BSE"},
]

# Default flagship watchlist for Dashboard market scan & Daily report
RESEARCH_SCAN_SYMBOLS = [
    "HDFCBANK.NS",
    "TCS.NS",
    "RELIANCE.NS",
    "INFY.NS",
    "ICICIBANK.NS",
    "ITC.NS",
    "LT.NS",
    "SUNPHARMA.NS",
    "BHARTIARTL.NS",
    "MARUTI.NS",
    "BAJFINANCE.NS",
    "SBIN.NS",
]

# Curated AMFI Mutual Fund scheme directory (metadata only — NAV & history fetched live from MFAPI.in)
# Reference benchmark index tickers and typical statutory category metadata (NOT fabricated NAVs)
CURATED_MUTUAL_FUNDS = [
    {
        "scheme_code": "120716",
        "short_name": "UTI Nifty 50 Index Fund - Direct Growth",
        "category": "Index Fund",
        "benchmark_name": "NIFTY 50 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "Nil",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "122639",
        "short_name": "Parag Parikh Flexi Cap Fund - Direct Growth",
        "category": "Flexi-Cap",
        "benchmark_name": "NIFTY 500 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "2% within 365 days; 1% between 365–730 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "119551",
        "short_name": "Mirae Asset Large Cap Fund - Direct Growth",
        "category": "Large-Cap",
        "benchmark_name": "NIFTY 100 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "120503",
        "short_name": "Axis ELSS Tax Saver Fund - Direct Growth",
        "category": "ELSS",
        "benchmark_name": "NIFTY 500 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "Nil (3-year statutory lock-in)",
        "tax_type": "equity",
        "lock_in": "3 years (Sec 80C old regime)",
    },
    {
        "scheme_code": "127042",
        "short_name": "Motilal Oswal Midcap Fund - Direct Growth",
        "category": "Mid-Cap",
        "benchmark_name": "NIFTY Midcap 150 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "125497",
        "short_name": "SBI Small Cap Fund - Direct Growth",
        "category": "Small-Cap",
        "benchmark_name": "BSE 250 SmallCap TRI",
        "benchmark_symbol": "^BSESN",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "118989",
        "short_name": "HDFC Mid-Cap Opportunities Fund - Direct Growth",
        "category": "Mid-Cap",
        "benchmark_name": "NIFTY Midcap 150 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "119062",
        "short_name": "ICICI Prudential Equity & Debt Fund - Direct Growth",
        "category": "Hybrid",
        "benchmark_name": "CRISIL Hybrid 35+65",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days (beyond 10% units)",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "119775",
        "short_name": "HDFC Corporate Bond Fund - Direct Growth",
        "category": "Debt",
        "benchmark_name": "NIFTY Corporate Bond Index",
        "benchmark_symbol": None,
        "typical_exit_load": "Nil",
        "tax_type": "debt",
        "lock_in": "None",
    },
    {
        "scheme_code": "120586",
        "short_name": "ICICI Prudential Bluechip Fund - Direct Growth",
        "category": "Large-Cap",
        "benchmark_name": "NIFTY 100 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
    {
        "scheme_code": "118834",
        "short_name": "Mirae Asset ELSS Tax Saver Fund - Direct Growth",
        "category": "ELSS",
        "benchmark_name": "NIFTY 500 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "Nil (3-year statutory lock-in)",
        "tax_type": "equity",
        "lock_in": "3 years (Sec 80C old regime)",
    },
    {
        "scheme_code": "120828",
        "short_name": "quant Small Cap Fund - Direct Growth",
        "category": "Small-Cap",
        "benchmark_name": "NIFTY Smallcap 250 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "1% within 365 days",
        "tax_type": "equity",
        "lock_in": "None",
    },
]

MF_CATEGORIES = [
    "All",
    "Index Fund",
    "Large-Cap",
    "Flexi-Cap",
    "Mid-Cap",
    "Small-Cap",
    "Hybrid",
    "Debt",
    "ELSS",
]

# Indian market RSS feeds (free, public, preserves original source + publication timestamp)
MARKET_NEWS_RSS_FEEDS = [
    {
        "name": "Economic Times Markets",
        "url": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "category": "Markets",
    },
    {
        "name": "Economic Times Stocks",
        "url": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
        "category": "Stocks",
    },
    {
        "name": "Economic Times Economy",
        "url": "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms",
        "category": "Economy & Policy",
    },
    {
        "name": "Livemint Markets",
        "url": "https://www.livemint.com/rss/markets",
        "category": "Markets",
    },
    {
        "name": "Moneycontrol Latest News",
        "url": "https://www.moneycontrol.com/rss/latestnews.xml",
        "category": "Markets",
    },
    {
        "name": "Moneycontrol Market Reports",
        "url": "https://www.moneycontrol.com/rss/marketreports.xml",
        "category": "Stocks",
    },
    {
        "name": "Business Standard Markets",
        "url": "https://www.business-standard.com/rss/markets-106.rss",
        "category": "Markets",
    },
]

def lookup_stock_meta(symbol: str) -> dict:
    norm = normalize_nse_symbol(symbol)
    for item in INDIAN_STOCK_UNIVERSE:
        if item["symbol"].upper() == norm.upper():
            return item
    clean_ticker = norm.replace(".NS", "").replace(".BO", "")
    exchange = "BSE" if norm.endswith(".BO") else "NSE"
    return {
        "symbol": norm,
        "ticker": clean_ticker,
        "name": clean_ticker,
        "sector": "Diversified",
        "exchange": exchange,
    }


def normalize_nse_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if s.startswith("^") or s.endswith(".NS") or s.endswith(".BO"):
        return s
    return f"{s}.NS"


def lookup_mf_meta(scheme_code: str) -> dict:
    for item in CURATED_MUTUAL_FUNDS:
        if str(item["scheme_code"]) == str(scheme_code):
            return item
    return {
        "scheme_code": str(scheme_code),
        "short_name": f"Scheme {scheme_code}",
        "category": "Mutual Fund",
        "benchmark_name": "NIFTY 50 TRI",
        "benchmark_symbol": "^NSEI",
        "typical_exit_load": "Verify in Scheme Information Document (SID)",
        "tax_type": "equity",
        "lock_in": "Verify in SID",
    }
