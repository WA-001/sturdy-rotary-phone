from __future__ import annotations

from fastapi import FastAPI

from trading.engine import RuleAwareAllocator, StrategyConfig
from trading.models import ExchangeFeeModel, MarketSnapshot

app = FastAPI(title="Multi-Exchange Strategy API", version="0.1.0")

FEE_TABLE = {
    "binance": ExchangeFeeModel(
        name="binance",
        spot_maker=0.10,
        spot_taker=0.10,
        futures_maker=0.02,
        futures_taker=0.05,
        withdrawal=0.05,
    ),
    "bybit": ExchangeFeeModel(
        name="bybit",
        spot_maker=0.10,
        spot_taker=0.10,
        futures_maker=0.02,
        futures_taker=0.055,
        withdrawal=0.05,
    ),
    "okx": ExchangeFeeModel(
        name="okx",
        spot_maker=0.08,
        spot_taker=0.10,
        futures_maker=0.02,
        futures_taker=0.05,
        withdrawal=0.04,
    ),
}
allocator = RuleAwareAllocator(FEE_TABLE, StrategyConfig())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/decide")
def decide(payload: MarketSnapshot) -> dict[str, object]:
    result = allocator.decide(payload)
    return {
        "action": result.action.value,
        "confidence": result.confidence,
        "reason": result.reason,
        "target_notional": result.target_notional,
        "stop_loss_pct": result.stop_loss_pct,
        "take_profit_pct": result.take_profit_pct,
    }
