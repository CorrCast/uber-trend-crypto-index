# Uber Trend Crypto Index

A four-asset rotation study in XRP, Solana, Dogecoin and Bitcoin Cash. Does selecting one asset from recent changes in returns outperform holding 25% of each over the same intervals?

![Historical growth of 100 for lagged selection and equal weighting](growth.svg)

## Results from the workbook snapshot

Both series start at 100 on January 9, 2023 after four warm-up returns. The final observation is January 17, 2025. Prices were read from the Excel cache. The 508 intervals span one to four calendar days.

| Gross simulation | Ending index | Cumulative return | Maximum drawdown |
| --- | ---: | ---: | ---: |
| Prior signal | 1,729.41 | +1,629.41% | −39.74% |
| Equal weight | 1,027.72 | +927.72% | −39.80% |

**The gap widened late.** On October 31, 2024 the two indices stood at 463.98 and 407.13. By the end of the sample the gap had grown from 56.85 to 701.69 points. Both experienced drawdowns near 40%.

## What the signal measures

For each asset, regress recent simple returns on consecutive row numbers and take the absolute slope. A steep decline in returns can score as highly as a steep increase. This measures how quickly returns change, without regard to direction.

The implementation preserves the workbook's asymmetric rules so that changing execution timing is the only change to selection.

1. Use three returns for XRP and four for the other assets. Solana uses three on the first signal only.
2. Check the assets in the order below. Stop at the first qualifying asset.
3. Hold that asset over the following interval. If none qualifies, earn zero in cash. Reset the equal-weight comparison to 25% per asset at each observation.

| Priority | Qualifying rule | Intervals held | Share |
| --- | --- | ---: | ---: |
| XRP | Largest absolute slope | 170 | 33.5% |
| SOL | Largest absolute slope | 144 | 28.3% |
| DOGE | **Smallest** absolute slope | 35 | 6.9% |
| BCH | Largest absolute slope | 68 | 13.4% |
| Cash | No match | 91 | 17.9% |

DOGE can take priority over BCH when both qualify. When DOGE has the largest slope, the model can instead sit in cash. Whether the reversed rank and different lookbacks were intentional remains open.

## Audit of signal timing

The original Excel selector uses the return for an interval to determine which asset earned that same interval's return. It ends at **15,415.35**. This figure contains look-ahead bias and is shown only to diagnose the timing issue. The Python replay matched all 509 original selector levels and the benchmark after rebasing to the same start.

The lagged version uses the prior observation's signal. It still assumes execution at the signal close. The allocation changed 370 times including the first entry. No trading costs, slippage, cash interest or execution delay are included. The underlying price timestamps, exchange alignment and out-of-sample performance have not been verified.

## Run the study

Download [trend.py](trend.py) and use Python 3.10 or later.

```bash
python -m pip install numpy pandas matplotlib openpyxl
python trend.py
python trend.py "prices.xlsx"
```

The first run uses a deterministic synthetic series to demonstrate the calculations. The optional second run requires your own workbook. Put dates, XRP, SOL, DOGE and BCH closes in columns A–E of the first sheet with headers in row 1. Use Excel dates in ascending order and positive prices. Save recalculated values before running if source cells contain formulas.

Each run overwrites **index.csv** and **charts.png**. The CSV distinguishes the signal at each close from the asset held during the interval ending at that close. The script checks selection priority, cash and the lag by changing the final XRP price and verifying that it cannot change the holding for that interval.

The public repository includes the historical comparison chart and the model. Recreating those exact values requires the original price snapshot, which is excluded from the public files.
