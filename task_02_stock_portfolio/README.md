# Task 2 — Stock Portfolio Performance Tracker

## Official objective

Build an investment portfolio tracking utility. The program allows users
to enter stock ticker symbols, buy prices, and share quantities. It
computes total portfolio value, percentage gain/loss per holding, and
automatically logs the transaction summary to an external CSV file.

Suggested approach: store positions in a dictionary, look up current
ticker prices (from the sample CSV or live via requests/yfinance),
calculate total invested capital vs current market value, and write
results to `portfolio_summary.csv` with the built-in `csv` module.

## Required deliverable

Functional script `portfolio.py` with formatted console output and a
generated `portfolio_summary.csv`.

## Official dataset

S&P 500 ticker dataset (constituents CSV) provided via the Datheon
dashboard; a local copy has been downloaded for DATHEON-PY-02.

## Relevant Python concepts

- Dictionaries and structured data
- Arithmetic and percentage gain/loss calculations
- File I/O with the `csv` module (reading tickers, writing summaries)
- Functions, type hints and explicit error handling
- Automated tests for calculations

## Implementation status

Not started
