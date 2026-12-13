"""Uber Trend Crypto Index | Python 3.10+"""
import argparse
from datetime import date, timedelta
from random import Random
from math import exp
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ASSETS = ["XRP", "SOL", "DOGE", "BCH"]
NAMES = ASSETS + ["Cash"]


def prices(file=None):
    if file:
        p = pd.read_excel(file, usecols="A:E", engine="openpyxl").dropna(how="all")
        p.columns = ["Date"] + ASSETS
        p = p.set_index("Date")
        p.index = pd.to_datetime(p.index)
    else:
        rng = Random(42)
        p = pd.DataFrame([[exp(rng.gauss(0, .04)) for _ in ASSETS] for _ in range(513)],
                         index=pd.bdate_range("2023-01-03", periods=513), columns=ASSETS).cumprod()
    if len(p) < 6 or p.index.hasnans or not p.index.is_monotonic_increasing or p.index.has_duplicates:
        raise ValueError("At least six unique dates in increasing order required")
    p = p.astype(float)
    if not np.isfinite(p.values).all() or (p <= 0).any().any():
        raise ValueError("Check for missing, stale or invalid cached prices")
    return p


def select(scores):
    x, s, d, b = scores
    top = max(scores)
    if x == top:
        return "XRP"
    if s == top:
        return "SOL"
    if d == min(scores):
        return "DOGE"
    if b == top:
        return "BCH"
    return "Cash"


def run(p):
    returns = p.pct_change(fill_method=None)
    def slope(values):
        x = np.arange(len(values)) - (len(values)-1)/2
        return abs(x @ values / (x @ x))
    scores = pd.DataFrame({a: returns[a].rolling(3 if a=="XRP" else 4).apply(slope, raw=True)
                           for a in ASSETS})
    scores.iloc[4,1] = slope(returns.SOL.iloc[2:5].values)
    signal = scores.iloc[4:].apply(select, axis=1)
    out = pd.DataFrame(index=signal.index)
    out.index.name = "Date"
    out["Signal"] = signal
    out["Held"] = signal.shift(1).fillna("Cash")
    for name, column in [("Lagged","Held"), ("Same row","Signal")]:
        r = np.array([row.get(asset, 0.) for (_,row),asset in
                      zip(returns.loc[out.index].iterrows(), out[column])])
        r[0] = 0.
        out[name] = 100 * (1+r).cumprod()
    equal = returns.loc[out.index].mean(axis=1)
    equal.iloc[0] = 0.
    out["Equal weight"] = 100 * (1+equal).cumprod()
    for name in ["Lagged","Equal weight","Same row"]:
        out[name+" DD"] = out[name]/out[name].cummax()-1
    return out


def checks(p, out):
    assert select([1,2,4,3]) == "Cash"
    assert select([2,3,1,4]) == "DOGE"
    assert select([4,4,4,4]) == "XRP"
    assert out.Held.iloc[1:].tolist() == out.Signal.iloc[:-1].tolist()
    changed = p.copy()
    changed.iloc[-1,0] *= 2
    test = run(changed)
    assert test.Held.equals(out.Held)
    assert test.iloc[:-1].equals(out.iloc[:-1])


def plot(out, label):
    navy, green, gold = "#172F49", "#007C78", "#B85725"
    fig, axes = plt.subplots(2,2,figsize=(13,8))
    fig.subplots_adjust(top=.80, bottom=.13, left=.08, right=.96, wspace=.28, hspace=.55)
    fig.text(.065,.92,"Uber Trend Crypto Index",fontsize=25,weight="bold",color=navy)
    fig.text(.065,.865,f"{label}    /    {out.index[0]:%d %b %Y} – {out.index[-1]:%d %b %Y}    /    GROSS SIMULATION",color=green,weight="bold")
    a,b,c,d = axes.flat
    for ax,title in zip(axes.flat,["Growth of 100","Drawdown from peak (%)","Exposure by observation (%)","Timing diagnostic  /  log scale"]):
        ax.set_title(title,loc="left",weight="bold",color=navy,pad=12)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y",alpha=.18)
        ax.tick_params(length=0,colors=navy,labelsize=9)
        if ax != c:
            ax.set_xticks(out.index[np.linspace(0,len(out)-1,5).astype(int)])
            ax.set_xticklabels([t.strftime("%b %y") for t in out.index[np.linspace(0,len(out)-1,5).astype(int)]])
    for name,color in [("Equal weight",navy),("Lagged",green)]:
        a.plot(out.index,out[name],label=name,color=color)
        b.plot(out.index,100*out[name+" DD"],color=color)
    a.legend(frameon=False)
    freq = out.Held.iloc[1:].value_counts(normalize=True).reindex(NAMES,fill_value=0)*100
    bars = c.bar(NAMES,freq,color=[green]*4+[navy],width=.58)
    c.bar_label(bars,fmt="%.1f",padding=3)
    c.set_ylim(0,max(freq)*1.22)
    for name,color in [("Same row",gold),("Lagged",green)]:
        d.semilogy(out.index,out[name],label="Same row (look-ahead)" if name=="Same row" else name,color=color)
    d.legend(frameon=False)
    fig.text(.065,.04,"Both portfolios start at 100. Same-row results use information unavailable before the return. Fees and slippage excluded.",color=navy)
    fig.savefig("charts.png",dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file",nargs="?")
    args = parser.parse_args()
    p = prices(args.file)
    out = run(p)
    checks(p,out)
    out.to_csv("index.csv")
    plot(out, "LOCAL PRICES" if args.file else "SYNTHETIC DEMO")
    print(out.iloc[-1])
    print(out[["Lagged DD","Equal weight DD"]].min())
