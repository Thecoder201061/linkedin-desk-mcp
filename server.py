"""LinkedIn Desk. Local-only MCP over standard input and output."""

import csv
import html
import io
import json
import os
import re
import webbrowser
from functools import lru_cache

if __package__:
    from .storage import connect
else:
    from storage import connect
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

app = FastMCP(
    "LinkedIn Desk",
    instructions="Read desk://guide. Get consent before plaintext dashboard or review exports, including in encrypted mode. Browser opens are handoffs only. Never request credentials.",
)
ROOT = Path(os.getenv("DESK_HOME", Path.home() / ".linkedin-desk")).resolve()
BASE = "https://www.linkedin.com/"
PAGES = dict(
    login="login",
    feed="feed/",
    inbox="messaging/",
    jobs="jobs/",
    network="mynetwork/",
    analytics="analytics/creator/content/",
)
Kind = Literal["post", "message", "comment", "headline", "about"]
TARGET = dict(
    post="feed", message="inbox", comment="feed", headline="feed", about="feed"
)
LIMIT = dict(post=3000, message=2000, comment=1200, headline=220, about=2600)


def database():
    return connect(ROOT)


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
def navigate(
    page: Literal["feed", "inbox", "jobs", "network", "analytics"],
    open_browser: bool = False,
) -> dict[str, object]:
    """Build or open a LinkedIn destination without reading the session."""
    return launch(BASE + PAGES[page], open_browser)


@app.tool()
def search(
    category: Literal["jobs", "people", "companies", "posts"],
    keywords: str,
    location: str = "",
    remote: bool = False,
    open_browser: bool = False,
) -> dict[str, object]:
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
        path = (
            "search/results/" + ("content" if category == "posts" else category) + "/"
        )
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
    return dict(
        characters=len(body),
        remaining=LIMIT[kind] - len(body),
        words=len(body.split()),
        opening=body[:140],
        warnings=warnings,
    )


@app.tool()
def save_draft(
    kind: Kind, body: str, draft_id: int | None = None, revision: int | None = None
) -> dict[str, object]:
    """Create a local draft or update by ID and current revision. Never publishes."""
    report = check_copy(kind, body)
    if not body.strip() or report["remaining"] < 0 or "\x00" in body:
        raise ValueError("Invalid draft. Check the writing budget.")
    with database() as db:
        if draft_id is None:
            if revision is not None:
                raise ValueError("Omit revision for new drafts.")
            draft_id = db.execute(
                "INSERT INTO drafts(kind,body,rev) VALUES(?,?,1)", (kind, body)
            ).lastrowid
        else:
            changed = db.execute(
                "UPDATE drafts SET body=?,rev=rev+1 WHERE id=? AND rev=? AND kind=?",
                (body, draft_id, revision, kind),
            )
            if not changed.rowcount:
                raise ValueError("Missing draft, wrong kind or stale revision. Reload.")
            (ROOT / f"review-{draft_id}.html").unlink(missing_ok=True)
        return dict(id=draft_id, rev=(revision or 0) + 1, **report)


@app.tool()
def drafts(draft_id: int | None = None) -> list[dict[str, object]]:
    """List latest 50 local previews or load one full draft by ID."""
    with database() as db:
        if draft_id is None:
            rows = db.execute(
                "SELECT id,kind,rev,substr(body,1,90) AS preview FROM drafts ORDER BY id DESC LIMIT 50"
            )
        else:
            rows = db.execute("SELECT * FROM drafts WHERE id=?", (draft_id,))
        return [dict(row) for row in rows]


@app.tool()
def review(
    draft_id: int, revision: int, open_browser: bool = False
) -> dict[str, object]:
    """Export a plaintext local review page. User copies and submits manually."""
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT * FROM drafts WHERE id=? AND rev=?", (draft_id, revision)
        ).fetchone()
        if not row:
            raise ValueError("Reload the current revision.")
        path = ROOT / f"review-{draft_id}.html"
        target = BASE + PAGES[TARGET[row["kind"]]]
        template = Path(__file__).with_name("review.tpl").read_text(encoding="utf8")
        path.write_text(
            template.replace("@TARGET@", target)
            .replace("@KIND@", row["kind"])
            .replace("@REV@", str(revision))
            .replace("@BODY@", html.escape(row["body"])),
            encoding="utf8",
        )
    return dict(**launch(path.as_uri(), open_browser), submitted=False)


@app.tool()
def delete_draft(draft_id: int, revision: int) -> bool:
    """Remove a specific local draft and review file only on explicit request."""
    with database() as db:
        if not db.execute(
            "DELETE FROM drafts WHERE id=? AND rev=?", (draft_id, revision)
        ).rowcount:
            return False
        (ROOT / f"review-{draft_id}.html").unlink(missing_ok=True)
        return True


@app.tool()
def skill_match(
    description: str, known_skills: list[str], required_skills: list[str]
) -> dict[str, object]:
    """Compare user-supplied skill labels with literal mentions in supplied job text."""
    known = {s.strip().casefold() for s in known_skills}
    labels = sorted({s.strip().casefold() for s in required_skills if s.strip()})
    mentioned = [
        s
        for s in labels
        if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", description.casefold())
    ]
    return dict(
        matches=[s for s in mentioned if s in known],
        to_verify=[s for s in mentioned if s not in known],
        absent_from_text=[s for s in labels if s not in mentioned],
    )


@app.tool()
def track_job(
    job_id: str,
    title: str,
    stage: Literal["saved", "applied", "interview", "closed"],
    follow_up: str = "",
) -> dict[str, object]:
    """Save or replace one local job record. Supply a numeric LinkedIn job ID and optional ISO date."""
    if not re.fullmatch("[0-9]{1,20}", job_id) or not 1 <= len(title.strip()) <= 200:
        raise ValueError("Check job ID and title.")
    due = date.fromisoformat(follow_up).isoformat() if follow_up else None
    with database() as db:
        db.execute(
            "INSERT OR REPLACE INTO jobs VALUES(?,?,?,?)", (job_id, title, stage, due)
        )
    return dict(job_id=job_id, stage=stage, follow_up=due)


@app.tool()
def pipeline(due_by: str = "", offset: int = 0) -> list[dict[str, object]]:
    """Page through 50 local opportunities. A cutoff includes only open records with due dates."""
    cutoff = date.fromisoformat(due_by).isoformat() if due_by else None
    with database() as db:
        rows = db.execute(
            """SELECT * FROM jobs WHERE ? IS NULL OR
          (stage!='closed' AND follow_up<=?) ORDER BY follow_up IS NULL,follow_up,job_id
          LIMIT 50 OFFSET ?""",
            (cutoff, cutoff, max(offset, 0)),
        )
        return [
            dict(row, url=BASE + "jobs/view/" + row["job_id"] + "/") for row in rows
        ]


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
        rows.append(
            dict(
                label=p.label,
                interactions=count,
                rate=round(100 * count / p.impressions, 2) if p.impressions else None,
            )
        )
    return dict(
        impressions=views,
        interactions=total,
        posts=rows,
        weighted_rate=round(100 * total / views, 2)
        if views and all(p.impressions for p in posts)
        else None,
    )


@app.resource("desk://guide")
def guide() -> str:
    """Agent workflow and tool constraints."""
    return (Path(__file__).parent / "skills/linkedin-desk/SKILL.md").read_text(
        encoding="utf8"
    )


@app.prompt()
def launch_post(project: str, audience: str) -> str:
    """Prepare two grounded launch angles."""
    return f"Read desk://guide. Prepare a problem-first and a demo-first LinkedIn draft for {audience} about {project}. Use only supplied evidence. Run check_copy on both."


@app.prompt()
def job_review(role: str, location: str) -> str:
    """Guide a job review using supplied listings."""
    return f"Build a jobs search for {role} in {location}. Ask for selected descriptions and confirmed skills, then use skill_match. Never claim to have applied."


Channel = Literal["linkedin", "instagram", "x"]
Stage = Literal["new", "contacted", "active", "closed"]
Preference = Literal[
    "voice", "language", "audience", "goals", "skills", "avoid", "evidence"
]
SKILLS = [
    "content-creator",
    "personal-branding",
    "job-hunter",
    "client-researcher",
    "profile-optimizer",
    "analytics-expert",
    "career-strategist",
    "networking-assistant",
]


def clean(value, limit=500):
    value = value.strip()
    if not 0 < len(value) <= limit or "\0" in value:
        raise ValueError(f"Enter 1 to {limit} characters.")
    return value


def iso(value):
    return date.fromisoformat(value).isoformat()


def query(sql, args=()):
    with database() as db:
        return [dict(row) for row in db.execute(sql, args)]


@app.tool()
def remember(name: Preference, value: str) -> bool:
    """Save one explicit user preference or verified fact. Never store credentials."""
    with database() as db:
        db.execute(
            "INSERT OR REPLACE INTO prefs VALUES(?,?)", (name, clean(value, 2000))
        )
    return True


@app.tool()
def preferences() -> dict[str, str]:
    """Return the preferences the user asked to keep."""
    return {r["name"]: r["value"] for r in query("SELECT * FROM prefs")}


@app.tool()
def forget(name: Preference) -> bool:
    """Remove one preference on explicit request."""
    with database() as db:
        return bool(db.execute("DELETE FROM prefs WHERE name=?", (name,)).rowcount)


@app.tool()
def skill_guide(name: str) -> str:
    """Read a specialist's workflow. Use desk://guide to discover the eight names."""
    if name not in SKILLS:
        raise ValueError(", ".join(SKILLS))
    return (Path(__file__).parent / "skills" / name / "SKILL.md").read_text(
        encoding="utf8"
    )


@app.resource("desk://skills/{name}")
def specialist(name: str) -> str:
    return skill_guide(name)


@app.tool()
def writing_brief(
    topic: str, channel: Channel = "linkedin", language: str = ""
) -> dict[str, object]:
    """Prepare a grounded multilingual writing brief for the connected model."""
    p = preferences()
    return dict(
        topic=clean(topic),
        channel=channel,
        language=language or p.get("language", "user language"),
        preferences=p,
        outline={
            "linkedin": ["problem", "evidence", "lesson", "question"],
            "instagram": ["visual hook", "caption", "alt text"],
            "x": ["one claim", "evidence", "link"],
        }[channel],
        instruction="Generate two versions in the chosen language. Verify claims before saving.",
    )


@app.tool()
def compare_drafts(first_id: int, second_id: int) -> dict[str, object]:
    """Compare wording and checks for two saved alternatives."""
    import difflib

    a, b = (drafts(i) for i in (first_id, second_id))
    if not a or not b:
        raise ValueError("Select two existing drafts.")
    return dict(
        diff=list(
            difflib.unified_diff(
                a[0]["body"].splitlines(), b[0]["body"].splitlines(), lineterm=""
            )
        ),
        checks=[check_copy(row["kind"], row["body"]) for row in [a[0], b[0]]],
    )


@app.tool()
def find_drafts(phrase: str) -> list[dict[str, object]]:
    """Find up to 50 drafts by literal substring, ignoring case."""
    term = clean(phrase).casefold()
    return [
        r
        for r in query("SELECT * FROM drafts ORDER BY id DESC")
        if term in r["body"].casefold()
    ][:50]


@app.tool()
def channel_pack(draft_id: int) -> dict[str, object]:
    """Return a portable text brief for LinkedIn, InstaPilot and Threadloom. No remote writes."""
    rows = drafts(draft_id)
    if not rows:
        raise ValueError("Unknown draft")
    row = rows[0]
    return dict(
        source=row,
        targets=[
            dict(
                channel=k,
                writing_budget=n,
                over_by=max(0, len(row["body"]) - n),
                focus=f,
            )
            for k, n, f in [
                ("linkedin", 3000, "professional takeaway"),
                ("instagram", 2200, "visual context"),
                ("x", 280, "one idea"),
            ]
        ],
    )


@app.tool()
def plan_post(draft_id: int, day: str, channel: Channel = "linkedin") -> int:
    """Add a draft to the editorial calendar on YYYY-MM-DD. Never posts."""
    with database() as db:
        key = (draft_id, iso(day), channel)
        db.execute(
            "INSERT OR IGNORE INTO calendar(draft,day,channel,status) VALUES(?,?,?,'planned')",
            key,
        )
        return db.execute(
            "SELECT id FROM calendar WHERE draft=? AND day=? AND channel=?", key
        ).fetchone()[0]


@app.tool()
def calendar(start: str, end: str) -> list[dict[str, object]]:
    """List planned posts and latest draft revisions in an inclusive date range."""
    return query(
        """SELECT c.*,d.rev,substr(d.body,1,120) AS preview FROM calendar c
      JOIN drafts d ON d.id=c.draft WHERE day BETWEEN ? AND ? ORDER BY day,c.id""",
        (iso(start), iso(end)),
    )


@app.tool()
def move_post(item_id: int, day: str) -> bool:
    """Move a local calendar entry to another date."""
    with database() as db:
        return bool(
            db.execute(
                "UPDATE calendar SET day=? WHERE id=?", (iso(day), item_id)
            ).rowcount
        )


@app.tool()
def post_status(
    item_id: int, status: Literal["planned", "ready", "published", "cancelled"]
) -> bool:
    """Record user-reported status. Only mark published after user confirmation."""
    with database() as db:
        return bool(
            db.execute(
                "UPDATE calendar SET status=? WHERE id=?", (status, item_id)
            ).rowcount
        )


@app.tool()
def content_plan(
    start: str, topics: list[str], days: int = 30
) -> list[dict[str, object]]:
    """Generate an editable, unsaved rotating topic and angle schedule for 1–90 days."""
    from datetime import timedelta

    if not topics or not 1 <= days <= 90:
        raise ValueError("Choose topics and 1–90 days.")
    angles = [
        "How I solved it",
        "Common mistake",
        "Before and after",
        "Short tutorial",
        "What failed",
        "Demo",
        "Reader question",
    ]
    return [
        dict(
            day=(date.fromisoformat(start) + timedelta(days=i)).isoformat(),
            topic=clean(topics[i % len(topics)]),
            angle=angles[(i + i // len(topics)) % 7],
        )
        for i in range(days)
    ]


def insert_contact(db, name, company, need, due):
    return db.execute(
        "INSERT INTO contacts(name,company,need,stage,due) VALUES(?,?,?,'new',?)",
        (
            clean(name, 120),
            company.strip()[:160],
            need.strip()[:1000],
            iso(due) if due else None,
        ),
    ).lastrowid


@app.tool()
def add_contact(name: str, company: str = "", need: str = "", due: str = "") -> int:
    """Add one user-supplied contact and optional follow-up date."""
    with database() as db:
        return insert_contact(db, name, company, need, due)


def csv_records(text, fields):
    if len(text) > 500000:
        raise ValueError("Maximum CSV size is 500,000 characters.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if reader.fieldnames != fields.split(","):
        raise ValueError("Expected header " + fields)
    rows = list(reader)
    if not 1 <= len(rows) <= 500 or any(None in r or None in r.values() for r in rows):
        raise ValueError("Supply 1–500 complete rows.")
    return rows


@app.tool()
def import_contacts(csv_text: str) -> int:
    """Import CSV with header name,company,need,due. Duplicate name/company or invalid date rolls back the batch."""
    rows = csv_records(csv_text, "name,company,need,due")
    with database() as db:
        for row in rows:
            insert_contact(db, **row)
    return len(rows)


@app.tool()
def contacts(phrase: str = "", stage: Stage | None = None) -> list[dict[str, object]]:
    """Search local contacts by person, organization or stated need."""
    return [
        r
        for r in query("SELECT * FROM contacts ORDER BY due IS NULL,due,id")
        if (stage is None or r["stage"] == stage)
        and phrase.casefold()
        in " ".join([r["name"], r["company"], r["need"]]).casefold()
    ][:100]


@app.tool()
def update_contact(
    contact_id: int, stage: Stage, due: str = "", need: str | None = None
) -> bool:
    """Update stage and next date. Empty due clears it. Omit need to preserve it."""
    with database() as db:
        return bool(
            db.execute(
                "UPDATE contacts SET stage=?,due=?,need=coalesce(?,need) WHERE id=?",
                (stage, iso(due) if due else None, need, contact_id),
            ).rowcount
        )


@app.tool()
def log_contact(contact_id: int, day: str, note: str) -> int:
    """Log a user-reported interaction. No message is sent."""
    with database() as db:
        return db.execute(
            "INSERT INTO notes(contact,day,note) VALUES(?,?,?)",
            (contact_id, iso(day), clean(note, 2000)),
        ).lastrowid


@app.tool()
def contact_history(contact_id: int) -> list[dict[str, object]]:
    """Read dated interaction notes, newest first."""
    return query(
        "SELECT * FROM notes WHERE contact=? ORDER BY day DESC,id DESC", (contact_id,)
    )


@app.tool()
def remove_contact(contact_id: int, confirm_name: str) -> bool:
    """Delete one contact and notes after explicit permission and exact name confirmation."""
    with database() as db:
        return bool(
            db.execute(
                "DELETE FROM contacts WHERE id=? AND name=?", (contact_id, confirm_name)
            ).rowcount
        )


@app.tool()
def follow_ups(due_by: str) -> dict[str, object]:
    """Combine open jobs and relationships due through a given day."""
    return dict(
        jobs=query(
            "SELECT * FROM jobs WHERE stage!='closed' AND follow_up<=? ORDER BY follow_up",
            (iso(due_by),),
        ),
        contacts=query(
            "SELECT * FROM contacts WHERE stage!='closed' AND due<=? ORDER BY due",
            (iso(due_by),),
        ),
    )


@lru_cache(maxsize=256)
def pattern(term):
    return re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)


def matches(text, terms):
    return sorted(
        {
            clean(t, 100).casefold()
            for t in terms
            if t.strip() and pattern(t.strip()).search(text)
        }
    )


@app.tool()
def match_clients(services: list[str]) -> list[dict[str, object]]:
    """Rank supplied open leads by exact service mentions in stated needs, with evidence."""
    result = []
    for row in query("SELECT * FROM contacts WHERE stage!='closed'"):
        found = matches(row["need"], services)
        if found:
            result.append(dict(**row, mentions=found))
    return sorted(result, key=lambda r: -len(r["mentions"]))[:50]


@app.tool()
def outreach_brief(contact_id: int, offer: str) -> dict[str, object]:
    """Gather a contact's stated need and latest note for a personalized draft only."""
    rows = query("SELECT * FROM contacts WHERE id=? AND stage!='closed'", (contact_id,))
    if not rows:
        raise ValueError("No open contact.")
    return dict(
        contact=rows[0],
        offer=clean(offer),
        last_note=contact_history(contact_id)[:1],
        instruction="Use only confirmed details. Propose one useful next step. Do not send.",
    )


@app.tool()
def resume_gap(resume: str, description: str, keywords: list[str]) -> dict[str, object]:
    """Compare supplied resume with literal job terms. Missing words do not imply missing ability."""
    required = matches(description, keywords)
    found = matches(resume, required)
    return dict(
        evidence=found,
        verify=sorted(set(required) - set(found)),
        coverage_pct=round(100 * len(found) / len(required), 1) if required else None,
    )


@app.tool()
def profile_audit(headline: str, about: str, keywords: list[str]) -> dict[str, object]:
    """Check supplied profile copy for length, keyword coverage and possible contact details."""
    return dict(
        headline=check_copy("headline", headline),
        about=check_copy("about", about),
        present=matches(headline + " " + about, keywords),
        empty_sections=[
            k for k, v in (("headline", headline), ("about", about)) if not v.strip()
        ],
    )


@app.tool()
def job_summary() -> dict[str, int]:
    """Count tracked applications by current stage."""
    return {
        r["stage"]: r["n"]
        for r in query("SELECT stage,count(*) n FROM jobs GROUP BY stage")
    }


@app.tool()
def archive_job(job_id: str) -> bool:
    """Mark a locally tracked job closed and clear its reminder."""
    with database() as db:
        return bool(
            db.execute(
                "UPDATE jobs SET stage='closed',follow_up=NULL WHERE job_id=?",
                (job_id,),
            ).rowcount
        )


class Entry(Metrics):
    day: str
    channel: Channel


def record(db, e):
    db.execute(
        "INSERT INTO metrics VALUES(?,?,?,?,?,?,?)",
        (
            iso(e.day),
            clean(e.label, 120),
            e.channel,
            e.impressions,
            e.reactions,
            e.comments,
            e.reposts,
        ),
    )


@app.tool()
def record_metrics(entry: Entry) -> bool:
    """Add one period's incremental metrics. Use a unique date, label and channel."""
    with database() as db:
        record(db, entry)
    return True


@app.tool()
def import_metrics(csv_text: str) -> int:
    """Import incremental counts with header day,label,channel,impressions,reactions,comments,reposts. Atomic, max 500 rows."""
    rows = csv_records(
        csv_text, "day,label,channel,impressions,reactions,comments,reposts"
    )
    with database() as db:
        for row in rows:
            record(db, Entry(**row))
    return len(rows)


@app.tool()
def metric_history(
    start: str, end: str, channel: Channel | None = None
) -> list[dict[str, object]]:
    """Retrieve dated results for a single channel or all channels."""
    return query(
        "SELECT * FROM metrics WHERE day BETWEEN ? AND ? AND (? IS NULL OR channel=?) ORDER BY day,label",
        (iso(start), iso(end), channel, channel),
    )


def totals(rows):
    views = sum(r["impressions"] for r in rows)
    count = sum(r["reactions"] + r["comments"] + r["reposts"] for r in rows)
    return dict(
        records=len(rows),
        impressions=views,
        interactions=count,
        rate=round(100 * count / views, 2)
        if views and all(r["impressions"] for r in rows)
        else None,
    )


@app.tool()
def compare_channels(start: str, end: str) -> dict[str, object]:
    """Summarize user-provided incremental counts per channel for the same dates."""
    rows = metric_history(start, end)
    return {
        ch: totals([r for r in rows if r["channel"] == ch])
        for ch in sorted({r["channel"] for r in rows})
    }


@app.tool()
def compare_periods(
    first_start: str,
    first_end: str,
    next_start: str,
    next_end: str,
    channel: Channel = "linkedin",
) -> dict[str, object]:
    """Compare weighted interaction rates in two periods, with change in percentage points."""
    a = totals(metric_history(first_start, first_end, channel))
    b = totals(metric_history(next_start, next_end, channel))
    return dict(
        first=a,
        second=b,
        percentage_points=round(b["rate"] - a["rate"], 2)
        if None not in (a["rate"], b["rate"])
        else None,
    )


@app.tool()
def delete_metric(day: str, label: str, channel: Channel) -> bool:
    """Remove a specific incorrect metric after user confirmation."""
    with database() as db:
        return bool(
            db.execute(
                "DELETE FROM metrics WHERE day=? AND label=? AND channel=?",
                (iso(day), label, channel),
            ).rowcount
        )


@app.tool()
def dashboard(open_browser: bool = False) -> dict[str, object]:
    """Write a plaintext, interactive local snapshot. Ask before exporting private data, especially in encrypted mode."""
    with database() as db:
        tables = {
            table: [dict(r) for r in db.execute("SELECT * FROM " + table)]
            for table in ("drafts", "calendar", "contacts", "jobs", "metrics")
        }
        data = (
            json.dumps(tables, ensure_ascii=True)
            .replace("<", r"\u003c")
            .replace(">", r"\u003e")
            .replace("&", r"\u0026")
        )
        path = ROOT / "dashboard.html"
        template = Path(__file__).with_name("dashboard.tpl").read_text(encoding="utf8")
        path.write_text(template.replace("@DATA@", data), encoding="utf8")
    return dict(
        **launch(path.as_uri(), open_browser),
        plaintext_snapshot=True,
        counts={k: len(v) for k, v in tables.items()},
    )


@app.tool()
def clear_previews() -> int:
    """On request, remove generated plaintext snapshots. Database records are preserved."""
    count = 0
    with database():
        for path in ROOT.glob("*.html"):
            if re.fullmatch(r"dashboard\.html|review-\d+\.html", path.name):
                path.unlink()
                count += 1
    return count


@app.prompt()
def adapt_content(topic: str, language: str = "English") -> str:
    """Direct the connected model to write three channel-specific drafts."""
    return f"Use writing_brief for LinkedIn, Instagram and X. Topic {topic!r}, language {language!r}. Keep factual claims consistent. Provide review copies only."


@app.prompt()
def weekly_review(day: str) -> str:
    """Review local tasks and plan a week."""
    return f"Use follow_ups through {day}, job_summary and calendar for the next seven days. Suggest three next steps. Make no changes."


def main():
    app.run(transport="stdio")


if __name__ == "__main__":
    main()
