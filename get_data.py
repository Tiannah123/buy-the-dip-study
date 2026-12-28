"""Downloads daily SPY prices from Yahoo Finance into spy.json. The price file itself is not shared here."""
import urllib.request
u = "https://query1.finance.yahoo.com/v8/finance/chart/SPY?period1=728265600&period2=1798400000&interval=1d&events=div"
open("spy.json", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
