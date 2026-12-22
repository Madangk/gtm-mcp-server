"""Read open roles from public job-board APIs (no key needed)."""
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Dict, List

URLS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{token}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{token}",
}
USER_AGENT = "gtm-mcp-server/1.0 (+https://github.com/Madangk/gtm-mcp-server)"


class JobBoardError(Exception):
    pass


def fetch(job_board: str, token: str, timeout: int = 20):
    if job_board not in URLS:
        raise JobBoardError(f"Unknown job board '{job_board}'. Use greenhouse, lever or ashby.")
    req = urllib.request.Request(URLS[job_board].format(token=token),
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise JobBoardError(f"No {job_board} job board found for '{token}'. Check the token in the careers page URL.") from e
        raise JobBoardError(f"{job_board} returned HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise JobBoardError(f"Could not reach {job_board}: {e}") from e


def normalise(job_board: str, raw) -> List[Dict]:
    out = []
    if job_board == "greenhouse":
        for j in raw.get("jobs", []):
            out.append({"title": j.get("title", ""),
                        "department": ", ".join(d.get("name", "") for d in j.get("departments") or []),
                        "location": (j.get("location") or {}).get("name", ""), "url": j.get("absolute_url", ""),
                        "posted": (j.get("first_published") or j.get("updated_at") or "")[:10]})
    elif job_board == "lever":
        for j in raw:
            cats = j.get("categories") or {}
            ts = j.get("createdAt")
            posted = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).date().isoformat() if isinstance(ts, (int, float)) else ""
            out.append({"title": j.get("text", ""), "department": cats.get("team", ""), "location": cats.get("location", ""),
                        "url": j.get("hostedUrl", ""), "posted": posted})
    elif job_board == "ashby":
        for j in raw.get("jobs", []):
            if j.get("isListed", True):
                out.append({"title": j.get("title", ""), "department": j.get("department", ""),
                            "location": j.get("location", ""), "url": j.get("jobUrl", ""),
                            "posted": (j.get("publishedAt") or "")[:10]})
    return out


def open_roles(job_board: str, token: str) -> List[Dict]:
    return normalise(job_board, fetch(job_board, token))
