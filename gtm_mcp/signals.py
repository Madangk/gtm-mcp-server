"""Score an account's open roles for hiring-based buying signals."""
import re
from collections import Counter
from typing import Dict, List, Optional

DEFAULT_SIGNALS = [
    {"name": "Data leadership hire", "weight": 5,
     "keywords": ["head of data", "director of data", "vp of data", "vp data", "chief data officer",
                  "data engineering manager", "head of analytics", "director of analytics"]},
    {"name": "Data platform hiring", "weight": 3,
     "keywords": ["data engineer", "analytics engineer", "data platform", "data infrastructure", "data architect",
                  "etl", "dbt", "spark", "kafka", "snowflake", "databricks", "clickhouse"]},
    {"name": "Security hiring", "weight": 3,
     "keywords": ["security engineer", "appsec", "application security", "cloud security", "security architect",
                  "ciso", "detection engineer", "pki"]},
    {"name": "AI / ML build-out", "weight": 2,
     "keywords": ["machine learning", "ml engineer", "ai engineer", "mlops", "llm", "applied scientist"]},
    {"name": "Platform / cloud scaling", "weight": 2,
     "keywords": ["platform engineer", "site reliability", "sre", "devops", "cloud engineer", "infrastructure engineer"]},
]
SENIOR = ["senior", "sr", "staff", "principal", "lead", "head", "director", "vp", "chief"]
SENIOR_MULTIPLIER = 1.5
HOT, WARM = 15, 6


def _pattern(k: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9])" + re.escape(k.lower()) + r"(?![a-z0-9])")


_COMPILED = sorted(
    [{"name": s["name"], "weight": s["weight"], "patterns": [_pattern(k) for k in s["keywords"]]} for s in DEFAULT_SIGNALS],
    key=lambda s: s["weight"], reverse=True)
_SENIOR = [_pattern(k) for k in SENIOR]


def match_title(title: str) -> Optional[Dict]:
    t = title.lower()
    for s in _COMPILED:
        if any(p.search(t) for p in s["patterns"]):
            score = s["weight"] * (SENIOR_MULTIPLIER if any(p.search(t) for p in _SENIOR) else 1)
            return {"title": title, "signal": s["name"], "score": score}
    return None


def score_titles(titles: List[str]) -> Dict:
    matches = sorted((m for m in (match_title(t) for t in titles) if m), key=lambda m: -m["score"])
    score = round(sum(m["score"] for m in matches), 1)
    status = "Hot" if score >= HOT else "Warm" if score >= WARM else "Cold"
    totals = Counter()
    for m in matches:
        totals[m["signal"]] += m["score"]
    if matches:
        lead, others = matches[0], len(matches) - 1
        more = f", plus {others} more relevant role{'s' if others != 1 else ''}" if others else ""
        point = f"{lead['signal']}: '{lead['title']}'{more}."
    else:
        point = "No relevant hiring right now."
    return {
        "score": score, "status": status, "open_roles": len(titles), "relevant_roles": len(matches),
        "signals": dict(Counter(m["signal"] for m in matches)), "top_signal": totals.most_common(1)[0][0] if totals else None,
        "matches": matches[:10], "talking_point": point,
        "scoring": f"Weights: leadership 5, data/security 3, AI/platform 2; senior titles x{SENIOR_MULTIPLIER}. Hot >= {HOT}, Warm >= {WARM}.",
    }
