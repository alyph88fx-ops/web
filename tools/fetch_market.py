"""Write the market data files the main page reads (run hourly by the Pages workflow).

eurusd-h1.json   {"bars": [[unix_time, open, high, low, close], ...]}  the last 120 hourly EUR/USD candles
xau-history.json [{"t": unix_time, "p": price}, ...]                   gold over the last 48 hours

Gold: Yahoo has no spot gold series, so the hourly COMEX futures closes (GC=F) are scaled onto the
current spot price from gold-api.com. That keeps the 24-hour change and the sparkline in step with
the live spot price the page shows. Any source that fails is skipped; the page falls back on its own.
"""
import json, sys, time, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (88fx-site GitHub Pages build)"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)

def yahoo(symbol, rng):
    d = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1h&range={rng}")["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    rows = zip(d["timestamp"], q["open"], q["high"], q["low"], q["close"])
    return [[t, o, h, l, c] for t, o, h, l, c in rows if None not in (o, h, l, c)]

out = sys.argv[1] if len(sys.argv) > 1 else "."
try:
    bars = yahoo("EURUSD=X", "1mo")[-120:]
    if len(bars) >= 30:
        bars = [[t] + [round(v, 5) for v in ohlc] for t, *ohlc in bars]
        json.dump({"symbol": "EURUSD", "interval": "1h", "bars": bars}, open(f"{out}/eurusd-h1.json", "w"), separators=(",", ":"))
        print("eurusd-h1.json:", len(bars), "bars")
except Exception as e:
    print("EUR/USD skipped:", e)
try:
    spot = float(get("https://api.gold-api.com/price/XAU")["price"])
    fut = yahoo("GC=F", "5d")
    cutoff = time.time() - 48 * 3600
    fut = [r for r in fut if r[0] >= cutoff]
    if len(fut) >= 6 and spot > 0:
        k = spot / fut[-1][4]
        hist = [{"t": t, "p": round(c * k, 2)} for t, _, _, _, c in fut]
        json.dump(hist, open(f"{out}/xau-history.json", "w"), separators=(",", ":"))
        print("xau-history.json:", len(hist), "points")
except Exception as e:
    print("Gold history skipped:", e)
