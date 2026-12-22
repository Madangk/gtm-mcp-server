# GTM MCP Server

Sales and go-to-market tools that **Claude can use directly**, through the [Model Context Protocol](https://modelcontextprotocol.io) (MCP). Connect it to Claude Desktop or Claude Code and ask in plain English:

> *"Is Northwind Payments worth reaching out to this week? Their careers page is on Greenhouse."*
> *"Here are my notes from today's call with Bluepeak. Score it on MEDDPICC and tell me what to ask next."*
> *"They spend $40K a month on their warehouse with 6 data engineers. Build me a 3-year business case."*
> *"Here's 12 months of usage for this account. Are they ready for a committed contract?"*

Claude picks the right tool, runs it, and explains the result.

Built by **Madan Gopal Koushik**, Senior Enterprise Account Executive (data infrastructure, cloud, SaaS, cybersecurity), with AI coding tools. It brings my other GTM projects into one place Claude can call.

---

## Tools

| Tool | What it does | Based on |
|---|---|---|
| `get_open_roles` | Lists a company's open roles from its public Greenhouse, Lever or Ashby job board | [buying-signal-tracker](https://github.com/Madangk/buying-signal-tracker) |
| `score_buying_signals` | Scores job titles for buying signals → Hot / Warm / Cold, plus a reason to reach out | [buying-signal-tracker](https://github.com/Madangk/buying-signal-tracker) |
| `meddpicc_scorecard` | Scores a deal 0-3 on each MEDDPICC element → health, commit-readiness, top gaps, next questions | [meddpicc-deal-kit](https://github.com/Madangk/meddpicc-deal-kit) |
| `roi_estimate` | 3-year data platform business case: costs, net savings, ROI, payback | [cloud-roi-calculator](https://github.com/Madangk/cloud-roi-calculator) |
| `commit_recommendation` | Fits a usage trend → ready to commit, expand, under-use or churn risk, with a commit amount | [usage-to-commit](https://github.com/Madangk/usage-to-commit) |

Also included:
- **Prompts:** `account_brief` (a one-page account brief using the tools plus web search) and `call_review` (a MEDDPICC review of call notes)
- **Resource:** `gtm://meddpicc/question-bank`, discovery questions for every MEDDPICC element

Every tool is read-only, and the only one that goes online is `get_open_roles`, which reads public job boards.

## Set it up in Claude Desktop

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), a small Python launcher, installed once.

1. Open Claude Desktop → **Settings → Developer → Edit Config**.
2. Add this to `claude_desktop_config.json`:

   ```json
   {
     "mcpServers": {
       "gtm-tools": {
         "command": "uvx",
         "args": ["--from", "git+https://github.com/Madangk/gtm-mcp-server", "gtm-mcp"]
       }
     }
   }
   ```

3. Restart Claude Desktop. The tools show up under the tools (🔨) icon.

**Claude Code:**

```bash
claude mcp add gtm-tools -- uvx --from git+https://github.com/Madangk/gtm-mcp-server gtm-mcp
```

**Without uv:** `pip install git+https://github.com/Madangk/gtm-mcp-server`, then use `gtm-mcp` as the command.

## Example

> **You:** Score this deal. The CTO confirmed the latency problem is costing them merchants, and Priya (Head of Data) is pushing for us. We haven't met the economic buyer, and I don't know their procurement process. They're also looking at tuning what they have.
>
> **Claude** *(calls `meddpicc_scorecard` with pain 3, champion 2, metrics 2, economic buyer 1, competition 2, the rest 0)*: This deal is **10/24, Developing**, so it isn't ready to forecast as commit. The biggest gaps are decision criteria, decision process and paper process. Ask next: "What would a POC have to prove?" and "Walk me through the steps from now to signature."

## How it works

```mermaid
flowchart LR
    A[You ask Claude<br/>in plain English] --> B[Claude Desktop /<br/>Claude Code]
    B -- MCP over stdio --> C[gtm-mcp server]
    C --> D[signals · meddpicc<br/>roi · usage]
    C --> E[Public job boards<br/>Greenhouse · Lever · Ashby]
    D --> B
    E --> B
```

| Path | What it does |
|---|---|
| `gtm_mcp/server.py` | MCP server: tool schemas, prompts and resource (official MCP Python SDK v2, `MCPServer`) |
| `gtm_mcp/signals.py` | Keyword and seniority scoring of job titles |
| `gtm_mcp/meddpicc.py` | Scorecard, commit rules and question bank |
| `gtm_mcp/roi.py` | 3-year ROI model |
| `gtm_mcp/usage.py` | Trend fit, forecast and commit recommendation |
| `gtm_mcp/jobboards.py` | Public job-board fetchers |
| `tests/` | 16 tests, including end-to-end calls through a real MCP client: `python -m unittest discover tests` |

Inputs are checked by the tool schemas. For example, a MEDDPICC score of 7 is rejected with a clear error instead of producing a wrong answer.

## Develop

```bash
git clone https://github.com/Madangk/gtm-mcp-server
cd gtm-mcp-server
pip install -e .
python -m unittest discover tests
```

Needs Python 3.10+.

## Related

[pipeline-analytics](https://github.com/Madangk/pipeline-analytics) · [usage-to-commit](https://github.com/Madangk/usage-to-commit) · [buying-signal-tracker](https://github.com/Madangk/buying-signal-tracker) · [cloud-roi-calculator](https://github.com/Madangk/cloud-roi-calculator) · [meddpicc-deal-kit](https://github.com/Madangk/meddpicc-deal-kit) · [account-research-agent](https://github.com/Madangk/account-research-agent)

📫 [Connect with me on LinkedIn](https://www.linkedin.com/in/madankoushik/) · 🌐 [Portfolio](https://madangk.github.io/madankoushikportfolio/)
