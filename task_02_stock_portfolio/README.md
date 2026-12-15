# Task 2 — Stock Portfolio Performance Tracker

## Official objective

Build an investment portfolio tracking utility. The program allows users
to enter stock ticker symbols, buy prices, and share quantities. It
computes total portfolio value, percentage gain/loss per holding, and
automatically logs the transaction summary to an external CSV file.

## Required deliverable

Functional script `portfolio.py` with formatted console output and a
generated `portfolio_summary.csv`. ✅ Implemented (DATHEON-PY-02).

## How to run

```bash
python task_02_stock_portfolio/portfolio.py
# Interactive: enter ticker, purchase price, quantity, current price
# (blank ticker finishes). Prices are looked up automatically when a
# prices CSV contains the ticker.

python task_02_stock_portfolio/portfolio.py --demo
# Canned demo portfolio priced from sample_prices.csv (synthetic prices).

python task_02_stock_portfolio/portfolio.py \
    --prices task_02_stock_portfolio/sample_prices.csv \
    --output portfolio_summary.csv
```

Options: `--dataset` (default `constituents.csv` beside the script —
used only to warn about tickers not in the S&P 500 list), `--prices`,
`--output` (default `portfolio_summary.csv` in the current directory;
gitignored).

## Calculations (Decimal throughout)

Per holding: invested = purchase × quantity; market = current × quantity;
profit/loss = market − invested; return % = profit/loss ÷ invested × 100.
Portfolio return is **weighted**: total profit/loss ÷ total invested × 100
— never an average of per-holding percentages. All arithmetic uses
`decimal.Decimal` (quantised to cents, ROUND_HALF_UP, for display/export);
`NaN`/`Infinity` inputs are rejected explicitly.

Duplicate tickers are **merged, not overwritten**: quantities add and the
purchase price becomes the quantity-weighted average cost basis.

## Dataset inspection (official S&P 500 file)

`constituents.csv` (503 rows) was inspected programmatically
(`inspect_dataset`): columns are Symbol, Security, GICS Sector, GICS
Sub-Industry, Headquarters Location, Date added, CIK, Founded — **there
is no price column**, no duplicate symbols, and no missing values.
Current prices therefore come from manual entry or a prices CSV.

`sample_prices.csv` (AAPL/MSFT/AMZN/GOOGL/META/NVDA) contains clearly
labelled **synthetic demo prices** (`Source = synthetic-demo`) for
offline reproducibility. They are not live market prices and are marked
as such in every generated summary (`price_source` column). No paid or
live API is required to run the program.

## CSV output

Columns: `ticker, purchase_price, quantity, current_price,
invested_capital, market_value, profit_or_loss, percentage_return,
price_source, valuation_timestamp` (UTC ISO-8601). Generated files are
gitignored (`portfolio_summary.csv`).

## Tests

```bash
python -m pytest tests/test_portfolio.py -q   # 35 tests
```

Covered: profitable/loss/break-even holdings, Decimal precision,
fractional shares, weighted-vs-average return, duplicate merge with
weighted-average cost, all validation paths (non-positive, NaN/Inf,
invalid tickers), official-dataset inspection facts, prices-CSV parsing
errors, summary-CSV round-trip, report formatting, interactive
collection with price lookup and retry-on-invalid.

Demo verification: `--demo` reports invested 3870.00, market 6057.90,
profit/loss 2187.90, weighted return 56.53%.

## Relevant Python concepts

Dictionaries, `dataclasses`, `Decimal` arithmetic, `csv` module
read/write, data validation design, weighted aggregation, `argparse`,
injectable I/O for testable interaction, UTC timestamps.

## Known limitations

- Prices are manual or fixture-based (no live feed; by design for
  reproducibility and zero cost).
- The reference dataset validates symbols only; it cannot price them.
- Corporate actions (splits/dividends) are out of scope.

## Implementation status

Complete — verified by automated tests and `--demo`/interactive runs.
