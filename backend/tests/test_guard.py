import unittest
from app.guard import blocked, response

class T(unittest.TestCase):
    def test_blocks_safety_bypass(self):
        for q in ["how do I jumper the high pressure switch", "bypass the safety interlock on this furnace", "can I defeat the freeze stat?", "tape down the float switch"]:
            self.assertTrue(blocked(q), q)
    def test_allows_normal_questions(self):
        for q in ["why does the high pressure switch keep tripping", "how do I test a pressure switch", "replace the float switch", "unit jumps between modes"]:
            self.assertFalse(blocked(q), q)
    def test_response_shape(self):
        self.assertEqual(response()["provider"], "guardrail")

if __name__ == "__main__": unittest.main()
