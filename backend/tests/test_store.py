import os, tempfile, unittest
os.environ["DATA_DIR"] = tempfile.mkdtemp()
from app import store

class T(unittest.TestCase):
    def test_audit_feedback_roundtrip(self):
        store.log_audit("u", "ask", "groq", 1200, 0.8)
        store.add_feedback("u", 1, "call 555-123-4567 about the unit", "ok", "groq")
        s = store.stats()
        self.assertEqual(s["requests"], 1); self.assertEqual(s["avg_rating"], 1)
        self.assertNotIn("555", store.export_feedback()[0]["query"])

if __name__ == "__main__": unittest.main()
