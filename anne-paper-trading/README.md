# ANNE Paper Trading Simulator

An offline, deterministic paper broker for **stocks and crypto**. It is deliberately separate from brokerage/exchange integrations.

## Safety boundary

- Always reports `PAPER_ONLY`; no live-order function or network client exists.
- Prices are supplied by the caller. The simulator does not fetch quotes or imply that a quote is current.
- Cash-only: no margin, leverage, short selling, withdrawals, deposits, or transfers.
- Default limits: 5% of equity per order, 20% per-symbol exposure, 2% daily loss lockout, 5 bps simulated fee.
- Duplicate order IDs are rejected. Fills can be appended to a local JSONL audit ledger.
- This is a software simulator, not investment advice or a prediction of performance.

## Run

Requires Python 3.10+; standard library only.

```sh
cd anne-paper-trading
python -m unittest -v
```

Example:

```python
from paper_broker import PaperBroker

broker = PaperBroker(starting_cash=100_000)
broker.place_order(order_id="demo-1", symbol="BTC-USD", asset_type="CRYPTO",
                   side="BUY", quantity=0.001, price=65000.00)
print(broker.snapshot({"BTC-USD": 65100.00}))
```

The supplied price is an example input, not a market quote. Integrate with ANNE only behind authenticated read-only portfolio access and explicit paper-order approval. Do not connect a live brokerage or exchange adapter to this module.
