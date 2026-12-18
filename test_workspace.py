import os, sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
import server as s


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(s, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, DESK_KEY=""))

    def test_v1_upgrade(self):
        db = sqlite3.connect(self.root / "desk.db")
        db.executescript("""CREATE TABLE drafts(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,body TEXT,rev INTEGER);
         INSERT INTO drafts VALUES(7,'post','Existing',3);
         CREATE TABLE jobs(job_id TEXT PRIMARY KEY,title TEXT,stage TEXT,follow_up TEXT);
         INSERT INTO jobs VALUES('42','Designer','saved',NULL);""")
        db.close()
        self.assertEqual(s.drafts(7)[0]["rev"], 3)
        self.assertEqual(s.job_summary(), {"saved": 1})
        self.assertTrue(s.plan_post(7, "2026-12-21"))
        self.assertTrue(s.delete_draft(7, 3))
        self.assertFalse(s.calendar("2026-12-01", "2026-12-31"))
        self.assertEqual(s.save_draft("post", "New")["id"], 8)

    def test_encryption(self):
        key = Fernet.generate_key().decode()
        os.environ["DESK_KEY"] = key
        s.remember("voice", "private writing sample")
        self.assertFalse((self.root / "desk.db").exists())
        self.assertNotIn(
            b"private writing sample", (self.root / "desk.enc").read_bytes()
        )
        for bad in ("", Fernet.generate_key().decode()):
            os.environ["DESK_KEY"] = bad
            self.assertRaises(ValueError, s.preferences)
        os.environ["DESK_KEY"] = key
        self.assertEqual(s.preferences()["voice"], "private writing sample")
        s.forget("voice")
        self.assertEqual(s.preferences(), {})

    def test_plaintext_guard(self):
        s.save_draft("post", "hello")
        os.environ["DESK_KEY"] = Fernet.generate_key().decode()
        self.assertRaises(ValueError, s.drafts)

    def test_atomic_import(self):
        self.assertRaises(
            ValueError, s.import_contacts, "name,company,need,due\nA,B,C,\nD,E,F,bad"
        )
        self.assertEqual(s.contacts(), [])
        self.assertRaises(
            sqlite3.IntegrityError,
            s.import_contacts,
            "name,company,need,due\nA,B,C,\nA,B,C,",
        )
        self.assertEqual(s.contacts(), [])

    def test_contacts(self):
        i = s.add_contact("Sample", "Company", "web design", "2026-12-20")
        self.assertEqual(s.match_clients(["web design"])[0]["id"], i)
        s.log_contact(i, "2026-12-18", "Demo requested")
        self.assertTrue(s.outreach_brief(i, "Demo")["last_note"])
        self.assertEqual(len(s.follow_ups("2026-12-20")["contacts"]), 1)
        s.update_contact(i, "closed")
        self.assertFalse(s.follow_ups("2026-12-20")["contacts"])
        self.assertFalse(s.remove_contact(i, "Mismatch"))
        self.assertTrue(s.remove_contact(i, "Sample"))
        self.assertFalse(s.contact_history(i))

    def test_metrics(self):
        csv = "day,label,channel,impressions,reactions,comments,reposts\n2026-12-01,A,linkedin,100,3,1,1\n2026-12-02,B,linkedin,400,4,1,0"
        self.assertEqual(s.import_metrics(csv), 2)
        self.assertEqual(
            s.compare_channels("2026-12-01", "2026-12-02")["linkedin"]["rate"], 2
        )
        self.assertEqual(
            s.compare_periods("2026-12-01", "2026-12-01", "2026-12-02", "2026-12-02")[
                "percentage_points"
            ],
            -3.75,
        )
        self.assertTrue(s.delete_metric("2026-12-01", "A", "linkedin"))

    def test_dashboard_escape(self):
        raw = "</script><script>alert(1)</script>"
        s.save_draft("post", raw)
        s.dashboard()
        self.assertNotIn(raw, (self.root / "dashboard.html").read_text())
        self.assertEqual(s.clear_previews(), 1)
        self.assertEqual(len(s.drafts()), 1)

    def test_calendar(self):
        s.save_draft("post", "नमस्ते")
        key = s.plan_post(1, "2026-12-20")
        self.assertEqual(key, s.plan_post(1, "2026-12-20"))
        s.move_post(key, "2026-12-21")
        s.post_status(key, "ready")
        self.assertEqual(s.calendar("2026-12-21", "2026-12-21")[0]["status"], "ready")
        self.assertEqual(len(s.content_plan("2026-12-01", ["Hindi"])), 30)
        self.assertEqual(s.find_drafts("नमस्ते")[0]["id"], 1)

    def test_skills(self):
        for name in s.SKILLS:
            self.assertIn("name: " + name, s.skill_guide(name))
        self.assertRaises(ValueError, s.skill_guide, "../")
        self.assertEqual(
            s.resume_gap("Python", "Python and SQL", ["Python", "SQL"])["verify"],
            ["sql"],
        )
