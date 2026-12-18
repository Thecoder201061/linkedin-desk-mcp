import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import server as s


class Desk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = patch.object(s, "ROOT", Path(tmp.name))
        root.start()
        self.addCleanup(root.stop)

    def test_login(self):
        with patch.object(s.webbrowser, "open_new_tab", return_value=True) as op:
            self.assertEqual(s.login()["account_status"], "unverified")
            op.assert_called_once_with("https://www.linkedin.com/login")

    def test_search(self):
        self.assertIn(
            "C%2B%2B+%26+AI", s.search("jobs", "C++ & AI", remote=True)["url"]
        )
        self.assertRaises(ValueError, s.search, "posts", "demo", "London")

    def test_reviews(self):
        raw = "</textarea><script>alert(1)</script>"
        s.save_draft("post", raw)
        self.assertFalse(s.review(1, 1)["submitted"])
        page = s.ROOT / "review-1.html"
        self.assertNotIn(raw, page.read_text())
        s.save_draft("post", "edited", 1, 1)
        self.assertFalse(page.exists())
        self.assertRaises(ValueError, s.save_draft, "post", "stale", 1, 1)
        self.assertRaises(ValueError, s.review, 1, 1)
        self.assertFalse(s.delete_draft(1, 1))
        self.assertTrue(s.delete_draft(1, 2))
        self.assertEqual(s.drafts(), [])

    def test_budget(self):
        self.assertRaises(ValueError, s.save_draft, "headline", "x" * 221)
        self.assertTrue(s.check_copy("post", "x@example.org")["warnings"])

    def test_pipeline(self):
        for i, stage in enumerate(["saved", "closed", "interview"]):
            s.track_job(str(i), "Developer", stage, "2026-12-17")
        self.assertEqual(len(s.pipeline("2026-12-17")), 2)
        self.assertFalse(s.pipeline("2026-12-16"))
        self.assertRaises(ValueError, s.track_job, "../", "x", "saved")

    def test_matching(self):
        self.assertEqual(
            s.skill_match("JavaScript and C++", ["C++"], ["Java", "C++"])["matches"],
            ["c++"],
        )

    def test_metrics(self):
        def metric(n):
            return s.Metrics(
                label="a", impressions=n, comments=1, reposts=0, reactions=4
            )

        self.assertEqual(s.performance([metric(100), metric(400)])["weighted_rate"], 2)
        self.assertIsNone(s.performance([metric(0)])["weighted_rate"])


class Protocol(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        with tempfile.TemporaryDirectory() as home:
            params = StdioServerParameters(
                command=sys.executable,
                args=[str(Path(s.__file__))],
                env={**os.environ, "DESK_HOME": home},
            )
            async with (
                stdio_client(params) as streams,
                ClientSession(*streams) as client,
            ):
                await client.initialize()
                tools = (await client.list_tools()).tools
                self.assertEqual(len(tools), 47)
                self.assertFalse(
                    next(t for t in tools if t.name == "login").inputSchema[
                        "properties"
                    ]
                )
                self.assertEqual(len((await client.list_prompts()).prompts), 4)
                self.assertIn(
                    "skill_match",
                    (await client.read_resource("desk://guide")).contents[0].text,
                )
                result = await client.call_tool(
                    "save_draft", {"kind": "post", "body": "Test"}
                )
                self.assertFalse(result.isError)
                self.assertEqual(result.structuredContent["rev"], 1)
                self.assertTrue(
                    (
                        await client.call_tool("review", {"draft_id": 1, "revision": 2})
                    ).isError
                )
