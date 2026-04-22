from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from trading.models import Decision, ExchangeFeeModel, MarketSnapshot, MarketType


@dataclass(slots=True)
class StrategyConfig:
    max_notional: float = 100.0
    risk_per_trade: float = 0.02
    min_expected_edge_bps: float = 8.0
    max_allowed_drawdown_pct: float = 3.0


class RuleAwareAllocator:
    """Evaluates spot/futures/arbitrage opportunities with exchange fees."""

    def __init__(self, fees: Dict[str, ExchangeFeeModel], config: StrategyConfig):
        self.fees = fees
        self.config = config

    def decide(self, snap: MarketSnapshot) -> Decision:
        futures_score = self._score_futures(snap)
        spot_score = self._score_spot(snap)
        arb_score = self._score_arbitrage(snap)

        score_map = {
            MarketType.FUTURES: futures_score,
            MarketType.SPOT: spot_score,
            MarketType.ARBITRAGE: arb_score,
        }
        action, score = max(score_map.items(), key=lambda item: item[1])

        if score < 0.52:
            return Decision(
                action=MarketType.HOLD,
                confidence=round(score, 3),
                reason="No edge above threshold after fees and cross-market checks.",
                target_notional=0.0,
                stop_loss_pct=0.0,
                take_profit_pct=0.0,
            )

        notional = self.config.max_notional * min(score, 1.0)
        stop_loss = 0.9 if action == MarketType.FUTURES else 1.5
        take_profit = 1.2 if action == MarketType.FUTURES else 0.8

        reason = (
            f"{action.value} selected: score={score:.3f}, "
            f"btc1h={snap.btc_change_1h:.2f}%, sol1h={snap.sol_change_1h:.2f}%, "
            f"sentiment={snap.sentiment_score:.2f}."
        )
        return Decision(
            action=action,
            confidence=round(score, 3),
            reason=reason,
            target_notional=round(notional, 2),
            stop_loss_pct=stop_loss,
            take_profit_pct=take_profit,
        )

    def _score_futures(self, snap: MarketSnapshot) -> float:
        trend_bearish = (snap.btc_change_1h < -0.4 and snap.sol_change_1h < -0.6)
        momentum = -snap.price_change_1h
        fee_penalty = self._average_fee("futures_taker") * 100
        funding_penalty = max(snap.funding_rate * 10000, 0)

        raw = 0.45
        raw += 0.20 if trend_bearish else 0.0
        raw += min(max(momentum / 3.5, 0.0), 0.22)
        raw += min(max(-snap.sentiment_score, 0.0), 0.13)
        raw -= min((fee_penalty + funding_penalty) / 120, 0.22)
        raw += min(snap.volatility_score / 10, 0.06)
        return max(min(raw, 1.0), 0.0)

    def _score_spot(self, snap: MarketSnapshot) -> float:
        trend_bullish = snap.btc_change_1h > 0.35 and snap.sentiment_score > 0
        fee_penalty = self._average_fee("spot_taker") * 100

        raw = 0.42
        raw += 0.20 if trend_bullish else 0.0
        raw += min(max(snap.price_change_1h / 3.5, 0.0), 0.2)
        raw += min(max(snap.sentiment_score, 0.0), 0.12)
        raw -= min(fee_penalty / 110, 0.18)
        raw -= 0.05 if snap.sol_change_1h < -0.8 and snap.btc_change_1h < -0.6 else 0.0
        return max(min(raw, 1.0), 0.0)

    def _score_arbitrage(self, snap: MarketSnapshot) -> float:
        if len(snap.exchange_prices) < 2:
            return 0.0

        prices: List[float] = list(snap.exchange_prices.values())
        spread_pct = ((max(prices) - min(prices)) / min(prices)) * 100
        fee_cost = self._roundtrip_arb_fee_pct()

        raw = 0.30
        edge = spread_pct - fee_cost
        raw += min(max(edge / 0.8, 0.0), 0.58)
        raw -= 0.05 if snap.volatility_score > 9 else 0.0
        return max(min(raw, 1.0), 0.0)

    def _average_fee(self, field_name: str) -> float:
        values = [getattr(model, field_name) for model in self.fees.values()]
        return sum(values) / len(values)

    def _roundtrip_arb_fee_pct(self) -> float:
        spot_taker = self._average_fee("spot_taker") * 100
        withdrawal = self._average_fee("withdrawal")
        return spot_taker * 2 + withdrawal
