"""Capacity, concurrency, and unit-economics estimates from explicit assumptions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    users: int = 10000
    daily_active_share: float = 0.2
    questions_per_active_user: float = 5
    peak_hour_share: float = 0.15
    burst_factor: float = 5
    input_tokens: int = 3000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5


def estimate(load: Load) -> dict[str, float]:
    """Estimate request rates, concurrency, token volume, and model spend."""
    # Total daily questions = total users x active share x questions per active user.
    questions = load.users * load.daily_active_share * load.questions_per_active_user
    # Peak arrival rate spreads the peak hour's share of questions over 3,600 seconds.
    peak = questions * load.peak_hour_share / 3600
    # Short traffic spikes exceed steady peak-hour arrivals by the burst multiplier.
    burst = peak * load.burst_factor
    # Only cache misses trigger a model call and consume tokens.
    miss_share = 1 - load.cache_hit_share
    calls = questions * miss_share
    # Daily token totals scale model calls by average prompt and completion lengths.
    input_tokens = calls * load.input_tokens
    output_tokens = calls * load.output_tokens
    # Daily spend sums input and output token costs priced per million tokens.
    cost_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000
    return {
        "questions_per_day": questions,
        "average_per_second": questions / 86_400,
        "peak_per_second": peak,
        "burst_per_second": burst,
        # Little's law: concurrent calls = burst call arrival rate x average model latency.
        "model_calls_in_flight": burst * miss_share * load.model_seconds,
        "input_tokens_per_day": input_tokens,
        "output_tokens_per_day": output_tokens,
        "model_cost_per_day": cost_day,
        "model_cost_per_month": cost_day * 30,
    }


def price_per_user(
    model_month: float, fixed_month: float, users: int, gross_margin: float
) -> dict[str, float]:
    """Compute monthly cost per user and target price for a given gross margin."""
    if users <= 0:
        raise ValueError("users must be positive")
    if not 0 <= gross_margin < 1:
        raise ValueError("gross_margin must be between 0 (inclusive) and 1 (exclusive)")
    # Cost per user spreads total monthly model and fixed expenses across all users.
    cost_per_user = (model_month + fixed_month) / users
    # Price = cost / (1 - margin) so (price - cost) / price equals gross_margin.
    price = cost_per_user / (1 - gross_margin)
    return {"cost_per_user": cost_per_user, "price_per_user": price}
