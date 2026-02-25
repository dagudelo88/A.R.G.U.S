import yaml
import os

def generate_map():
    metrics = []

    binance_symbols = [
        "BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "XRPUSDT",
        "SOLUSDT", "DOTUSDT", "DOGEUSDT", "LTCUSDT", "MATICUSDT",
        "LINKUSDT", "AVAXUSDT", "ETHBTC", "BNBBTC", "SOLBTC",
        "XRPBTC", "ADABTC", "DOGEBTC", "LTCBTC", "LINKBTC",
        "AVAXBTC", "BTCEUR", "BTCGBP",
    ]

    # 20 series → each of the 20 FRED tiles gets a unique entry.
    # First 12: macro indicators. Last 8: commodity spot prices from FRED.
    fred_series = [
        # Macroeconomic indicators
        "CPIAUCSL",           # US CPI (inflation)
        "UNRATE",             # Unemployment rate
        "FEDFUNDS",           # Fed funds rate
        "DGS10",              # 10-year Treasury yield
        "M2SL",               # M2 money supply
        "WALCL",              # Fed balance sheet
        "GDP",                # US GDP
        "PAYEMS",             # Non-farm payrolls
        "IR3TIB01EZQ156N",    # Euro area 3-month interbank rate
        "INTDSRUSM193N",      # US deposit rate
        "VIXCLS",             # CBOE VIX (via FRED)
        "STLFSI4",            # St. Louis Financial Stress Index
        # Commodity spot prices (FRED global price series)
        "T10Y2Y",              # 10-Year minus 2-Year Treasury yield spread (yield curve inversion)
        "DCOILWTICO",         # WTI crude oil (USD/Barrel)
        "DCOILBRENTEU",       # Brent crude oil (USD/Barrel)
        "DHHNGSP",            # Henry Hub natural gas (USD/MMBtu)
        "PCOPPUSDM",          # Copper (USD/pound, IMF global price series)
        "PALUMUSDM",          # Aluminum (USD/metric ton, IMF)
        "PNICKUSDM",          # Nickel (USD/metric ton, IMF) — EV batteries & stainless steel
        "PIORECRUSDM",        # Iron ore 62% Fe (USD/dry metric ton) — steel feedstock
    ]

    # 40 symbols → each of the 40 FINNHUB tiles gets a unique entry.
    # Structured by category: equities → broad ETFs → volatility →
    #   precious metals → energy → base/industrial metals → agriculture → diversified.
    finnhub_symbols = [
        # Large-cap equities (macro bellwethers)
        "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA", "BRK.B",
        # Broad market ETFs
        "SPY", "QQQ", "DIA", "IWM", "VOO", "VTI", "EFA",
        # Volatility
        "VIX",
        # Precious metals ETFs & miners
        "GLD",   # Gold (SPDR)
        "SLV",   # Silver (iShares)
        "GDX",   # Gold miners (VanEck)
        "GDXJ",  # Junior gold miners (VanEck)
        # Energy ETFs
        "USO",   # WTI crude oil
        "BNO",   # Brent crude oil
        "UNG",   # Natural gas (US)
        "XLE",   # Energy sector SPDR
        "XOP",   # Oil & gas E&P SPDR
        "AMLP",  # Energy MLPs (Alerian)
        # Industrial & base metals ETFs & miners
        "CPER",  # Copper (US Copper Index)
        "DBB",   # Base metals basket (aluminum, copper, zinc)
        "SLX",   # Steel (VanEck)
        "XME",   # Metals & mining SPDR
        "FCX",   # Freeport-McMoRan (copper/gold mining)
        "NEM",   # Newmont (largest gold miner)
        # Agriculture ETFs
        "DBA",   # Agriculture diversified (Invesco)
        "WEAT",  # Wheat (Teucrium)
        "CORN",  # Corn (Teucrium)
        "SOYB",  # Soybeans (Teucrium)
        "CANE",  # Sugar (Teucrium)
        # Diversified commodity & uranium
        "URA",   # Uranium (Global X)
        "DBC",   # Diversified commodities (Invesco)
        "PDBC",  # Optimum-yield diversified commodities (Invesco)
        # Materials & rare earth sector
        "XLB",   # Materials sector SPDR
        "REMX",  # Rare earth & strategic metals (VanEck)
    ]

    coingecko_ids = [
        "bitcoin", "ethereum", "tether", "binancecoin", "solana",
        "ripple", "usdc", "staked-ether", "cardano", "avalanche-2",
        "dogecoin", "polkadot", "tron", "chainlink", "polygon-ecosystem-token",
    ]
    coinmarketcap_symbols = ["BTC", "ETH", "USDT", "BNB", "SOL", "USDC", "XRP", "ADA", "DOGE", "AVAX"]

    # 8 keywords → fills all 8 GOOGLE_TRENDS tiles with unique terms.
    google_trends_keywords = [
        "bitcoin", "inflation", "recession", "ai",
        "crypto", "nasdaq", "gold price", "oil price",
    ]

    # 7 assets → fills all 7 SENTIMENT tiles with unique assets.
    sentiment_assets = ["BTC", "ETH", "SPY", "QQQ", "GOLD", "OIL", "SILVER"]

    # 10 AlphaVantage commodity function names → physical spot price data.
    # Used in the ALPHAVANTAGE_COMMODITY section (idx 310-319).
    commodity_functions = [
        "WTI",          # West Texas Intermediate crude oil (USD/Barrel)
        "BRENT",        # Brent crude oil (USD/Barrel)
        "NATURAL_GAS",  # Henry Hub natural gas (USD/MMBtu)
        "COPPER",       # Copper (USD/pound)
        "ALUMINUM",     # Aluminum (USD/metric ton)
        "WHEAT",        # Wheat (USD/bushel)
        "CORN",         # Corn (USD/bushel)
        "COTTON",       # Cotton (USD/pound)
        "SUGAR",        # Sugar (USD/pound)
        "COFFEE",       # Coffee (USD/pound)
    ]

    # Generate 400 distinct metric layout blocks across the 500×500 grid.
    # 20 rows (y, 25 px each) × 20 columns (x, 25 px each) = 400 tiles.
    idx = 0
    for r in range(20):
        for c in range(20):
            y1 = r * 25
            y2 = (r + 1) * 25
            x1 = c * 25
            x2 = (c + 1) * 25

            if idx < 150:
                source = "BINANCE"
                symbol = binance_symbols[idx % len(binance_symbols)]
                name = f"binance_{symbol}_{idx}"
                vital = (idx % 20 == 0)

            elif idx < 170:
                source = "FRED"
                symbol = fred_series[idx % len(fred_series)]
                name = f"fred_{symbol}_{idx}"
                vital = False

            elif idx < 210:
                # 40 tiles, 40 symbols → 1:1 mapping, no cycling.
                source = "FINNHUB"
                symbol = finnhub_symbols[idx % len(finnhub_symbols)]
                name = f"finnhub_{symbol}_{idx}"
                vital = (idx % 25 == 0)

            elif idx < 230:
                source = "COINGECKO"
                symbol = coingecko_ids[idx % len(coingecko_ids)]
                name = f"coingecko_{symbol}_{idx}"
                vital = False

            elif idx < 250:
                source = "COINMARKETCAP"
                symbol = coinmarketcap_symbols[idx % len(coinmarketcap_symbols)]
                name = f"coinmarketcap_{symbol}_{idx}"
                vital = False

            elif idx < 260:
                source = "WHALEALERT"
                symbol = "BTC"
                name = f"whale_alert_{idx}"
                vital = False

            elif idx < 270:
                source = "SEC_EDGAR"
                sec_funds = [
                    ("1067983", "berkshire"), ("1350694", "bridgewater"),
                    ("1037389", "renaissance"), ("1423053", "citadel"),
                    ("1178128", "twosigma"), ("1273087", "millennium"),
                    ("0000320193", "aapl"),
                ]
                fund_cik, fund_name = sec_funds[idx % len(sec_funds)]
                symbol = fund_cik
                name = f"sec_edgar_{fund_name}_{idx}"
                vital = False

            elif idx < 280:
                source = "ALPHAVANTAGE"
                # Commodity-focused ETFs for AlphaVantage equity/ETF coverage.
                alphavantage_symbols = [
                    "GDX", "GDXJ", "XLE", "XOP", "UNG",
                    "SLX", "DBB", "XME", "PDBC", "WEAT",
                    "CORN", "SOYB", "AMLP", "EEM", "IWM",
                ]
                symbol = alphavantage_symbols[idx % len(alphavantage_symbols)]
                name = f"alphavantage_{symbol}_{idx}"
                vital = False

            elif idx < 290:
                source = "ECB"
                ecb_symbols = ["USD", "JPY", "BGN", "CZK", "DKK", "GBP", "HUF", "PLN", "RON", "SEK"]
                symbol = ecb_symbols[idx % len(ecb_symbols)]
                name = f"ecb_{symbol}_{idx}"
                vital = False

            elif idx < 295:
                source = "GLASSNODE"
                glassnode_symbols = ["BTC", "ETH", "LTC", "BCH", "USDT"]
                symbol = glassnode_symbols[idx % len(glassnode_symbols)]
                name = f"glassnode_{symbol}_{idx}"
                vital = False

            elif idx < 303:
                source = "GOOGLE_TRENDS"
                symbol = google_trends_keywords[idx % len(google_trends_keywords)]
                name = f"google_trends_{symbol.replace(' ', '_')}_{idx}"
                vital = False

            elif idx < 310:
                source = "SENTIMENT"
                symbol = sentiment_assets[idx % len(sentiment_assets)]
                name = f"sentiment_{symbol}_{idx}"
                vital = False

            elif idx < 320:
                # Physical commodity spot prices via AlphaVantage commodity endpoints.
                # 10 tiles, 10 functions → 1:1 mapping. Cached hourly (data is daily).
                source = "ALPHAVANTAGE_COMMODITY"
                symbol = commodity_functions[idx % len(commodity_functions)]
                name = f"alphavantage_commodity_{symbol.lower()}_{idx}"
                vital = False

            else:
                # DERIVED: technical indicators & cross-market signals (idx 320-399, 80 tiles).
                derived_sources = [
                    ("BINANCE", binance_symbols),
                    ("FRED", fred_series),
                    ("FINNHUB", finnhub_symbols),
                    ("COINGECKO", coingecko_ids),
                    ("COINMARKETCAP", coinmarketcap_symbols),
                    ("WHALEALERT", ["BTC"]),
                    ("SEC_EDGAR", ["1067983", "1350694", "1037389", "1423053", "1178128", "1273087", "0000320193"]),
                    ("ALPHAVANTAGE", alphavantage_symbols),
                    ("ECB", ecb_symbols),
                    ("GLASSNODE", glassnode_symbols),
                    ("ALPHAVANTAGE_COMMODITY", commodity_functions),
                ]
                src_tuple = derived_sources[idx % len(derived_sources)]
                source = src_tuple[0]
                symbols_list = src_tuple[1]
                symbol = symbols_list[idx % len(symbols_list)]

                indicators = [
                    "RSI", "MACD", "BOLL", "EMA", "SMA",
                    "STOCH", "ATR", "VWAP", "OBV", "MFI",
                    "SENTIMENT_SCORE", "TRENDS_MOMENTUM", "FEAR_GREED",
                    "BTC_LAG_CORRELATION", "ARB_SPREAD", "BTC_VOL_RATIO",
                ]
                ind = indicators[idx % len(indicators)]
                name = f"{source.lower()}_derived_{symbol.lower().replace('.', '_')}_{ind}_{idx}"
                vital = False

            is_derived = "derived" in name

            metric_data = {
                "name": name,
                "source": source,
                "region": [x1, x2, y1, y2],
                "vital": vital,
            }

            price_sources = {
                "BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP",
                "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS",
                "SENTIMENT", "ALPHAVANTAGE_COMMODITY",
            }

            if is_derived:
                metric_data["rgb"] = {
                    "r": "change" if source in price_sources else ("val_g" if source == "FRED" else "val_b"),
                    "g": "price" if source in price_sources else ("value" if source == "FRED" else "mock_val"),
                    "b": "volume" if source in price_sources else "val_g",
                }
            else:
                metric_data["rgb"] = {
                    "r": "price" if source in price_sources else ("value" if source == "FRED" else "mock_val"),
                    "g": "volume" if source in price_sources else "val_g",
                    "b": "change" if source in price_sources else "val_b",
                }

            if source in price_sources - {"COINGECKO"}:
                metric_data["symbol"] = symbol
            if source == "COINGECKO":
                metric_data["coin_id"] = symbol
            if source == "FRED":
                metric_data["series_id"] = symbol
            if source == "SEC_EDGAR":
                metric_data["cik"] = symbol
            if source == "GOOGLE_TRENDS":
                metric_data["keyword"] = symbol
            if source == "SENTIMENT":
                metric_data["asset"] = symbol

            metrics.append(metric_data)
            idx += 1

            # Debug output
            if idx % 50 == 0 or idx >= 395:
                print(f"Processed idx: {idx-1}, total metrics: {len(metrics)}")

    data = {"metrics": metrics}

    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "semantic_map.yaml")
    with open(output_path, "w") as f:
        yaml.dump(data, f, sort_keys=False, width=1000, default_flow_style=False)

    print(f"Generated {len(metrics)} metrics")
    indices = [int(m['name'].split('_')[-1]) for m in metrics]
    print(f"Indices range: {min(indices)} to {max(indices)}")
    print(f"Sample names: {[m['name'] for m in metrics[:3]] + [m['name'] for m in metrics[-3:]]}")
    print(
        f"Generated semantic_map.yaml at {output_path} "
        f"with {len(metrics)} mappings perfectly filling the 500×500 grid."
    )


if __name__ == "__main__":
    generate_map()
