import yaml
import os

def generate_map():
    metrics = []
    
    binance_symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "XRPUSDT", "SOLUSDT", "DOTUSDT", "DOGEUSDT", "LTCUSDT", "MATICUSDT", "LINKUSDT", "AVAXUSDT", "ETHBTC", "BNBBTC", "SOLBTC", "XRPBTC", "ADABTC", "DOGEBTC", "LTCBTC", "LINKBTC", "AVAXBTC", "BTCEUR", "BTCGBP"]
    # Added G20 interest rates, sentiment proxies, and global macro trackers
    fred_series = ["CPIAUCSL", "UNRATE", "FEDFUNDS", "DGS10", "M2SL", "WALCL", "GDP", "PAYEMS", "IR3TIB01EZQ156N", "INTDSRUSM193N", "VIXCLS", "STLFSI4"]
    # Added core ETFs: SPY (S&P500), QQQ (Nasdaq), DIA (Dow), IWM (Russell), VOO, VTI, EFA (Global), GLD (Gold)
    # Added core Commodities requested by user: USO, BNO, CPER, DBA, URA, DBC
    finnhub_symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA", "BRK.B", "SPY", "QQQ", "DIA", "IWM", "VOO", "VTI", "EFA", "VIX", "GLD", "SLV", "USO", "BNO", "CPER", "DBA", "URA", "DBC"]
    
    coingecko_ids = ["bitcoin", "ethereum", "tether", "binancecoin", "solana", "ripple", "usdc", "staked-ether", "cardano", "avalanche-2", "dogecoin", "polkadot", "tron", "chainlink", "polygon-ecosystem-token"]
    coinmarketcap_symbols = ["BTC", "ETH", "USDT", "BNB", "SOL", "USDC", "XRP", "ADA", "DOGE", "AVAX"]
    
    google_trends_keywords = ["bitcoin", "inflation", "recession", "ai", "crypto", "nasdaq"]
    sentiment_assets = ["BTC", "ETH", "SPY", "QQQ", "GOLD"]
    
    # Generate 400 distinct metric layout blocks across the 500x500 grid
    # 20 rows (y scale 25 pixels each) x 20 columns (x scale 25 pixels each)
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
                vital = (idx % 20 == 0) # Every 20th binance symbol is strictly vital
            elif idx < 170:
                source = "FRED"
                symbol = fred_series[idx % len(fred_series)]
                name = f"fred_{symbol}_{idx}"
                vital = False
            elif idx < 210:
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
                    ("1178128", "twosigma"), ("1273087", "millennium"), ("0000320193", "aapl")
                ]
                fund_cik, fund_name = sec_funds[idx % len(sec_funds)]
                symbol = fund_cik 
                name = f"sec_edgar_{fund_name}_{idx}"
                vital = False
            elif idx < 280:
                source = "ALPHAVANTAGE"
                # Expanding AlphaVantage targets to include more ETFs and global macro indexes
                alphavantage_symbols = ["IBM", "MSFT", "BABA", "TSM", "JPM", "DIS", "HD", "PG", "V", "UNH", "SPY", "QQQ", "IWM", "EEM", "QQQE"]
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
                name = f"google_trends_{symbol}_{idx}"
                vital = False
            elif idx < 310:
                source = "SENTIMENT"
                symbol = sentiment_assets[idx % len(sentiment_assets)]
                name = f"sentiment_{symbol}_{idx}"
                vital = False
            else:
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
                    ("GLASSNODE", glassnode_symbols)
                ]
                src_tuple = derived_sources[idx % len(derived_sources)]
                source = src_tuple[0]
                symbols_list = src_tuple[1]
                symbol = symbols_list[idx % len(symbols_list)]
                
                # Integrating specifically requested sentiment proxies, trend signals, and momentum algorithms
                indicators = ["RSI", "MACD", "BOLL", "EMA", "SMA", "STOCH", "ATR", "VWAP", "OBV", "MFI", "SENTIMENT_SCORE", "TRENDS_MOMENTUM", "FEAR_GREED", "BTC_LAG_CORRELATION", "ARB_SPREAD", "BTC_VOL_RATIO"]
                ind = indicators[idx % len(indicators)]
                
                name = f"{source.lower()}_derived_{symbol}_{ind}_{idx}"
                vital = False

            is_derived = "derived" in name
                
            metric_data = {
                "name": name,
                "source": source,
                "region": [x1, x2, y1, y2],
                "vital": vital,
            }

            if is_derived:
                metric_data["rgb"] = {
                    "r": "change" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else ("val_g" if source == "FRED" else "val_b"),
                    "g": "price" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else ("value" if source == "FRED" else "mock_val"),
                    "b": "volume" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else "val_g"
                }
            else:
                metric_data["rgb"] = {
                    "r": "price" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else ("value" if source == "FRED" else "mock_val"),
                    "g": "volume" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else "val_g",
                    "b": "change" if source in ["BINANCE", "FINNHUB", "COINGECKO", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"] else "val_b"
                }
            if source in ["BINANCE", "FINNHUB", "COINMARKETCAP", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"]:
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
            
    data = {"metrics": metrics}
    
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "semantic_map.yaml")
    with open(output_path, "w") as f:
        yaml.dump(data, f, sort_keys=False)
        
    print(f"Generated semantic_map.yaml successfully at {output_path} with {len(metrics)} mappings perfectly filling 500x500.")

if __name__ == "__main__":
    generate_map()
