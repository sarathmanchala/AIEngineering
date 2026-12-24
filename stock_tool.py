import yfinance as yf


SUPPORTED_METRICS = [
    "current_price",
    "market_cap",
    "pe_ratio",
    "eps",
    "52_week_high",
    "52_week_low",
    "price_change_percent"
]


def get_stock_metrics(stock_symbol: str, metrics: list):

    unsupported = set(metrics) - set(SUPPORTED_METRICS)

    if unsupported:
        return {
            "status": "error",
            "message": f"Unsupported metrics: {list(unsupported)}"
        }

    try:
        stock = yf.Ticker(stock_symbol)
        info = stock.info
        history = stock.history(period="5d")

        if not info or history.empty:
            return {
                "status": "not_found",
                "message": f"No stock information found for {stock_symbol}"
            }

        current_price = history["Close"].iloc[-1]
        previous_close = info.get("previousClose")

        available_values = {
            "current_price": float(current_price),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "eps": info.get("trailingEps"),
            "52_week_high": info.get("fiftyTwoWeekHigh"),
            "52_week_low": info.get("fiftyTwoWeekLow"),
            "price_change_percent": (
                ((current_price - previous_close) / previous_close) * 100
                if previous_close else None
            )
        }

        result = {
            metric: available_values[metric]
            for metric in metrics
        }

        return {
            "status": "success",
            "stock": stock_symbol,
            "metrics": result
        }

    except Exception:
        return {
            "status": "error",
            "message": "Unable to retrieve stock information."
        }