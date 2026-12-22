"""Commit recommendation from monthly consumption (same approach as github.com/Madangk/usage-to-commit)."""
import math
from typing import Dict, List

GROWTH_CAP = 0.05          # max monthly growth used in the forecast
Z = 1.28                   # ~10th percentile band
MAX_VS_RUN_RATE = 1.15     # never recommend more than run-rate + 15%
MIN_COMMIT = 50000
MAX_VOLATILITY = 0.30
ROUND_TO = 5000
TIERS = [(500000, 0.20), (150000, 0.15), (50000, 0.10)]


def _fit(values: List[float]):
    ys = [math.log(max(v, 1.0)) for v in values]
    n = len(ys)
    mx, my = (n - 1) / 2, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in range(n))
    slope = sum((x - mx) * (y - my) for x, y in enumerate(ys)) / sxx if sxx else 0.0
    intercept = my - slope * mx
    resid = [y - (intercept + slope * x) for x, y in enumerate(ys)]
    sigma = math.sqrt(sum(r * r for r in resid) / (n - 2)) if n > 2 else 0.0
    return slope, intercept, sigma


def commit_recommendation(monthly_spend: List[float], plan: str = "on_demand", annual_commit: float = 0) -> Dict:
    hist = [float(v) for v in monthly_spend]
    while hist and hist[0] <= 0:
        hist.pop(0)
    if len(hist) < 6:
        return {"status": "Too early", "rationale": f"Need at least 6 months of usage (got {len(hist)})."}

    slope, intercept, sigma = _fit(hist)
    growth = math.exp(slope) - 1
    s = min(slope, math.log(1 + GROWTH_CAP))
    last = intercept + slope * (len(hist) - 1)
    forecast = sum(math.exp(last + s * (t + 1)) for t in range(12))
    low = forecast * math.exp(-Z * sigma)
    run_rate = sum(hist[-3:]) / len(hist[-3:]) * 12
    recent = (sum(hist[-3:]) / sum(hist[-6:-3])) if len(hist) >= 6 and sum(hist[-6:-3]) else 1.0
    commit = math.floor(min(low, run_rate * MAX_VS_RUN_RATE) / ROUND_TO) * ROUND_TO
    base = {"monthly_growth": round(growth, 4), "volatility": round(sigma, 3), "run_rate_annual": round(run_rate),
            "forecast_next_12m": round(forecast), "forecast_next_12m_conservative": round(low)}

    if growth <= -0.03 or recent < 0.70:
        return {**base, "status": "Churn risk", "value_at_risk": round(run_rate),
                "rationale": "Usage is falling. Find out what changed before renewal or before it goes to zero."}
    if plan == "committed" and annual_commit > 0:
        util = run_rate / annual_commit
        base["utilisation"] = round(util, 3)
        if util >= 1.10:
            new = max(commit, annual_commit)
            return {**base, "status": "Expand", "recommended_commit": new, "uplift": new - annual_commit,
                    "rationale": f"Running at {util:.0%} of commit. Offer an early renewal at the higher commit."}
        if util < 0.75:
            return {**base, "status": "Under-use", "unused_commit": round(annual_commit - run_rate),
                    "rationale": f"Using {util:.0%} of commit. Build an adoption plan; the renewal may shrink."}
        return {**base, "status": "Healthy", "rationale": f"Using {util:.0%} of commit."}
    if sigma > MAX_VOLATILITY:
        return {**base, "status": "Volatile usage", "recommended_commit": math.floor(commit * 0.6 / ROUND_TO) * ROUND_TO,
                "rationale": "Spend swings too much for a full commit. Offer prepaid credits or a small starter commit."}
    if commit >= MIN_COMMIT:
        discount = next(d for floor, d in TIERS if commit >= floor)
        return {**base, "status": "Ready to commit", "recommended_commit": commit, "discount": discount,
                "customer_saving": round(forecast * discount),
                "rationale": "Steady usage. Commit is the lower of the conservative forecast and run-rate + 15%."}
    return {**base, "status": "Grow first",
            "rationale": f"Supportable commit is below the {MIN_COMMIT:,} minimum. Grow use cases first."}
