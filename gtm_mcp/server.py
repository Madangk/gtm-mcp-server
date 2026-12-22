"""MCP server: exposes the GTM tools to Claude (Claude Desktop, Claude Code or any MCP client).

Run directly:   gtm-mcp            (after `pip install .`)
           or:  python -m gtm_mcp.server
"""
from typing import Annotated, Dict, List, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__
from .jobboards import JobBoardError, open_roles
from .meddpicc import question_bank_markdown, scorecard
from .roi import modernisation_roi
from .signals import score_titles
from .usage import commit_recommendation

server = MCPServer(
    name="GTM Tools",
    version=__version__,
    instructions=(
        "Sales tools for enterprise B2B selling. Use get_open_roles and score_buying_signals to judge whether an "
        "account is worth reaching out to now; meddpicc_scorecard to qualify a deal from what the seller knows; "
        "roi_estimate to build a business case from the buyer's numbers; commit_recommendation to decide whether "
        "a usage-based customer is ready for a committed contract. Always say which inputs were assumed."
    ),
)
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

Score = Annotated[int, Field(ge=0, le=3, description="0 unknown, 1 assumed, 2 confirmed by one contact, 3 confirmed and agreed")]


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def get_open_roles(
    job_board: Annotated[Literal["greenhouse", "lever", "ashby"], Field(description="Which job board the company's careers page uses")],
    board_token: Annotated[str, Field(description="The company's board name from its careers URL, e.g. 'acme' in jobs.lever.co/acme")],
) -> List[Dict]:
    """List a company's open roles from its public Greenhouse, Lever or Ashby job board."""
    try:
        return open_roles(job_board, board_token.strip())
    except JobBoardError as e:
        raise ValueError(str(e)) from e


@server.tool(annotations=READ_ONLY)
def score_buying_signals(
    job_titles: Annotated[List[str], Field(description="Open job titles at one account")],
) -> Dict:
    """Score an account's open roles for buying signals (data leadership, data platform, security, AI/ML, platform hiring).
    Returns a score, Hot/Warm/Cold status, the matching roles and a one-line reason to reach out."""
    return score_titles(job_titles)


@server.tool(annotations=READ_ONLY)
def meddpicc_scorecard(
    metrics: Score = 0, economic_buyer: Score = 0, decision_criteria: Score = 0, decision_process: Score = 0,
    paper_process: Score = 0, identify_pain: Score = 0, champion: Score = 0, competition: Score = 0,
) -> Dict:
    """Score a deal on MEDDPICC (each element 0-3). Returns the total out of 24, deal health, whether it can be
    forecast as commit, the top 3 gaps and the questions to ask next."""
    return scorecard({"metrics": metrics, "economic_buyer": economic_buyer, "decision_criteria": decision_criteria,
                      "decision_process": decision_process, "paper_process": paper_process,
                      "identify_pain": identify_pain, "champion": champion, "competition": competition})


@server.tool(annotations=READ_ONLY)
def roi_estimate(
    platform_monthly: Annotated[float, Field(ge=0, description="Current data platform spend per month")],
    engineers: Annotated[float, Field(ge=0, description="Data / platform engineers")],
    engineer_cost: Annotated[float, Field(ge=0, description="Cost per engineer per year")],
    migration_cost: Annotated[float, Field(ge=0, description="One-time migration cost")],
    data_growth: Annotated[float, Field(description="Data growth per year, decimal (0.3 = 30%)")] = 0.3,
    ops_share: Annotated[float, Field(ge=0, le=1, description="Share of engineer time on tuning and ops, decimal")] = 0.3,
    analysts: Annotated[float, Field(ge=0, description="Analysts and dashboard users")] = 0,
    wait_hours_per_week: Annotated[float, Field(ge=0, description="Hours per analyst per week lost to slow queries")] = 0,
    analyst_hourly_cost: Annotated[float, Field(ge=0, description="Cost per analyst hour")] = 0,
    platform_cost_change: Annotated[float, Field(description="Change in platform cost, decimal; negative = cheaper")] = -0.2,
    ops_reduction: Annotated[float, Field(ge=0, le=1, description="Reduction in ops time, decimal")] = 0.4,
    wait_reduction: Annotated[float, Field(ge=0, le=1, description="Reduction in query wait time, decimal")] = 0.5,
) -> Dict:
    """Estimate the 3-year ROI of moving to a new data platform: yearly costs, net savings, ROI and payback."""
    return modernisation_roi(platform_monthly, data_growth, engineers, ops_share, engineer_cost, analysts,
                             wait_hours_per_week, analyst_hourly_cost, platform_cost_change, ops_reduction,
                             wait_reduction, migration_cost)


@server.tool(name="commit_recommendation", annotations=READ_ONLY)
def commit_recommendation_tool(
    monthly_spend: Annotated[List[float], Field(min_length=1, description="Monthly spend, oldest first (ideally 12 months)")],
    plan: Annotated[Literal["on_demand", "committed"], Field(description="Current plan")] = "on_demand",
    annual_commit: Annotated[float, Field(ge=0, description="Current annual commit, if committed")] = 0,
) -> Dict:
    """For a usage-based customer: fit the growth trend, forecast 12 months, and say whether they are ready to commit,
    should expand, are under-using, or are a churn risk, with a recommended commit amount."""
    return commit_recommendation(monthly_spend, plan, annual_commit)


@server.resource("gtm://meddpicc/question-bank", name="MEDDPICC question bank", mime_type="text/markdown")
def meddpicc_questions() -> str:
    """Discovery questions for each MEDDPICC element."""
    return question_bank_markdown()


@server.prompt(name="account_brief", title="Account brief")
def account_brief(company: str, what_you_sell: str) -> str:
    """One-page account brief with buying signals and MEDDPICC discovery questions."""
    return (
        f"Research {company} for an enterprise seller. What I sell: {what_you_sell}.\n\n"
        "1. If you can find their careers page on Greenhouse, Lever or Ashby, call get_open_roles, then "
        "score_buying_signals on the titles.\n"
        "2. Use web search for recent signals (funding, launches, leadership changes, regulation).\n"
        "3. Write a one-page brief: Snapshot, Why now, Pain hypothesis, Buying group, MEDDPICC gaps with one "
        "discovery question each, and a 2-3 sentence point of view for the first meeting.\n"
        "Mark every fact as confirmed (with a source) or inferred. Never invent names or numbers."
    )


@server.prompt(name="call_review", title="MEDDPICC call review")
def call_review(call_notes: str) -> str:
    """Score a sales call against MEDDPICC and plan the next call."""
    return (
        "Review these sales call notes like a sales manager. Score each MEDDPICC element 0-3 using only what the "
        "notes show, then call meddpicc_scorecard with those scores. Report the scorecard, the top 3 gaps, the "
        "questions to ask next, and any risks the seller may be missing.\n\nCALL NOTES:\n" + call_notes
    )


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
