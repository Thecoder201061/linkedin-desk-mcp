# LinkedIn Desk MCP

A local assistant for drafting, job searches and reviewing post performance. Bring your own MCP client and use your normal browser. No LinkedIn API keys, cookies or developer application required.

**Account boundary** — The login tool opens [LinkedIn sign-in](https://www.linkedin.com/login) on the computer running the server. Enter your email or phone, password and any verification there. The browser manages the session. The MCP server cannot verify login, read live results or messages, or publish. You control the final action. See [LinkedIn’s automation guidance](https://www.linkedin.com/help/linkedin/answer/a1341543). Independent project with no LinkedIn affiliation.

## Run locally

Use a desktop with Python 3.11 or newer. Open a terminal in the extracted repository.

```sh
python -m venv .venv
# macOS or Linux
source .venv/bin/activate
# On Windows PowerShell use .\.venv\Scripts\Activate.ps1 instead
python -m pip install -r requirements.txt
python -m unittest -v
python configure.py
```

Merge the printed JSON into your client's MCP settings and restart the client. For clients using other formats, copy the printed command and arguments into a local stdio server entry. The client starts server.py. Running it manually waits for MCP input. On a headless server, open the returned LinkedIn URL yourself. Local preview files need access to the same filesystem.

## Give your agent the skill

Copy the whole [linkedin-desk](skills/linkedin-desk/SKILL.md) folder under your client's skills directory or have the agent read the MCP resource `desk://guide`. Both use the same instructions. Two prompts, `launch_post` and `job_review`, guide common tasks.

| Ask your agent | Tools |
| --- | --- |
| Open LinkedIn sign-in, then show me remote web design roles in India | login, search |
| Open my analytics and compare these two sets of counts | navigate, performance |
| Check and save this post, then open a preview | check_copy, save_draft, review |
| Find my draft and remove its current revision | drafts, delete_draft |
| Compare this pasted vacancy with my skills | skill_match |
| Save job 123456 and show follow-ups due by Friday | track_job, pipeline |

**Example** — “Draft a post about how Contextify turns a project idea into a PRD. Check the copy, save it and open a review page.” Copy the draft, open LinkedIn, choose the audience and paste it. Changes require the current revision. Close older preview tabs to avoid using stale text.

## Data and limits

- SQLite records and HTML snapshots are plain text under ~/.linkedin-desk. Set DESK_HOME to choose another private directory. Each person should use a separate directory. Close the server before removing that directory to clear all local records. Browser history and clipboard are separate.
- Your MCP client and model can receive tool inputs and results. Avoid credentials and sensitive contact information. Search terms appear in browser URLs.
- The writing budgets are project defaults. Job matching looks for literal labels. Performance divides total reactions, comments and reposts by impressions and multiplies by 100. A zero denominator makes the corresponding rate and combined rate unavailable.
- Search filters and destinations depend on LinkedIn's website. Browser launch success does not establish that a page loaded. Tests mock browser launch and do not contact LinkedIn.
