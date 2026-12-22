"""3-year ROI of modernising a data platform (same model as github.com/Madangk/cloud-roi-calculator)."""
from typing import Dict

WORK_WEEKS = 48


def modernisation_roi(platform_monthly: float, data_growth: float, engineers: float, ops_share: float,
                      engineer_cost: float, analysts: float, wait_hours_per_week: float, analyst_hourly_cost: float,
                      platform_cost_change: float, ops_reduction: float, wait_reduction: float,
                      migration_cost: float, years: int = 3) -> Dict:
    """Percentages are decimals (0.2 = 20%). platform_cost_change is negative when the new platform is cheaper."""
    ops_now = engineers * ops_share * engineer_cost
    wait_now = analysts * wait_hours_per_week * WORK_WEEKS * analyst_hourly_cost
    rows = []
    for y in range(1, years + 1):
        platform_now = platform_monthly * 12 * (1 + data_growth) ** (y - 1)
        current = platform_now + ops_now + wait_now
        new = (platform_now * (1 + platform_cost_change) + ops_now * (1 - ops_reduction) +
               wait_now * (1 - wait_reduction) + (migration_cost if y == 1 else 0))
        rows.append({"year": y, "current_cost": round(current), "new_cost": round(new), "savings": round(current - new)})
    total_now = sum(r["current_cost"] for r in rows)
    total_new = sum(r["new_cost"] for r in rows)
    net = total_now - total_new
    monthly = (rows[0]["current_cost"] - (rows[0]["new_cost"] - migration_cost)) / 12
    payback = 0 if migration_cost <= 0 else (round(migration_cost / monthly, 1) if monthly > 0 else None)
    return {
        "years": rows, "total_current": total_now, "total_new": total_new, "net_savings": net,
        "roi": round(net / migration_cost, 3) if migration_cost > 0 else None,
        "payback_months": payback, "monthly_run_rate_saving": round(monthly),
        "note": "Illustrative estimate from the inputs given. Validate the assumptions with the buyer in a POC.",
    }
