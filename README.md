# LinkedIn Desk MCP

**Draft LinkedIn posts, keep track of applications and compare engagement in your AI assistant.** LinkedIn Desk runs on your computer. It gives MCP clients 47 tools, four reusable prompts, eight [specialist workflows](skills/) and a [built-in agent skill](skills/linkedin-desk/SKILL.md).

[Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Thecoder201061%2Flinkedin-desk-mcp/versions/latest) · [Project website](https://thecoder201061.github.io/linkedin-desk-mcp/) · [Install](#install) · [Screenshot](docs/preview.png) · [Tool reference](#tools) · [Report a bug](https://github.com/Thecoder201061/linkedin-desk-mcp/issues)

![Local review page showing a sample job tracker post changing from version one to version two and the copy button confirming success](docs/demo.gif)

*Two revisions of a sample post in the local review page. Copying text leaves the final publishing decision with you.*

## New in 2.0

![Sample workspace with post performance, dates and follow-ups](docs/dashboard.webp)

Ask your assistant to “Open a dashboard with my upcoming follow-ups, posts and engagement.” It creates a read-only HTML snapshot on your machine. Filter the calendar and analytics by channel, search any tab and expand a row. The top figures cover all recorded dates. The chart shows the latest 14 recorded days. Ask for a fresh snapshot after editing records.

**Upgrading from 1.0** — Stop the old server and back up your data directory. Use the install command below with `--force`, then restart your client. On first use, the plain SQLite database upgrades in place, preserving drafts, revision numbers and jobs. Deleting a draft also removes its calendar entries. Previous HTML snapshots remain until cleared.

## Install

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run this in a terminal on your desktop.

```sh
uv tool install https://github.com/Thecoder201061/linkedin-desk-mcp/archive/refs/tags/v2.0.0.zip
```

This installs the command in an isolated Python environment. If the command isn't found, run `uv tool update-shell` and reopen your terminal. To update, use the new release URL and add `--force`.

### Connect a client

Add this entry to the existing MCP configuration and restart the client. For clients with a GUI, select stdio and use the same command with no arguments. If the GUI can't find the executable, supply its full path from `which linkedin-desk-mcp` or `where.exe linkedin-desk-mcp`.

```json
{
  "mcpServers": {
    "linkedin-desk": {
      "command": "linkedin-desk-mcp",
      "args": []
    }
  }
}
```

Alternatively, in a client with uv on its PATH, use command `uvx` and arguments `["--from", "https://github.com/Thecoder201061/linkedin-desk-mcp/archive/refs/tags/v2.0.0.zip", "linkedin-desk-mcp"]` to run on demand.

The server waits for MCP input over stdio. It has no web dashboard. To check the connection, ask your assistant to list the LinkedIn Desk tools and read `desk://guide`. Clients without resource support can load [SKILL.md](skills/linkedin-desk/SKILL.md) directly.

## Try it

> Turn these notes into a short LinkedIn post. I built a job tracker in Python that shows follow-ups due today. Check the draft, save it and open a local preview.

> Compare these two posts. A had 800 impressions, 32 reactions, 6 comments and 2 reposts. B had 200 impressions, 12 reactions, 3 comments and 1 repost. Explain the difference.

The second example returns 5% for A, 8% for B and 5.6% overall. The combined rate uses total interactions divided by total impressions. Missing exposure from a zero-impression row makes the combined rate unavailable.

## Tools

| Task | MCP tools | Result |
| --- | --- | --- |
| Sign in or browse | `login`, `navigate`, `search` | Official LinkedIn pages and search links for jobs, people, companies and posts |
| Write | `check_copy`, `save_draft`, `drafts` | Editorial budgets, possible contact details, version checks and saved text |
| Review | `review`, `delete_draft` | Local HTML preview or removal of a specific revision |
| Evaluate a job | `skill_match` | Literal skill matches in text you supply. Check synonyms yourself |
| Track applications | `track_job`, `pipeline` | Local records with stages and follow-up dates |
| Compare posts | `performance` | Per-post and weighted rates calculated from supplied counts |
| Plan a campaign | `writing_brief`, `compare_drafts`, `find_drafts`, `channel_pack`, `content_plan` | Briefs, text comparisons and suggested topics. The client writes the copy |
| Manage the calendar | `plan_post`, `calendar`, `move_post`, `post_status` | Dated plans and user-reported publishing status |
| Organize contacts | `add_contact`, `import_contacts`, `contacts`, `update_contact`, `remove_contact` | A local address book of supplied contacts |
| Plan outreach | `match_clients`, `contact_history`, `log_contact`, `follow_ups`, `outreach_brief` | Match exact terms from stated needs and prepare a reply |
| Review career options | `profile_audit`, `resume_gap`, `job_summary`, `archive_job` | Check keyword coverage and organize jobs |
| Record performance | `record_metrics`, `import_metrics`, `metric_history`, `delete_metric` | Incremental results by day, label and channel |
| Compare data | `compare_channels`, `compare_periods`, `dashboard`, `clear_previews` | Weighted rates, percentage-point changes and local snapshots |
| Personalize | `remember`, `preferences`, `forget`, `skill_guide` | User-defined facts, voice, language and specialist instructions |

Use `launch_post`, `job_review`, `adapt_content` and `weekly_review` for guided workflows. The connected AI client provides the language model.

## Bring your own data

Pass CSV **text** to the import tools. Headers must match exactly. Each batch is limited to 500 records and 500,000 characters. An invalid row or duplicate rolls back the batch. Contacts are unique by name and company. Use daily increments for metrics, never cumulative snapshots. Valid channels are linkedin, instagram and x.

```csv
name,company,need,due
Sample contact,Example Studio,Portfolio redesign,2027-01-09
```

```csv
day,label,channel,impressions,reactions,comments,reposts
2027-01-01,Demo,linkedin,800,32,6,2
2027-01-02,Demo,x,200,12,3,1
```

Try “Use the content-creator guide to draft a Hindi post, then adapt it into English for X.” Languages depend on the connected model. Channel packs provide a manual handoff to InstaPilot or Threadloom. They do not sync accounts.

## Privacy and limits

- No LinkedIn API key is needed. The login tool opens [LinkedIn](https://www.linkedin.com/login) in your normal browser. Enter credentials only there. The server cannot read cookies, verify sign-in, fetch private data, submit applications, send messages or publish posts.
- Drafts, jobs and review snapshots live in plain text under `~/.linkedin-desk`. Set `DESK_HOME` to change the directory. Use separate directories for different users. Your AI client may receive tool arguments and responses. Search terms can appear in browser history.
- Review files open on the machine running the server. Close old tabs after editing. Stop the server before clearing its data directory. Uninstalling with `uv tool uninstall linkedin-desk-mcp` preserves that data.
- This independent project has no affiliation with LinkedIn. [LinkedIn automation guidance](https://www.linkedin.com/help/linkedin/answer/a1341543).

### Optional encrypted storage

For a **new** encrypted workspace, use a private, empty `DESK_HOME` and inject `DESK_KEY` into the server environment from a secret manager. Generate the key privately with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` in an environment with cryptography installed. Keep an independent secure backup. Losing the key loses access. Never share the key in chat or commit it.

The encrypted mode loads the whole database in memory and saves authenticated Fernet snapshots as `desk.enc` after writes. It is intended for small personal workspaces. It refuses to silently convert an existing plain database or open an encrypted one without its key. Existing plain files remain unchanged. **Review and dashboard exports are always plaintext**, including in encrypted mode. Use `clear_previews` to remove exported files and close open tabs. Clipboard, browser history and client logs are outside database encryption.

### Docker

```sh
docker build -t linkedin-desk .
docker run --rm -i -v linkedin-desk-data:/data linkedin-desk
```

Run with stdin attached for MCP. A container cannot open your desktop browser directly. For local preview access use a writable private bind mount at /data and open the generated files on the host.

## Development

Use Python 3.11+ in a virtual environment. Install with `python -m pip install .`, run `python -m unittest -v` and start the development server with `python server.py`. Tests exercise the MCP stdio protocol and local storage without contacting LinkedIn. Run `python bundle.py` to recreate the MCPB and its SHA-256 metadata in [server.json](server.json).
