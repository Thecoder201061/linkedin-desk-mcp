# LinkedIn Desk MCP

**Draft LinkedIn posts, keep track of applications and compare engagement in your AI assistant.** LinkedIn Desk runs on your computer. It gives MCP clients 12 tools, two reusable prompts and a [built-in agent skill](skills/linkedin-desk/SKILL.md).

[Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Thecoder201061%2Flinkedin-desk-mcp/versions/latest) · [Project website](https://thecoder201061.github.io/linkedin-desk-mcp/) · [Install](#install) · [Screenshot](docs/preview.png) · [Tool reference](#tools) · [Report a bug](https://github.com/Thecoder201061/linkedin-desk-mcp/issues)

![Local review page showing a sample job tracker post changing from version one to version two and the copy button confirming success](docs/demo.gif)

*Two revisions of a sample post in the local review page. Copying text leaves the final publishing decision with you.*

## Install

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run this in a terminal on your desktop.

```sh
uv tool install https://github.com/Thecoder201061/linkedin-desk-mcp/archive/refs/tags/v1.0.0.zip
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

Alternatively, in a client with uv on its PATH, use command `uvx` and arguments `["--from", "https://github.com/Thecoder201061/linkedin-desk-mcp/archive/refs/tags/v1.0.0.zip", "linkedin-desk-mcp"]` to run on demand.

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

Use the prompts `launch_post` and `job_review` for guided writing and vacancy review. The connected AI client provides the language model.

## Privacy and limits

- No LinkedIn API key is needed. The login tool opens [LinkedIn](https://www.linkedin.com/login) in your normal browser. Enter credentials only there. The server cannot read cookies, verify sign-in, fetch private data, submit applications, send messages or publish posts.
- Drafts, jobs and review snapshots live in plain text under `~/.linkedin-desk`. Set `DESK_HOME` to change the directory. Use separate directories for different users. Your AI client may receive tool arguments and responses. Search terms can appear in browser history.
- Review files open on the machine running the server. Close old tabs after editing. Stop the server before clearing its data directory. Uninstalling with `uv tool uninstall linkedin-desk-mcp` preserves that data.
- This independent project has no affiliation with LinkedIn. [LinkedIn automation guidance](https://www.linkedin.com/help/linkedin/answer/a1341543).

## Development

Use Python 3.11+ in a virtual environment. Install with `python -m pip install .`, run `python -m unittest -v` and start the development server with `python server.py`. Tests exercise the MCP stdio protocol and local storage without contacting LinkedIn. Run `python bundle.py` to recreate the MCPB and its SHA-256 metadata in [server.json](server.json).
