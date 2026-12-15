"""Tests for DATHEON-PY-02 (task_02_stock_portfolio/portfolio.py)."""

import csv
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_MODULE_PATH = _REPO_ROOT / "task_02_stock_portfolio" / "portfolio.py"
_spec = importlib.util.spec_from_file_location("portfolio", _MODULE_PATH)
assert _spec is not None and _spec.loader is not None
portfolio_mod = importlib.util.module_from_spec(_spec)
# dataclasses resolve their module via sys.modules, so register first.
sys.modules.setdefault("portfolio", portfolio_mod)
_spec.loader.exec_module(portfolio_mod)

Holding = portfolio_mod.Holding
Portfolio = portfolio_mod.Portfolio
D = Decimal


def holding(
    ticker="AAPL", purchase="100.00", qty="10", current="120.00", source="manual"
):
    return Holding(
        ticker=ticker,
        purchase_price=D(purchase),
        quantity=D(qty),
        current_price=D(current),
        price_source=source,
    )


# --- Individual holding calculations -----------------------------------------


def test_profitable_holding_calculations():
    h = holding()
    assert h.invested_capital == D("1000.00")
    assert h.market_value == D("1200.00")
    assert h.profit_or_loss == D("200.00")
    assert h.percentage_return == D("20")


def test_loss_making_holding_calculations():
    h = holding(current="75.00")
    assert h.profit_or_loss == D("-250.00")
    assert h.percentage_return == D("-25")


def test_break_even_holding():
    h = holding(current="100.00")
    assert h.profit_or_loss == D("0.00")
    assert h.percentage_return == D("0")


def test_decimal_precision_no_float_error():
    # 0.1 * 3 in binary float is 0.30000000000000004; Decimal must be exact.
    h = holding(purchase="0.1", qty="3", current="0.2")
    assert h.invested_capital == D("0.3")
    assert h.market_value == D("0.6")


def test_fractional_shares():
    h = holding(purchase="50", qty="2.5", current="60")
    assert h.invested_capital == D("125.0")
    assert h.market_value == D("150.0")


# --- Validation ---------------------------------------------------------------


@pytest.mark.parametrize(
    "kwargs",
    [
        {"purchase": "0"},
        {"purchase": "-10"},
        {"qty": "0"},
        {"qty": "-2"},
        {"current": "0"},
        {"current": "-5"},
    ],
)
def test_non_positive_values_rejected(kwargs):
    with pytest.raises(ValueError):
        holding(**kwargs)


@pytest.mark.parametrize("bad", ["", "   ", "A B", "TOOLONGTICKERX", "!!"])
def test_invalid_tickers_rejected(bad):
    with pytest.raises(ValueError):
        holding(ticker=bad)


def test_ticker_normalised_uppercase():
    assert holding(ticker="aapl").ticker == "AAPL"
    assert holding(ticker=" brk.b ").ticker == "BRK.B"


def test_nan_and_infinity_rejected():
    with pytest.raises(ValueError):
        portfolio_mod.parse_decimal("NaN", "price")
    with pytest.raises(ValueError):
        portfolio_mod.parse_decimal("Infinity", "price")
    with pytest.raises(ValueError):
        Holding("AAPL", D("NaN"), D("1"), D("10"))


def test_parse_decimal_rejects_text():
    with pytest.raises(ValueError, match="must be a number"):
        portfolio_mod.parse_decimal("abc", "purchase price")


# --- Portfolio aggregation ----------------------------------------------------


def test_portfolio_totals_multiple_holdings():
    p = Portfolio()
    p.add(holding(ticker="AAPL", purchase="100", qty="10", current="120"))
    p.add(holding(ticker="MSFT", purchase="200", qty="5", current="180"))
    assert p.total_invested == D("2000")
    assert p.total_market_value == D("2100")
    assert p.total_profit_or_loss == D("100")
    assert p.total_percentage_return == D("5")


def test_portfolio_return_is_weighted_not_average_of_returns():
    # AAPL +20% on 1000 invested; XYZ -50% on 100 invested.
    # Weighted: (200 - 50) / 1100 = 13.6363...% ; naive average would be -15%.
    p = Portfolio()
    p.add(holding(ticker="AAPL", purchase="100", qty="10", current="120"))
    p.add(holding(ticker="XYZ", purchase="10", qty="10", current="5"))
    result = p.total_percentage_return
    assert result != D("-15")
    assert result == (D("150") / D("1100") * D("100"))


def test_empty_portfolio_return_raises():
    p = Portfolio()
    assert p.total_invested == D("0")
    with pytest.raises(ValueError, match="empty portfolio"):
        _ = p.total_percentage_return


def test_duplicate_ticker_merges_with_weighted_average_cost():
    p = Portfolio()
    p.add(holding(ticker="AAPL", purchase="100", qty="10", current="110"))
    p.add(holding(ticker="AAPL", purchase="200", qty="10", current="150"))
    assert len(p) == 1
    merged = p.holdings[0]
    assert merged.quantity == D("20")
    assert merged.purchase_price == D("150.00")  # weighted avg, not last price
    assert merged.current_price == D("150")  # latest current price
    assert merged.invested_capital == D("3000.00")


# --- Dataset handling ----------------------------------------------------------


def test_official_dataset_inspection():
    info = portfolio_mod.inspect_dataset(
        _REPO_ROOT / "task_02_stock_portfolio" / "constituents.csv"
    )
    assert info["rows"] == 503
    assert info["unique_symbols"] == 503
    assert info["duplicate_symbols"] == []
    assert info["has_price_column"] is False  # no prices in the official file
    assert "Symbol" in info["columns"]
    assert all(v == 0 for v in info["missing_per_column"].values())


def test_inspect_dataset_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        portfolio_mod.inspect_dataset(tmp_path / "nope.csv")


def test_inspect_dataset_without_symbol_column(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("Name,Price\nFoo,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Symbol"):
        portfolio_mod.inspect_dataset(bad)


def test_load_prices_csv(tmp_path):
    prices_file = tmp_path / "prices.csv"
    prices_file.write_text(
        "Ticker,CurrentPrice,Source\nAAPL,227.50,synthetic-demo\nmsft,428.10,manual\n",
        encoding="utf-8",
    )
    prices = portfolio_mod.load_prices_csv(prices_file)
    assert prices["AAPL"] == (D("227.50"), "synthetic-demo")
    assert prices["MSFT"] == (D("428.10"), "manual")


def test_load_prices_csv_rejects_bad_price(tmp_path):
    prices_file = tmp_path / "prices.csv"
    prices_file.write_text("Ticker,CurrentPrice\nAAPL,oops\n", encoding="utf-8")
    with pytest.raises(ValueError):
        portfolio_mod.load_prices_csv(prices_file)


def test_load_prices_csv_missing_columns(tmp_path):
    prices_file = tmp_path / "prices.csv"
    prices_file.write_text("Ticker,Price\nAAPL,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        portfolio_mod.load_prices_csv(prices_file)


# --- CSV export / report --------------------------------------------------------


def test_write_summary_csv_round_trip(tmp_path):
    p = Portfolio()
    p.add(holding(ticker="AAPL", purchase="100", qty="10", current="120"))
    p.add(holding(ticker="MSFT", purchase="200", qty="5", current="180"))
    out = tmp_path / "portfolio_summary.csv"
    portfolio_mod.write_summary_csv(out, p, timestamp="2026-12-15T00:00:00+00:00")

    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [r["ticker"] for r in rows] == ["AAPL", "MSFT"]  # sorted by ticker
    assert rows[0]["invested_capital"] == "1000.00"
    assert rows[0]["market_value"] == "1200.00"
    assert rows[0]["profit_or_loss"] == "200.00"
    assert rows[0]["percentage_return"] == "20.00"
    assert rows[0]["quantity"] == "10"  # not 1E+1
    assert rows[0]["valuation_timestamp"] == "2026-12-15T00:00:00+00:00"
    assert set(portfolio_mod.SUMMARY_COLUMNS) <= set(rows[0].keys())


def test_format_report_contains_totals():
    p = Portfolio()
    p.add(holding())
    report = portfolio_mod.format_report(p)
    assert "AAPL" in report
    assert "TOTAL" in report
    assert "1200.00" in report


def test_format_report_empty_portfolio():
    assert "empty" in portfolio_mod.format_report(Portfolio()).lower()


# --- Interactive collection ------------------------------------------------------


def test_collect_holdings_with_prices_lookup():
    replies = iter(["AAPL", "150", "10", "MSFT", "250", "5", "400", ""])
    printed: list[str] = []
    portfolio = portfolio_mod.collect_holdings(
        input_fn=lambda prompt="": next(replies),
        print_fn=printed.append,
        prices={"AAPL": (D("227.50"), "synthetic-demo")},
        known_tickers={"AAPL", "MSFT"},
    )
    assert len(portfolio) == 2
    by_ticker = {h.ticker: h for h in portfolio.holdings}
    assert by_ticker["AAPL"].current_price == D("227.50")  # from prices CSV
    assert by_ticker["AAPL"].price_source == "synthetic-demo"
    assert by_ticker["MSFT"].current_price == D("400")  # manually entered


def test_collect_holdings_retries_invalid_numbers():
    replies = iter(["AAPL", "oops", "150", "10", "200", ""])
    printed: list[str] = []
    portfolio = portfolio_mod.collect_holdings(
        input_fn=lambda prompt="": next(replies),
        print_fn=printed.append,
    )
    assert len(portfolio) == 1
    assert any("Invalid input" in line for line in printed)


def test_demo_portfolio_builds():
    prices = portfolio_mod.load_prices_csv(
        _REPO_ROOT / "task_02_stock_portfolio" / "sample_prices.csv"
    )
    demo = portfolio_mod.demo_portfolio(prices)
    assert len(demo) == 3
    # AAPL 10x150 + MSFT 5x250 + AMZN 8x140 = 1500 + 1250 + 1120:
    assert demo.total_invested == D("3870")
