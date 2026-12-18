"""LinkedIn Desk. Local-only MCP over standard input and output."""
import html
import os
import re
import sqlite3
import webbrowser
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

app = FastMCP("LinkedIn Desk", instructions="Read desk://guide. Browser opens are handoffs only. Never request credentials.")
ROOT = Path(os.getenv("DESK_HOME", Path.home() / ".linkedin-desk")).resolve()
BASE = "https://www.linkedin.com/"
PAGES = dict(login="login", feed="feed/", inbox="messaging/", jobs="jobs/",
             network="mynetwork/", analytics="analytics/creator/content/")
Kind = Literal["post", "message", "comment", "headline", "about"]
TARGET = dict(post="feed", message="inbox", comment="feed", headline="feed", about="feed")
LIMIT = dict(post=3000, message=2000, comment=1200, headline=220, about=2600)


@contextmanager
def database():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(ROOT / "desk.db")) as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
        CREATE TABLE IF NOT EXISTS drafts(
          id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, body TEXT, rev INTEGER);
        CREATE TABLE IF NOT EXISTS jobs(
          job_id TEXT PRIMARY KEY, title TEXT, stage TEXT, follow_up TEXT);
        """)
        with db:
            yield db


def launch(url, open_browser):
    opened = False
    if open_browser:
        try:
            opened = webbrowser.open_new_tab(url)
        except (OSError, webbrowser.Error):
            pass
    return dict(url=url, browser_requested=bool(opened), account_status="unverified")


@app.tool()
def login() -> dict[str, object]:
    """Open LinkedIn sign-in on this desktop. Enter ID, password and verification only there."""
    return launch(BASE + PAGES["login"], True)


@app.tool()
def navigate(page: Literal["feed", "inbox", "jobs", "network", "analytics"],
             open_browser: bool = False) -> dict[str, object]:
    """Build or open a LinkedIn destination without reading the session."""
    return launch(BASE + PAGES[page], open_browser)


@app.tool()
def search(category: Literal["jobs", "people", "companies", "posts"], keywords: str,
           location: str = "", remote: bool = False, open_browser: bool = False) -> dict[str, object]:
    """Build a search for manual browsing. Location and remote apply to jobs only."""
    if not 1 <= len(keywords.strip()) <= 200 or len(location) > 150:
        raise ValueError("Provide short search terms.")
    params = {"keywords": keywords.strip()}
    if category == "jobs":
        path = "jobs/search/"
        if location:
            params["location"] = location
        if remote:
            params["f_WT"] = "2"
    else:
        if location or remote:
            raise ValueError("Use location or remote with jobs only.")
        path = "search/results/" + ("content" if category == "posts" else category) + "/"
    return launch(BASE + path + "?" + urlencode(params), open_browser)


@app.tool()
def check_copy(kind: Kind, body: str) -> dict[str, object]:
    """Report editorial budgets and possible private contact details. No storage."""
    warnings = []
    if re.search(r"\S+@\S+\.\S+|(?:\d[ -]?){10,}", body):
        warnings.append("Review possible contact details before sharing.")
    if len(re.findall(r"(?<!\w)#\w+", body)) > 5:
        warnings.append("Consider fewer hashtags.")
    if not body.strip() or len(body) > LIMIT[kind]:
        warnings.append("Empty or above the local writing budget.")
    return dict(characters=len(body), remaining=LIMIT[kind]-len(body),
                words=len(body.split()), opening=body[:140], warnings=warnings)


@app.tool()
def save_draft(kind: Kind, body: str, draft_id: int | None = None,
               revision: int | None = None) -> dict[str, object]:
    """Create a local draft or update by ID and current revision. Never publishes."""
    report = check_copy(kind, body)
    if not body.strip() or report["remaining"] < 0 or "\x00" in body:
        raise ValueError("Invalid draft. Check the writing budget.")
    with database() as db:
        if draft_id is None:
            if revision is not None:
                raise ValueError("Omit revision for new drafts.")
            draft_id = db.execute("INSERT INTO drafts(kind,body,rev) VALUES(?,?,1)",
                                  (kind, body)).lastrowid
        else:
            changed = db.execute("UPDATE drafts SET body=?,rev=rev+1 WHERE id=? AND rev=? AND kind=?",
                                 (body, draft_id, revision, kind))
            if not changed.rowcount:
                raise ValueError("Missing draft, wrong kind or stale revision. Reload.")
            (ROOT / f"review-{draft_id}.html").unlink(missing_ok=True)
        return dict(id=draft_id, rev=(revision or 0)+1, **report)


@app.tool()
def drafts(draft_id: int | None = None) -> list[dict[str, object]]:
    """List latest 50 local previews or load one full draft by ID."""
    with database() as db:
        if draft_id is None:
            rows = db.execute("SELECT id,kind,rev,substr(body,1,90) AS preview FROM drafts ORDER BY id DESC LIMIT 50")
        else:
            rows = db.execute("SELECT * FROM drafts WHERE id=?", (draft_id,))
        return [dict(row) for row in rows]


@app.tool()
def review(draft_id: int, revision: int, open_browser: bool = False) -> dict[str, object]:
    """Create a private local review page. User copies and submits manually."""
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM drafts WHERE id=? AND rev=?", (draft_id, revision)).fetchone()
        if not row:
            raise ValueError("Reload the current revision.")
        path = ROOT / f"review-{draft_id}.html"
        target = BASE + PAGES[TARGET[row["kind"]]]
        template = Path(__file__).with_name("review.tpl").read_text(encoding="utf8")
        path.write_text(template.replace("@TARGET@", target).replace("@KIND@", row["kind"])
                        .replace("@REV@", str(revision)).replace("@BODY@", html.escape(row["body"])),
                        encoding="utf8")
    return dict(**launch(path.as_uri(), open_browser), submitted=False)


@app.tool()
def delete_draft(draft_id: int, revision: int) -> bool:
    """Remove a specific local draft and review file only on explicit request."""
    with database() as db:
        if not db.execute("DELETE FROM drafts WHERE id=? AND rev=?", (draft_id, revision)).rowcount:
            return False
        (ROOT / f"review-{draft_id}.html").unlink(missing_ok=True)
        return True


@app.tool()
def skill_match(description: str, known_skills: list[str], required_skills: list[str]) -> dict[str, object]:
    """Compare user-supplied skill labels with literal mentions in supplied job text."""
    known = {s.strip().casefold() for s in known_skills}
    labels = sorted({s.strip().casefold() for s in required_skills if s.strip()})
    mentioned = [s for s in labels if re.search(r"(?<!\w)"+re.escape(s)+r"(?!\w)", description.casefold())]
    return dict(matches=[s for s in mentioned if s in known],
                to_verify=[s for s in mentioned if s not in known],
                absent_from_text=[s for s in labels if s not in mentioned])


@app.tool()
def track_job(job_id: str, title: str, stage: Literal["saved","applied","interview","closed"],
              follow_up: str = "") -> dict[str, object]:
    """Save or replace one local job record. Supply a numeric LinkedIn job ID and optional ISO date."""
    if not re.fullmatch("[0-9]{1,20}", job_id) or not 1 <= len(title.strip()) <= 200:
        raise ValueError("Check job ID and title.")
    due = date.fromisoformat(follow_up).isoformat() if follow_up else None
    with database() as db:
        db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?)", (job_id,title,stage,due))
    return dict(job_id=job_id, stage=stage, follow_up=due)


@app.tool()
def pipeline(due_by: str = "", offset: int = 0) -> list[dict[str, object]]:
    """Page through 50 local opportunities. A cutoff includes only open records with due dates."""
    cutoff = date.fromisoformat(due_by).isoformat() if due_by else None
    with database() as db:
        rows = db.execute("""SELECT * FROM jobs WHERE ? IS NULL OR
          (stage!='closed' AND follow_up<=?) ORDER BY follow_up IS NULL,follow_up,job_id
          LIMIT 50 OFFSET ?""", (cutoff,cutoff,max(offset,0)))
        return [dict(row, url=BASE+"jobs/view/"+row["job_id"]+"/") for row in rows]


class Metrics(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    impressions: int = Field(ge=0)
    reactions: int = Field(ge=0)
    comments: int = Field(ge=0)
    reposts: int = Field(ge=0)


@app.tool()
def performance(posts: list[Metrics]) -> dict[str, object]:
    """Calculate weighted interactions per 100 impressions from user-provided counts."""
    if not 1 <= len(posts) <= 100:
        raise ValueError("Supply 1 to 100 posts.")
    views = total = 0
    rows = []
    for p in posts:
        count = p.comments + p.reactions + p.reposts
        views += p.impressions
        total += count
        rows.append(dict(label=p.label, interactions=count,
                         rate=round(100*count/p.impressions, 2) if p.impressions else None))
    return dict(impressions=views, interactions=total, posts=rows,
                weighted_rate=round(100*total/views, 2) if views and all(p.impressions for p in posts) else None)


@app.resource("desk://guide")
def guide() -> str:
    """Agent workflow and tool constraints."""
    return (Path(__file__).parent / "skills/linkedin-desk/SKILL.md").read_text(encoding="utf8")


@app.prompt()
def launch_post(project: str, audience: str) -> str:
    """Prepare two grounded launch angles."""
    return f"Read desk://guide. Prepare a problem-first and a demo-first LinkedIn draft for {audience} about {project}. Use only supplied evidence. Run check_copy on both."


@app.prompt()
def job_review(role: str, location: str) -> str:
    """Guide a job review using supplied listings."""
    return f"Build a jobs search for {role} in {location}. Ask for selected descriptions and confirmed skills, then use skill_match. Never claim to have applied."


def main():
    app.run(transport="stdio")


if __name__ == "__main__":
    main()
