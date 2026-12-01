import tempfile
import unittest
from pathlib import Path

from paper_broker import PaperBroker, TradingError


class PaperBrokerTests(unittest.TestCase):
    def setUp(self):
        self.broker = PaperBroker(starting_cash=10_000, fee_bps=0)

    def order(self, **kwargs):
        base = dict(order_id="o1", symbol="AAPL", asset_type="STOCK",
                    side="BUY", quantity=1, price=100)
        base.update(kwargs)
        return self.broker.place_order(**base)

    def test_buy_and_snapshot(self):
        self.order()
        snap = self.broker.snapshot({"AAPL": 110})
        self.assertEqual(snap["mode"], "PAPER_ONLY")
        self.assertFalse(snap["live_trading"])
        self.assertEqual(snap["cash"], 9900)
        self.assertEqual(snap["equity"], 10010)
        self.assertEqual(snap["positions"][0]["unrealized_pnl"], 10)

    def test_duplicate_order_id_rejected(self):
        self.order()
        with self.assertRaisesRegex(TradingError, "duplicate"):
            self.order()

    def test_cannot_short_or_oversell(self):
        with self.assertRaisesRegex(TradingError, "Cannot short"):
            self.order(side="SELL")

    def test_order_size_limit(self):
        with self.assertRaisesRegex(TradingError, "maximum order"):
            self.order(quantity=6)

    def test_symbol_exposure_limit(self):
        for i in range(4):
            self.order(order_id=f"buy-{i}", quantity=5)
        with self.assertRaisesRegex(TradingError, "per-symbol"):
            self.order(order_id="buy-over-cap", quantity=1)

    def test_daily_loss_lockout_still_allows_risk_reducing_sell(self):
        self.order(quantity=5)
        with self.assertRaisesRegex(TradingError, "Daily loss limit"):
            self.order(order_id="blocked-buy", quantity=1, price=50)
        sold = self.order(order_id="risk-reducing-sell", side="SELL",
                          quantity=1, price=50)
        self.assertEqual(sold["side"], "SELL")

    def test_no_leverage(self):
        for i in range(20):
            self.order(order_id=f"cash-drain-{i}", quantity=5)
        with self.assertRaisesRegex(TradingError, "Insufficient"):
            self.order(order_id="no-margin", symbol="MSFT", quantity=1)

    def test_crypto_supported(self):
        result = self.order(symbol="BTC-USD", asset_type="CRYPTO")
        self.assertEqual(result["asset_type"], "CRYPTO")

    def test_bad_price_rejected(self):
        with self.assertRaisesRegex(TradingError, "positive"):
            self.order(price=float("nan"))

    def test_ledger_appends_only_fills(self):
        with tempfile.TemporaryDirectory() as tmp:
            broker = PaperBroker(starting_cash=10_000, fee_bps=0,
                                 ledger_path=str(Path(tmp) / "fills.jsonl"))
            broker.place_order(order_id="x", symbol="BTC-USD", asset_type="CRYPTO",
                               side="BUY", quantity=0.01, price=50_000)
            self.assertEqual(len((Path(tmp) / "fills.jsonl").read_text().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
