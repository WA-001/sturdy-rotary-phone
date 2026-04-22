from __future__ import annotations

from trading.engine import RuleAwareAllocator, StrategyConfig
from trading.models import ExchangeFeeModel, MarketSnapshot


def build_allocator() -> RuleAwareAllocator:
    fees = {
        "exchange_a": ExchangeFeeModel("exchange_a", 0.09, 0.1, 0.02, 0.05, 0.03),
        "exchange_b": ExchangeFeeModel("exchange_b", 0.1, 0.1, 0.025, 0.055, 0.05),
        "exchange_c": ExchangeFeeModel("exchange_c", 0.08, 0.09, 0.02, 0.045, 0.04),
    }
    return RuleAwareAllocator(fees, StrategyConfig(max_notional=250))


def demo() -> None:
    allocator = build_allocator()
    snapshot = MarketSnapshot(
        symbol="SOLUSDT",
        spot_price=14.50,
        futures_price=14.39,
        price_change_1h=-2.8,
        btc_change_1h=-1.3,
        sol_change_1h=-2.6,
        sentiment_score=-0.42,
        funding_rate=0.00025,
        spread_bps=16,
        volatility_score=7.2,
        exchange_prices={
            "exchange_a": 14.50,
            "exchange_b": 14.46,
            "exchange_c": 14.59,
        },
    )
    decision = allocator.decide(snapshot)
    print("Decision:", decision)


if __name__ == "__main__":
    demo()
