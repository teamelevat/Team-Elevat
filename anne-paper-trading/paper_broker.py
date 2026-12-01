"""Offline, cash-only paper trading simulator. No broker or exchange connectivity."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import json
import math


class TradingError(ValueError):
    """A simulated order was rejected by a safety rule."""


@dataclass
class Position:
    symbol: str
    asset_type: str
    quantity: float
    average_price: float


@dataclass
class Fill:
    order_id: str
    timestamp: str
    side: str
    symbol: str
    asset_type: str
    quantity: float
    price: float
    fee: float
    notional: float


class PaperBroker:
    """A deterministic paper broker. Prices are caller-supplied; no market data is fetched."""

    def __init__(
        self,
        starting_cash: float = 100_000.0,
        fee_bps: float = 5.0,
        max_order_fraction: float = 0.05,
        max_symbol_exposure_fraction: float = 0.20,
        max_daily_loss_fraction: float = 0.02,
        ledger_path: Optional[str] = None,
    ):
        values = (starting_cash, fee_bps, max_order_fraction,
                  max_symbol_exposure_fraction, max_daily_loss_fraction)
        if not all(math.isfinite(v) for v in values):
            raise TradingError("All configuration values must be finite.")
        if starting_cash <= 0 or fee_bps < 0:
            raise TradingError("Starting cash must be positive and fees non-negative.")
        if not 0 < max_order_fraction <= 1:
            raise TradingError("max_order_fraction must be in (0, 1].")
        if not 0 < max_symbol_exposure_fraction <= 1:
            raise TradingError("max_symbol_exposure_fraction must be in (0, 1].")
        if not 0 < max_daily_loss_fraction < 1:
            raise TradingError("max_daily_loss_fraction must be in (0, 1).")

        self.starting_cash = float(starting_cash)
        self.cash = float(starting_cash)
        self.fee_rate = fee_bps / 10_000
        self.max_order_fraction = max_order_fraction
        self.max_symbol_exposure_fraction = max_symbol_exposure_fraction
        self.max_daily_loss_fraction = max_daily_loss_fraction
        self.positions: dict[str, Position] = {}
        self.fills: list[Fill] = []
        self.seen_order_ids: set[str] = set()
        self.ledger_path = Path(ledger_path) if ledger_path else None
        self.day = datetime.now(timezone.utc).date().isoformat()
        self.day_start_equity = self.starting_cash

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _roll_day(self, equity: float) -> None:
        today = self._now().date().isoformat()
        if today != self.day:
            self.day = today
            self.day_start_equity = equity

    def equity(self, prices: dict[str, float]) -> float:
        total = self.cash
        for symbol, position in self.positions.items():
            price = prices.get(symbol, position.average_price)
            self._validate_price(price)
            total += position.quantity * price
        return total

    def snapshot(self, prices: Optional[dict[str, float]] = None) -> dict:
        prices = prices or {}
        equity = self.equity(prices)
        positions = []
        for symbol, p in sorted(self.positions.items()):
            mark = prices.get(symbol, p.average_price)
            positions.append({**asdict(p), "mark_price": mark,
                              "market_value": p.quantity * mark,
                              "unrealized_pnl": p.quantity * (mark - p.average_price)})
        return {"mode": "PAPER_ONLY", "live_trading": False, "cash": round(self.cash, 8),
                "equity": round(equity, 8), "positions": positions,
                "realized_pnl": round(sum(
                    (f.price * f.quantity if f.side == "SELL" else -f.price * f.quantity)
                    - f.fee for f in self.fills), 8),
                "fills": [asdict(f) for f in self.fills]}

    @staticmethod
    def _validate_price(price: float) -> None:
        if not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
            raise TradingError("A finite, positive caller-supplied price is required.")

    def _persist(self, fill: Fill) -> None:
        if self.ledger_path:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(asdict(fill), sort_keys=True) + "\n")

    def place_order(self, *, order_id: str, symbol: str, asset_type: str,
                    side: str, quantity: float, price: float) -> dict:
        if not order_id or order_id in self.seen_order_ids:
            raise TradingError("A unique, non-empty order_id is required (duplicate rejected).")
        if not symbol or symbol.strip() != symbol:
            raise TradingError("A non-empty normalized symbol is required.")
        if asset_type not in {"STOCK", "CRYPTO"}:
            raise TradingError("asset_type must be STOCK or CRYPTO.")
        if side not in {"BUY", "SELL"}:
            raise TradingError("side must be BUY or SELL.")
        self._validate_price(price)
        if not isinstance(quantity, (int, float)) or not math.isfinite(quantity) or quantity <= 0:
            raise TradingError("Quantity must be finite and positive.")

        notional = float(quantity) * float(price)
        fee = notional * self.fee_rate
        marked_equity = self.equity({symbol: price})
        self._roll_day(marked_equity)
        if side == "BUY" and (marked_equity <= 0 or marked_equity < self.day_start_equity * (1 - self.max_daily_loss_fraction)):
            raise TradingError("Daily loss limit reached; new buys are blocked. Risk-reducing sells remain allowed.")
        if notional > marked_equity * self.max_order_fraction:
            raise TradingError("Order exceeds maximum order-notional limit.")

        current = self.positions.get(symbol)
        current_qty = current.quantity if current else 0.0
        if side == "BUY":
            if notional + fee > self.cash:
                raise TradingError("Insufficient simulated cash; leverage is disabled.")
            current_value = current_qty * price
            if current_value + notional > marked_equity * self.max_symbol_exposure_fraction:
                raise TradingError("Order exceeds per-symbol exposure limit.")
            new_qty = current_qty + quantity
            avg = ((current_qty * current.average_price if current else 0.0) + notional) / new_qty
            self.cash -= notional + fee
            self.positions[symbol] = Position(symbol, asset_type, new_qty, avg)
        else:
            if not current or quantity > current_qty + 1e-12:
                raise TradingError("Cannot short or sell more than the simulated position.")
            self.cash += notional - fee
            remaining = current_qty - quantity
            if remaining <= 1e-12:
                del self.positions[symbol]
            else:
                self.positions[symbol] = Position(symbol, asset_type, remaining, current.average_price)

        fill = Fill(order_id, self._now().isoformat(), side, symbol, asset_type,
                    float(quantity), float(price), fee, notional)
        self.seen_order_ids.add(order_id)
        self.fills.append(fill)
        self._persist(fill)
        return asdict(fill)
