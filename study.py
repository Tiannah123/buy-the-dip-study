"""Hunch: 'When the S&P 500 drops 2% or more in one day, buy it. It bounces within a week.'
Rules fixed before looking at results: drop <= -2% close to close, buy next day's open, sell at the close of the 5th trading day,
5 bps round-trip cost, no overlapping trades. SPY since 1993, dividends included."""
import json, sys, numpy as np, pandas as pd
DROP, HOLD, COST, SEED = -0.02, 5, 0.0005, 7

def load(path):
    r = json.load(open(path))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    d = pd.DataFrame({"open": q["open"], "close": q["close"], "adj": r["indicators"]["adjclose"][0]["adjclose"]},
                     index=pd.to_datetime(r["timestamp"], unit="s").normalize())
    n = len(d); d = d.dropna(); d = d[~d.index.duplicated()]
    assert (d > 0).all().all() and d.index.is_monotonic_increasing
    d.attrs["dropped"] = n - len(d)
    d["aopen"] = d.open * d.adj / d.close          # open on the same dividend-adjusted scale
    d["ret"] = d.adj.pct_change()
    d["ma200"] = d.adj.rolling(200).mean()         # uses data up to that day's close only
    return d

def fwd(d, hold): return d.adj.shift(-hold) / d.aopen.shift(-1) - 1   # buy next open, sell close of day t+hold

def events(d, drop, hold):
    last, out = -10**9, []
    for i in np.flatnonzero(d.ret.values <= drop):
        if i - last >= hold and i + hold < len(d): out.append(i); last = i
    return np.array(out)

def boot(x, base, n=10000, seed=SEED):
    """Resample whole calendar years so crisis clusters stay together."""
    rng = np.random.default_rng(seed); ys = sorted(set(base.index.year))
    xs = {y: (x[x.index.year == y].sum(), (x.index.year == y).sum()) for y in ys}
    bs = {y: (base[base.index.year == y].sum(), (base.index.year == y).sum()) for y in ys}
    X = np.array([xs[y] for y in ys]); B = np.array([bs[y] for y in ys]); pick = rng.integers(0, len(ys), (n, len(ys)))
    a, b = X[pick].sum(1), B[pick].sum(1); ok = a[:, 1] > 0
    return np.percentile(a[ok, 0] / a[ok, 1] - b[ok, 0] / b[ok, 1], [2.5, 97.5])

def run(d, drop=DROP, hold=HOLD, mask=None):
    f = fwd(d, hold); m = pd.Series(True, d.index) if mask is None else mask
    base = f[m].dropna(); e = events(d, drop, hold); x = f.iloc[e]; x = x[m.iloc[e].values].dropna()
    lo, hi = boot(x, base)
    return dict(n=len(x), avg=x.mean(), after_cost=x.mean()-COST, median=x.median(), win=(x > 0).mean(), worst=x.min(), base=base.mean(), base_win=(base > 0).mean(),
                edge=x.mean()-base.mean(), lo=lo, hi=hi, sd=x.std()), x

if __name__ == "__main__":
    d = load(sys.argv[1]); d = d[d.index < "2026-12-25"]
    pd.set_option("display.width", 220); print(d.index[0].date(), d.index[-1].date(), len(d), "rows; dropped", d.attrs.get("dropped"))
    P = lambda s, r: print(f"{s:28}", " ".join(f"{k}={v:.4f}" if k != "n" else f"n={v}" for k, v in r.items()))
    r, x = run(d); P("MAIN", r)
    y = d.index.year; up = d.adj > d.ma200; ok = d.ma200.notna()
    for s, m in {"1993-2009": y <= 2009, "2010-2026": y >= 2010, "above 200d": up & ok, "below 200d": ~up & ok}.items(): P(s, run(d, mask=pd.Series(m, d.index))[0])
    s = x.sort_values(); P("drop best 5", dict(n=len(s)-5, avg=s[:-5].mean(), edge=s[:-5].mean()-r["base"]))
    P("excl 2008,2020", dict(n=(~x.index.year.isin([2008, 2020])).sum(), avg=x[~x.index.year.isin([2008, 2020])].mean()))
    print(x.groupby(x.index.year).agg(["count", "mean"]).T.round(4).to_string())
    for dr in (-.01, -.02, -.03):
        for h in (1, 5, 10): P(f"grid {dr} {h}d", run(d, dr, h)[0])
