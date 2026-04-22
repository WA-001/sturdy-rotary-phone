from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict


class MarketType(str, Enum):
    SPOT = "spot"
    FUTURES = "futures"
    ARBITRAGE = "arbitrage"
    HOLD = "hold"


@dataclass(slots=True)
class ExchangeFeeModel:
    name: str
    spot_maker: float
    spot_taker: float
    futures_maker: float
    futures_taker: float
    withdrawal: float = 0.0


@dataclass(slots=True)
class MarketSnapshot:
    symbol: str
    spot_price: float
    futures_price: float
    price_change_1h: float
    btc_change_1h: float
    sol_change_1h: float
    sentiment_score: float
    funding_rate: float
    spread_bps: float
    volatility_score: float
    exchange_prices: Dict[str, float] = field(default_factory=dict)


@dataclass(slots=True)
class Decision:
    action: MarketType
    confidence: float
    reason: str
    target_notional: float
    stop_loss_pct: float
    take_profit_pct: float
