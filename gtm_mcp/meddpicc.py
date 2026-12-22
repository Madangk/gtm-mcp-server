"""MEDDPICC scorecard: score each element 0-3, get deal health, gaps and the next questions to ask."""
from typing import Dict

ELEMENTS = {
    "metrics": ("Metrics", ["What does success look like in 6 months, in numbers?",
                            "What is this problem costing you per month today?"]),
    "economic_buyer": ("Economic buyer", ["Who signs off on a project of this size?",
                                          "Can we get 20 minutes with them to confirm the priority?"]),
    "decision_criteria": ("Decision criteria", ["What will you use to compare options?",
                                                "What would a POC have to prove?"]),
    "decision_process": ("Decision process", ["Walk me through the steps from now to signature.",
                                              "How did you buy the last tool like this?"]),
    "paper_process": ("Paper process", ["What happens after you decide: security, legal, procurement?",
                                        "How long did your last vendor take to get through procurement?"]),
    "identify_pain": ("Identify pain", ["What made you look at this now?",
                                        "What happens if nothing changes for 6 months?"]),
    "champion": ("Champion", ["Why does this matter to you personally?",
                              "Can you help me get time with the economic buyer?"]),
    "competition": ("Competition", ["What else are you considering, including doing nothing?",
                                    "What do you like about the other options?"]),
}
SCALE = "0 unknown, 1 assumed by the seller, 2 confirmed by one contact, 3 confirmed and agreed by the buying group"


def scorecard(scores: Dict[str, int]) -> Dict:
    unknown = set(scores) - set(ELEMENTS)
    if unknown:
        raise ValueError(f"Unknown MEDDPICC elements: {', '.join(sorted(unknown))}")
    for k, v in scores.items():
        if not isinstance(v, int) or not 0 <= v <= 3:
            raise ValueError(f"{k} must be a whole number from 0 to 3 (got {v})")
    full = {k: scores.get(k, 0) for k in ELEMENTS}
    total = sum(full.values())
    status = "Strong" if total >= 17 else "Developing" if total >= 10 else "Early or at risk"
    blockers = [ELEMENTS[k][0] for k in ("economic_buyer", "champion") if full[k] == 0]
    gaps = sorted(((k, v) for k, v in full.items() if v < 3), key=lambda kv: kv[1])
    return {
        "total": total, "out_of": 24, "status": status,
        "can_forecast_commit": total >= 17 and not blockers,
        "commit_blockers": blockers,
        "elements": {ELEMENTS[k][0]: v for k, v in full.items()},
        "top_gaps": [{"element": ELEMENTS[k][0], "score": v, "ask_next": ELEMENTS[k][1]} for k, v in gaps[:3]],
        "scale": SCALE,
        "guidance": {"Strong": "Forecast it, and lock the paper process into a mutual action plan.",
                     "Developing": "Close the lowest-scoring gaps before committing a date.",
                     "Early or at risk": "Don't forecast yet. Focus on pain, champion and economic buyer."}[status],
    }


def question_bank_markdown() -> str:
    lines = ["# MEDDPICC question bank", "", f"Scoring: {SCALE}.", ""]
    for name, qs in ELEMENTS.values():
        lines += [f"## {name}"] + [f"- {q}" for q in qs] + [""]
    return "\n".join(lines)
