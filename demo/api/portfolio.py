"""Stock portfolio performance tracker (DATHEON-PY-02).

Calculations use ``Decimal`` (never binary float) so money results are
exact and reproducible. The official S&P 500 dataset contains symbols and
company metadata but **no prices** (verified in ``inspect_dataset``), so
current prices come from manual entry or a clearly labelled prices CSV
such as ``sample_prices.csv`` — synthetic demo prices are never presented
as live market data.

Run it with::

    python task_02_stock_portfolio/portfolio.py            # interactive
    python task_02_stock_portfolio/portfolio.py --demo     # canned demo
    python task_02_stock_portfolio/portfolio.py --prices sample_prices.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

CENT = Decimal("0.01")
HUNDRED = Decimal("100")

DEFAULT_DATASET = Path(__file__).with_name("constituents.csv")
DEFAULT_PRICES = Path(__file__).with_name("sample_prices.csv")
DEFAULT_OUTPUT = Path("portfolio_summary.csv")

SUMMARY_COLUMNS = [
    "ticker",
    "purchase_price",
    "quantity",
    "current_price",
    "invested_capital",
    "market_value",
    "profit_or_loss",
    "percentage_return",
    "price_source",
    "valuation_timestamp",
]


def parse_decimal(raw: str, field: str) -> Decimal:
    """Parse *raw* as a Decimal, raising ValueError naming *field*.

    NaN/Infinity are rejected: ``Decimal("NaN")`` parses successfully but
    every ordering comparison with it is False, so it would otherwise
    sneak past the ``> 0`` validation in Holding.
    """
    try:
        value = Decimal(str(raw).strip())
    except InvalidOperation:
        raise ValueError(f"{field} must be a number, got {raw!r}") from None
    if not value.is_finite():
        raise ValueError(f"{field} must be a finite number, got {raw!r}")
    return value


def money(value: Decimal) -> Decimal:
    """Quantise a monetary amount to cents (ROUND_HALF_UP)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def normalise_ticker(raw: str) -> str:
    """Normalise and validate a ticker symbol, returning it uppercased."""
    ticker = raw.strip().upper()
    if (
        not ticker
        or len(ticker) > 10
        or not all(c.isalnum() or c in ".-" for c in ticker)
    ):
        raise ValueError(f"invalid ticker symbol: {raw!r}")
    return ticker


@dataclass(frozen=True)
class Holding:
    """One stock position. All money/quantity values are Decimal."""

    ticker: str
    purchase_price: Decimal
    quantity: Decimal
    current_price: Decimal
    price_source: str = "manual"

    def __post_init__(self) -> None:
        object.__setattr__(self, "ticker", normalise_ticker(self.ticker))
        for name, value in (
            ("purchase price", self.purchase_price),
            ("quantity", self.quantity),
            ("current price", self.current_price),
        ):
            if not value.is_finite():
                raise ValueError(f"{name} must be a finite number")
        if self.purchase_price <= 0:
            raise ValueError("purchase price must be greater than zero")
        if self.quantity <= 0:
            raise ValueError("quantity must be greater than zero")
        if self.current_price <= 0:
            raise ValueError(
                "current price must be greater than zero "
                "(a missing/zero price cannot be valued)"
            )

    @property
    def invested_capital(self) -> Decimal:
        return self.purchase_price * self.quantity

    @property
    def market_value(self) -> Decimal:
        return self.current_price * self.quantity

    @property
    def profit_or_loss(self) -> Decimal:
        return self.market_value - self.invested_capital

    @property
    def percentage_return(self) -> Decimal:
        """Percentage return; invested capital is always > 0 by validation."""
        return self.profit_or_loss / self.invested_capital * HUNDRED


def merged_holding(existing: Holding, new: Holding) -> Holding:
    """Merge a repeat purchase of the same ticker.

    Quantities add; the purchase price becomes the quantity-weighted
    average (the economically correct cost basis); the newest current
    price wins because it describes the same shares today. Nothing is
    silently overwritten — the previous position shapes the result.
    """
    if existing.ticker != new.ticker:
        raise ValueError(f"cannot merge {new.ticker} into {existing.ticker}")
    total_qty = existing.quantity + new.quantity
    weighted_purchase = (existing.invested_capital + new.invested_capital) / total_qty
    return Holding(
        ticker=existing.ticker,
        purchase_price=weighted_purchase,
        quantity=total_qty,
        current_price=new.current_price,
        price_source=new.price_source,
    )


class Portfolio:
    """A collection of holdings keyed by ticker."""

    def __init__(self) -> None:
        self._holdings: dict[str, Holding] = {}

    def add(self, holding: Holding) -> None:
        """Add a holding, merging weighted-average cost on duplicate tickers."""
        existing = self._holdings.get(holding.ticker)
        if existing is None:
            self._holdings[holding.ticker] = holding
        else:
            self._holdings[holding.ticker] = merged_holding(existing, holding)

    @property
    def holdings(self) -> tuple[Holding, ...]:
        """All holdings sorted by ticker (stable output order)."""
        return tuple(self._holdings[t] for t in sorted(self._holdings))

    def __len__(self) -> int:
        return len(self._holdings)

    @property
    def total_invested(self) -> Decimal:
        return sum((h.invested_capital for h in self._holdings.values()), Decimal("0"))

    @property
    def total_market_value(self) -> Decimal:
        return sum((h.market_value for h in self._holdings.values()), Decimal("0"))

    @property
    def total_profit_or_loss(self) -> Decimal:
        return self.total_market_value - self.total_invested

    @property
    def total_percentage_return(self) -> Decimal:
        """Weighted portfolio return (NOT an average of holding returns)."""
        invested = self.total_invested
        if invested == 0:
            raise ValueError("cannot compute a return for an empty portfolio")
        return self.total_profit_or_loss / invested * HUNDRED


def inspect_dataset(path: Path) -> dict[str, object]:
    """Inspect a ticker dataset CSV (headers, rows, duplicates, missing).

    Returns a plain dict of facts so tests and the CLI share one
    implementation. Raises FileNotFoundError/ValueError for missing or
    malformed files (e.g. no ``Symbol`` column).
    """
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or "Symbol" not in reader.fieldnames:
            raise ValueError(f"{path} has no 'Symbol' column")
        rows = list(reader)
    symbols = [row["Symbol"].strip() for row in rows]
    seen: set[str] = set()
    duplicates: list[str] = []
    for symbol in symbols:
        if symbol in seen and symbol not in duplicates:
            duplicates.append(symbol)
        seen.add(symbol)
    missing = {
        col: sum(1 for row in rows if not (row.get(col) or "").strip())
        for col in reader.fieldnames
    }
    return {
        "columns": list(reader.fieldnames),
        "rows": len(rows),
        "unique_symbols": len(seen),
        "duplicate_symbols": duplicates,
        "missing_per_column": missing,
        "has_price_column": any("price" in col.lower() for col in reader.fieldnames),
    }


def load_ticker_dataset(path: Path) -> dict[str, dict[str, str]]:
    """Load a ticker dataset into ``{SYMBOL: row}`` (last row wins)."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or "Symbol" not in reader.fieldnames:
            raise ValueError(f"{path} has no 'Symbol' column")
        dataset: dict[str, dict[str, str]] = {}
        for row in reader:
            symbol = (row.get("Symbol") or "").strip().upper()
            if symbol:
                dataset[symbol] = row
    return dataset


def load_prices_csv(path: Path) -> dict[str, tuple[Decimal, str]]:
    """Load ``Ticker,CurrentPrice[,Source]`` prices.

    Returns ``{ticker: (price, source)}``.
    """
    prices: dict[str, tuple[Decimal, str]] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if "Ticker" not in fields or "CurrentPrice" not in fields:
            raise ValueError(f"{path} must have Ticker and CurrentPrice columns")
        for line_no, row in enumerate(reader, start=2):
            ticker = normalise_ticker(row["Ticker"])
            price = parse_decimal(row["CurrentPrice"], f"line {line_no} CurrentPrice")
            if price <= 0:
                raise ValueError(f"line {line_no}: current price must be > 0")
            source = (row.get("Source") or "csv").strip() or "csv"
            prices[ticker] = (price, source)
    return prices


def write_summary_csv(
    path: Path, portfolio: Portfolio, timestamp: str | None = None
) -> Path:
    """Write the portfolio summary CSV; returns the path written."""
    stamp = timestamp or datetime.now(UTC).isoformat(timespec="seconds")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SUMMARY_COLUMNS)
        writer.writeheader()
        for h in portfolio.holdings:
            writer.writerow(
                {
                    "ticker": h.ticker,
                    "purchase_price": f"{money(h.purchase_price):.2f}",
                    "quantity": format(h.quantity.normalize(), "f"),
                    "current_price": f"{money(h.current_price):.2f}",
                    "invested_capital": f"{money(h.invested_capital):.2f}",
                    "market_value": f"{money(h.market_value):.2f}",
                    "profit_or_loss": f"{money(h.profit_or_loss):.2f}",
                    "percentage_return": f"{money(h.percentage_return):.2f}",
                    "price_source": h.price_source,
                    "valuation_timestamp": stamp,
                }
            )
    return path


def format_report(portfolio: Portfolio) -> str:
    """Render a plain-text performance report (holdings + weighted totals)."""
    if len(portfolio) == 0:
        return "Portfolio is empty — no holdings to report."
    lines = [
        f"{'Ticker':<8} {'Invested':>12} {'Market':>12} "
        f"{'Profit/Loss':>12} {'Return %':>9}"
    ]
    for h in portfolio.holdings:
        lines.append(
            f"{h.ticker:<8} {money(h.invested_capital):>12.2f} "
            f"{money(h.market_value):>12.2f} {money(h.profit_or_loss):>12.2f} "
            f"{money(h.percentage_return):>9.2f}"
        )
    lines.append("-" * len(lines[0]))
    lines.append(
        f"{'TOTAL':<8} {money(portfolio.total_invested):>12.2f} "
        f"{money(portfolio.total_market_value):>12.2f} "
        f"{money(portfolio.total_profit_or_loss):>12.2f} "
        f"{money(portfolio.total_percentage_return):>9.2f}"
    )
    return "\n".join(lines)


def _ask_decimal(
    prompt: str,
    input_fn: Callable[[str], str],
    print_fn: Callable[[str], None],
) -> Decimal:
    """Prompt until a valid Decimal > 0 is entered (or input ends)."""
    while True:
        raw = input_fn(prompt)  # EOFError propagates to caller by design
        try:
            value = parse_decimal(raw, prompt.strip())
        except ValueError as exc:
            print_fn(f"Invalid input: {exc}. Please try again.")
            continue
        if value <= 0:
            print_fn("Value must be greater than zero. Please try again.")
            continue
        return value


def collect_holdings(
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    prices: dict[str, tuple[Decimal, str]] | None = None,
    known_tickers: set[str] | None = None,
) -> Portfolio:
    """Interactively collect holdings until an empty ticker is entered."""
    portfolio = Portfolio()
    print_fn("Enter holdings (blank ticker to finish).")
    while True:
        raw_ticker = input_fn("Ticker symbol: ")
        if not raw_ticker.strip():
            break
        try:
            ticker = normalise_ticker(raw_ticker)
        except ValueError as exc:
            print_fn(f"Invalid input: {exc}. Please try again.")
            continue
        if known_tickers is not None and ticker not in known_tickers:
            print_fn(f"Note: {ticker} is not in the reference dataset.")
        purchase = _ask_decimal("Purchase price per share: ", input_fn, print_fn)
        quantity = _ask_decimal("Quantity: ", input_fn, print_fn)
        if prices is not None and ticker in prices:
            current, source = prices[ticker]
            print_fn(f"Current price for {ticker}: {current} ({source})")
        else:
            current = _ask_decimal("Current price per share: ", input_fn, print_fn)
            source = "manual"
        portfolio.add(
            Holding(
                ticker=ticker,
                purchase_price=purchase,
                quantity=quantity,
                current_price=current,
                price_source=source,
            )
        )
        print_fn(f"Added {ticker}.")
    return portfolio


DEMO_HOLDINGS = (
    ("AAPL", "150.00", "10"),
    ("MSFT", "250.00", "5"),
    ("AMZN", "140.00", "8"),
)


def demo_portfolio(prices: dict[str, tuple[Decimal, str]]) -> Portfolio:
    """Build the canned demo portfolio priced from *prices* (synthetic)."""
    portfolio = Portfolio()
    for ticker, purchase, qty in DEMO_HOLDINGS:
        current, source = prices[ticker]
        portfolio.add(
            Holding(
                ticker=ticker,
                purchase_price=Decimal(purchase),
                quantity=Decimal(qty),
                current_price=current,
                price_source=source,
            )
        )
    return portfolio


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description="Stock portfolio tracker.")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="run the canned demo portfolio using the prices CSV",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="S&P 500 ticker dataset CSV (reference/validation only, no prices)",
    )
    parser.add_argument(
        "--prices",
        type=Path,
        default=None,
        help="prices CSV with Ticker,CurrentPrice[,Source] columns",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"summary CSV to write (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    prices: dict[str, tuple[Decimal, str]] = {}
    prices_path = args.prices or (DEFAULT_PRICES if args.demo else None)
    if prices_path is not None:
        try:
            prices = load_prices_csv(prices_path)
        except (OSError, ValueError) as exc:
            print(f"Could not load prices from {prices_path}: {exc}", file=sys.stderr)
            return 1

    known: set[str] | None = None
    if args.dataset.exists():
        try:
            known = set(load_ticker_dataset(args.dataset))
        except (OSError, ValueError) as exc:
            print(
                f"Warning: could not load dataset {args.dataset}: {exc}",
                file=sys.stderr,
            )

    try:
        if args.demo:
            portfolio = demo_portfolio(prices)
        else:
            portfolio = collect_holdings(prices=prices or None, known_tickers=known)
    except EOFError:
        print("\nInput ended — no report generated.")
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted — no report generated.")
        return 1

    print(format_report(portfolio))
    if len(portfolio) == 0:
        print("No holdings entered; no CSV written.")
        return 0
    write_summary_csv(args.output, portfolio)
    print(f"Summary written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# --- Vercel serverless handler (demo) ---
import json as _json
from http.server import BaseHTTPRequestHandler as _BaseRequestHandler


class handler(_BaseRequestHandler):
    def _send(self, payload, status=200):
        body = _json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        return _json.loads(raw.decode() or "{}")

    def do_GET(self):
        prices = load_prices_csv(DEFAULT_PRICES) if DEFAULT_PRICES.exists() else {}
        if not prices:
            self._send({"ok": True, "service": "portfolio", "demo": None})
            return
        demo = demo_portfolio(prices)
        self._send(
            {
                "ok": True,
                "service": "portfolio",
                "demo": {
                    "total_invested": str(money(demo.total_invested)),
                    "total_market_value": str(money(demo.total_market_value)),
                    "total_profit_or_loss": str(money(demo.total_profit_or_loss)),
                    "total_percentage_return": str(money(demo.total_percentage_return)),
                },
            }
        )

    def do_POST(self):
        try:
            data = self._read()
            holding = Holding(
                ticker=str(data.get("ticker", "")),
                purchase_price=parse_decimal(
                    str(data.get("purchase_price", "")), "purchase_price"
                ),
                quantity=parse_decimal(str(data.get("quantity", "")), "quantity"),
                current_price=parse_decimal(
                    str(data.get("current_price", "")), "current_price"
                ),
                price_source=str(data.get("price_source", "manual")),
            )
            self._send(
                {
                    "ticker": holding.ticker,
                    "invested_capital": str(money(holding.invested_capital)),
                    "market_value": str(money(holding.market_value)),
                    "profit_or_loss": str(money(holding.profit_or_loss)),
                    "percentage_return": str(money(holding.percentage_return)),
                }
            )
        except Exception as exc:
            self._send({"error": str(exc)}, status=400)

    def log_message(self, *args):
        pass
